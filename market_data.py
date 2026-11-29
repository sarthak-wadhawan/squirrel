"""Alpaca v2 REST adapter. Uses the same event fields as Model-A's live CLI."""
from datetime import datetime, timezone
import json
import os
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from model_a_source.src.model_a.data_loader import Event


class MarketDataError(RuntimeError):
    """A sanitized upstream failure; no credentials or response body exposed."""


class HistoricalEventFetcher:
    def __init__(self):
        self.headers = {
            'APCA-API-KEY-ID': os.environ['APCA_API_KEY_ID'],
            'APCA-API-SECRET-KEY': os.environ['APCA_API_SECRET_KEY'],
            'Accept': 'application/json',
        }
        self.deadline = monotonic() + 45

    def _pages(self, symbol, kind, start, end, feed):
        params = {'start': start.astimezone(timezone.utc).isoformat(),
                  'end': end.astimezone(timezone.utc).isoformat(),
                  'feed': feed, 'sort': 'asc', 'limit': 10000}
        base = f'https://data.alpaca.markets/v2/stocks/{quote(symbol, safe="")}/{kind}'
        seen = set()
        for _ in range(100):
            remaining = self.deadline - monotonic()
            if remaining <= 0:
                raise MarketDataError('Alpaca data request timed out.')
            request = Request(base + '?' + urlencode(params), headers=self.headers)
            try:
                with urlopen(request, timeout=min(10, remaining)) as response:
                    data = json.load(response)
            except HTTPError:
                raise
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                raise MarketDataError('Could not retrieve Alpaca market data.') from exc
            if not isinstance(data, dict) or kind not in data:
                raise MarketDataError('Alpaca returned an unexpected response.')
            rows = data[kind] or []
            if not isinstance(rows, list):
                raise MarketDataError('Alpaca returned an unexpected event list.')
            yield from rows
            token = data.get('next_page_token')
            if not token:
                return
            if not isinstance(token, str) or token in seen:
                raise MarketDataError('Alpaca pagination did not advance.')
            seen.add(token)
            params['page_token'] = token
        raise MarketDataError('Too many market-data pages; no partial forecast generated.')

    def _fetch(self, symbol, kind, start, end):
        # The original CLI preferred IEX and fell back to SIP. Only retry on
        # a feed-related HTTP rejection, not on auth, rate limits, or timeouts.
        try:
            try:
                rows = list(self._pages(symbol, kind, start, end, 'iex'))
            except HTTPError as exc:
                if exc.code not in (400, 403):
                    raise
                rows = list(self._pages(symbol, kind, start, end, 'sip'))
        except HTTPError as exc:
            raise MarketDataError(f'Alpaca returned HTTP {exc.code}. Check credentials, data plan, or rate limits.') from None
        events = []
        for row in rows:
            # Python truncates nanosecond precision to microseconds, as did
            # the original pandas/datetime conversion.
            timestamp = datetime.fromisoformat(row['t'].replace('Z', '+00:00'))
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            if kind == 'quotes':
                event = Event(timestamp, 'quote', row.get('bp'), row.get('ap'),
                              row.get('bs'), row.get('as'), None, None, None)
            else:
                event = Event(timestamp, 'trade', None, None, None, None,
                              row.get('p'), row.get('s'), None)
            events.append(event)
        return events

    def fetch_stock_quotes(self, symbol, start, end):
        return self._fetch(symbol, 'quotes', start, end)

    def fetch_stock_trades(self, symbol, start, end):
        return self._fetch(symbol, 'trades', start, end)
