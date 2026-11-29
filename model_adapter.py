"""Read-only live inference using the original Model-A feature pipeline."""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from frozen_model import load_frozen_model, predict_with_frozen_model
from market_data import HistoricalEventFetcher
from model_a_source.src.model_a.features import FeatureCalculator


def model_paths(project: Path):
    root = project / 'models/model_a_v1'
    weights, scaler = root / 'weights.json', root / 'scaler.json'
    if not weights.is_file() or not scaler.is_file():
        raise FileNotFoundError('Exported weights or scaler missing.')
    return weights, scaler


def find_usable_decision_boundary(fetcher, symbol, now):
    # Same completed-minute selection as the original live CLI. UTC and
    # Chicago minute boundaries coincide during normal equity market hours.
    boundary = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
    quotes = fetcher.fetch_stock_quotes(symbol, boundary - timedelta(minutes=2),
                                        boundary + timedelta(seconds=30))
    trades = fetcher.fetch_stock_trades(symbol, boundary - timedelta(minutes=2),
                                        boundary + timedelta(seconds=30))
    if not quotes and not trades:
        raise ValueError('No usable recent market data.')
    for offset in range(10):
        candidate = boundary - timedelta(minutes=offset)
        if candidate + timedelta(minutes=5) <= now:
            break  # Older candidates would also be expired.
        quotes = fetcher.fetch_stock_quotes(symbol, candidate - timedelta(minutes=1),
                                            candidate + timedelta(seconds=30))
        if quotes:
            return candidate
    raise ValueError('No usable unexpired decision boundary.')


def features_from_events(events, boundary):
    events = sorted(events, key=lambda event: event.timestamp)
    calculator = FeatureCalculator()
    calculator.reset_state()

    def minute(end):
        window = [event for event in events if end - timedelta(minutes=1) < event.timestamp <= end]
        return calculator.calculate_minute_summary(window, end)

    # Exact original pre-roll and feature order; no data after T is used.
    pre_roll = minute(boundary - timedelta(minutes=5))
    if pre_roll is not None:
        calculator.previous_midpoint = pre_roll.midpoint
        calculator.previous_minute_time = boundary - timedelta(minutes=5)
    features = []
    for offset in range(4, -1, -1):
        summary = minute(boundary - timedelta(minutes=offset))
        if summary is None:
            raise ValueError('Not enough recent quote data for all five minutes.')
        features.extend(summary.to_feature_vector())
    if len(features) != 20:
        raise ValueError('Expected 20 model inputs.')
    return features


def predict_live(symbol: str, project: Path) -> dict:
    params = load_frozen_model(*model_paths(project))
    symbol = symbol.upper().strip()
    now = datetime.now(timezone.utc)
    fetcher = HistoricalEventFetcher()
    boundary = find_usable_decision_boundary(fetcher, symbol, now)
    start, end = boundary - timedelta(minutes=6), boundary + timedelta(minutes=1)
    quotes = fetcher.fetch_stock_quotes(symbol, start, end)
    trades = fetcher.fetch_stock_trades(symbol, start, end)
    features = features_from_events(quotes + trades, boundary)
    prediction = predict_with_frozen_model(params, features)
    if boundary + timedelta(minutes=5) <= datetime.now(timezone.utc):
        raise ValueError('Prediction horizon elapsed while retrieving data.')
    direction = prediction['direction']
    return {'symbol': symbol, 'direction': direction,
            'confidence': prediction['p_up'] if direction == 'UP' else prediction['p_down'],
            'as_of': boundary.isoformat()}
