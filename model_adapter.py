"""Read-only connection from Seer to Devin's existing frozen Model-A pipeline.

Uses the original live_model_a inference helpers.
Does not call the report-writing run_live_prediction() entry point.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys


def model_paths(project: Path) -> tuple[Path, Path]:
    candidates = (
        (project / "models/model_a_v1/model.pt", project / "models/model_a_v1/scaler.json"),
        (project / "artifacts/model_a/models/model.pt", project / "artifacts/model_a/scalers/scaler.json"),
    )
    for model_path, scaler_path in candidates:
        if model_path.is_file() and scaler_path.is_file():
            return model_path, scaler_path
    raise FileNotFoundError(
        "Devin's trained model.pt and scaler.json were not found. "
        "Keep the original models/ and artifacts/ directories inside Devin."
    )


def predict_live(symbol: str, project: Path) -> dict:
    """Predict one ticker using Devin's existing five-minute inference steps."""
    project = project.expanduser().resolve()
    if not (project / "live_model_a.py").is_file():
        raise FileNotFoundError(f"Not a Devin project: {project}")

    # Import the original Devin modules, without writing into the project.
    for path in (project, project / "src"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))

    from live_model_a import (
        FeatureCalculator,
        HistoricalEventFetcher,
        calculate_minute_summary_from_events,
        find_usable_decision_boundary,
        load_frozen_model,
        predict_with_frozen_model,
        validate_ticker_data,
    )

    symbol = symbol.upper().strip()
    model_path, scaler_path = model_paths(project)
    now = datetime.now(timezone.utc)
    fetcher = HistoricalEventFetcher()

    # Avoid run_live_prediction(): it prints/writes Markdown and calls sys.exit.
    if not validate_ticker_data(fetcher, symbol, now):
        raise ValueError(f"No usable recent IEX quotes/trades for {symbol}. Check the symbol and market session.")

    boundary = find_usable_decision_boundary(fetcher, symbol, now)
    boundary_utc = boundary.astimezone(timezone.utc)
    if boundary_utc + timedelta(minutes=5) <= now:
        raise ValueError("The available prediction horizon has already elapsed.")
    data_start = boundary - timedelta(minutes=6)
    data_end = boundary + timedelta(minutes=1)
    quotes = fetcher.fetch_stock_quotes(symbol, data_start, data_end)
    trades = fetcher.fetch_stock_trades(symbol, data_start, data_end)
    events = sorted(quotes + trades, key=lambda event: event.timestamp)

    calculator = FeatureCalculator()
    calculator.reset_state()

    # This matches live_model_a.py's pre-roll and five 1-minute windows.
    pre_roll_end = boundary_utc - timedelta(minutes=5)
    pre_roll_events = [
        event for event in events
        if pre_roll_end - timedelta(minutes=1) < event.timestamp <= pre_roll_end
    ]
    pre_roll = calculate_minute_summary_from_events(pre_roll_events, pre_roll_end, calculator)
    if pre_roll is not None:
        calculator.previous_midpoint = pre_roll.midpoint
        calculator.previous_minute_time = pre_roll_end

    features = []
    for offset in range(4, -1, -1):
        end = boundary_utc - timedelta(minutes=offset)
        minute_events = [
            event for event in events
            if end - timedelta(minutes=1) < event.timestamp <= end
        ]
        summary = calculate_minute_summary_from_events(minute_events, end, calculator)
        if summary is None:
            raise ValueError("Not enough recent quote data to create all five model inputs.")
        features.extend(summary.to_feature_vector())

    if len(features) != 20:
        raise ValueError(f"Expected 20 input features; got {len(features)}.")

    model, scaler = load_frozen_model(model_path, scaler_path)
    prediction = predict_with_frozen_model(model, scaler, features)
    direction = prediction["direction"]
    confidence = prediction["p_up"] if direction == "UP" else prediction["p_down"]
    return {
        "symbol": symbol,
        "direction": direction,
        "confidence": float(confidence),  # 0–1, converted to percent by Seer
        "as_of": boundary_utc.isoformat(),
    }
