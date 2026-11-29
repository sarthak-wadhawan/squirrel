"""Squirrel: static frontend and request-scoped, read-only Model-A inference."""
import logging
import math
import os
import re
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from model_adapter import model_paths, predict_live
from frozen_model import load_frozen_model
from market_data import MarketDataError

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'model_a_source'
app = FastAPI(title='Squirrel', docs_url=None, redoc_url=None, openapi_url=None)

class PredictionRequest(BaseModel):
    symbol: str = Field(max_length=12)


def respond(payload, status=200):
    return JSONResponse(payload, status_code=status, headers={'Cache-Control': 'no-store'})


def readiness():
    try:
        load_frozen_model(*model_paths(MODEL))
    except FileNotFoundError:
        return 'Exported model weights or scaler missing.'
    except (ValueError, KeyError, TypeError, OSError):
        return 'Exported model weights or scaler invalid.'
    if not all(os.environ.get(k) for k in ('APCA_API_KEY_ID', 'APCA_API_SECRET_KEY')):
        return 'Alpaca credentials are not configured.'
    return None


@app.get('/api/health')
def health():
    issue = readiness()
    return respond({'model_ready': issue is None, 'message': issue or 'Exported model loaded and credential variables present; live data not checked.'}, 503 if issue else 200)


@app.post('/api/predict')
def predict(request: PredictionRequest):
    symbol = request.symbol.strip().upper()
    if not re.fullmatch(r'[A-Z][A-Z0-9.-]{0,9}', symbol):
        return respond({'error': 'Enter a valid stock symbol.'}, 400)
    issue = readiness()
    if issue:
        return respond({'error': issue}, 503)
    try:
        result = predict_live(symbol, MODEL)
        confidence = result['confidence']
        if result['direction'] not in ('UP', 'DOWN') or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise RuntimeError('Invalid model output')
        return respond(result)
    except MarketDataError as exc:
        return respond({'error': str(exc)}, 502)
    except ValueError:
        return respond({'error': 'No usable recent market data or prediction input. Check the ticker and market session.'}, 422)
    except Exception:
        logging.exception('Model inference failed')
        return respond({'error': 'Prediction failed. Check the server logs.'}, 502)

# Registered last so API routes take precedence over the static frontend.
app.mount('/', StaticFiles(directory=ROOT / 'web', html=True), name='website')
