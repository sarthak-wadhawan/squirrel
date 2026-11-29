"""Offline regression tests; no Alpaca credentials or PyTorch required."""
import io
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import numpy as np
from fastapi.testclient import TestClient

import app
import market_data
import model_adapter
from frozen_model import load_frozen_model, predict_with_frozen_model
from model_a_source.src.model_a.data_loader import Event

FIXTURE = json.loads(Path(__file__).with_name('parity_fixture.json').read_text())
DUMMY_CREDENTIALS = {'APCA_API_KEY_ID': 'test-only', 'APCA_API_SECRET_KEY': 'test-only'}


class InferenceTests(TestCase):
    def test_exported_weights_match_original(self):
        params = load_frozen_model(*model_adapter.model_paths(app.MODEL))
        for case in FIXTURE['cases']:
            actual = predict_with_frozen_model(params, case['features'])
            self.assertLess(abs(actual['p_up'] - case['p_up']), 1e-6)
            self.assertEqual(actual['direction'], 'UP' if case['p_up'] >= .5 else 'DOWN')

    def test_features_match_original_and_exclude_future(self):
        case = FIXTURE['event_case']
        boundary = datetime.fromisoformat(case['boundary'])
        events = [Event(**dict(e, timestamp=datetime.fromisoformat(e['timestamp']))) for e in case['events']]
        np.testing.assert_array_equal(model_adapter.features_from_events(events, boundary), case['features'])
        np.testing.assert_array_equal(model_adapter.features_from_events([e for e in events if e.timestamp <= boundary], boundary), case['features'])
        with self.assertRaises(ValueError):
            model_adapter.features_from_events([], boundary)

    @patch.dict(os.environ, DUMMY_CREDENTIALS)
    def test_alpaca_pagination(self):
        calls = []
        def urlopen(req, timeout):
            params = parse_qs(urlsplit(req.full_url).query)
            calls.append(params)
            self.assertEqual(req.get_header('Apca-api-key-id'), 'test-only')
            self.assertEqual(params['feed'], ['iex'])
            self.assertEqual(params['sort'], ['asc'])
            if 'page_token' not in params:
                body = {'quotes': [{'t':'2026-11-25T15:40:00.123456789Z','bp':100,'ap':101,'bs':3,'as':7}], 'next_page_token':'page2'}
            else:
                self.assertEqual(params['page_token'], ['page2'])
                body = {'quotes': [{'t':'2026-11-25T15:40:01Z','bp':101,'ap':102,'bs':4,'as':8}], 'next_page_token':None}
            return io.BytesIO(json.dumps(body).encode())
        with patch.object(market_data, 'urlopen', urlopen):
            t = datetime.now(timezone.utc)
            events = market_data.HistoricalEventFetcher().fetch_stock_quotes('AAPL', t-timedelta(minutes=1), t)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].timestamp.microsecond, 123456)
        self.assertEqual(events[0].ask_size, 7)

    @patch.dict(os.environ, DUMMY_CREDENTIALS)
    def test_sip_fallback_and_no_retry_on_rate_limit(self):
        calls = []
        def urlopen(req, timeout):
            feed = parse_qs(urlsplit(req.full_url).query)['feed'][0]
            calls.append(feed)
            if feed == 'iex':
                raise HTTPError(req.full_url,403,'Forbidden',{},None)
            return io.BytesIO(b'{"trades":[{"t":"2026-11-25T15:40:00Z","p":100,"s":20}],"next_page_token":null}')
        t = datetime.now(timezone.utc)
        with patch.object(market_data, 'urlopen', urlopen):
            events = market_data.HistoricalEventFetcher().fetch_stock_trades('AAPL', t-timedelta(minutes=1), t)
        self.assertEqual(calls, ['iex','sip'])
        self.assertEqual(events[0].trade_size, 20)
        with patch.object(market_data, 'urlopen', side_effect=HTTPError('',429,'Rate limited',{},None)) as mock:
            with self.assertRaises(market_data.MarketDataError):
                market_data.HistoricalEventFetcher().fetch_stock_trades('AAPL',t,t)
            self.assertEqual(mock.call_count,1)

    def test_routes_and_missing_credentials(self):
        with patch.dict(os.environ, {}, clear=True), TestClient(app.app) as client:
            for route in ('/', '/prediction.html', '/assets/style.css','/assets/app.js','/assets/images/bloom.png'):
                self.assertEqual(client.get(route).status_code, 200)
            for route in ('/.env','/model_a_source/models/model_a_v1/weights.json','/app.py'):
                self.assertEqual(client.get(route).status_code,404)
            self.assertEqual(client.get('/api/health').status_code,503)
            self.assertEqual(client.post('/api/predict',json={'symbol':'../../x'}).status_code,400)
            self.assertEqual(client.post('/api/predict',json={'symbol':'AAPL'}).status_code,503)

    @patch.dict(os.environ, DUMMY_CREDENTIALS)
    def test_full_api_with_mock_market_events(self):
        boundary = datetime.now(timezone.utc).replace(second=0,microsecond=0)-timedelta(minutes=1)
        events = []
        for i in range(6):
            end = boundary-timedelta(minutes=5-i)
            midpoint = 100+i*.01
            events.extend([Event(end-timedelta(seconds=40),'quote',midpoint-.01,midpoint+.01,20+i,10,None,None,None),Event(end-timedelta(seconds=20),'trade',None,None,None,None,midpoint+.01,8,None)])
        class Fetcher:
            def fetch_stock_quotes(self,symbol,start,end):
                return [e for e in events if e.is_quote() and start<=e.timestamp<=end]
            def fetch_stock_trades(self,symbol,start,end):
                return [e for e in events if e.is_trade() and start<=e.timestamp<=end]
        with patch.object(model_adapter,'HistoricalEventFetcher',Fetcher), TestClient(app.app) as client:
            self.assertTrue(client.get('/api/health').json()['model_ready'])
            r=client.post('/api/predict',json={'symbol':' aapl '})
            self.assertEqual(r.status_code,200,r.text)
            result=r.json()
            self.assertEqual(result['symbol'],'AAPL')
            self.assertIn(result['direction'],('UP','DOWN'))
            self.assertTrue(.5<=result['confidence']<=1)
            self.assertEqual(datetime.fromisoformat(result['as_of']),boundary)
        events.clear()
        with patch.object(model_adapter,'HistoricalEventFetcher',Fetcher), TestClient(app.app) as client:
            self.assertEqual(client.post('/api/predict',json={'symbol':'AAPL'}).status_code,422)
        with patch.object(app,'predict_live',side_effect=market_data.MarketDataError('Alpaca returned HTTP 429.')), TestClient(app.app) as client:
            self.assertEqual(client.post('/api/predict',json={'symbol':'AAPL'}).status_code,502)

if __name__ == '__main__':
    main()
