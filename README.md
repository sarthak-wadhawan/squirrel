# Squirrel

Squirrel uses the last five minutes of market microstructure to estimate the next five minutes of stock price direction. The homepage, predictor and research walkthrough are plain HTML, CSS and JavaScript; FastAPI serves the site and the read-only prediction API.

## Run locally

Use Python 3.12 and `uv` from the project root.

```sh
uv sync --group test
cp .env.example .env  # Only for a fresh installation; keep your existing .env otherwise.
```

Set `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` in `.env`, then run:

```sh
set -a
source .env
set +a
uv run uvicorn app:app --reload
```

Open http://127.0.0.1:8000/. The About page is at `/about.html` and the predictor is at `/prediction.html`. To preview only the static frontend without API credentials, run `python3 -m http.server 8000 --directory web` instead. Prediction requests require the FastAPI server.

For Vercel, retain the existing `vercel.json` and configure the Alpaca environment variables in the project settings. Never commit credentials.

## Edit the website

| File | Purpose |
| --- | --- |
| `web/index.html` | Original homepage content and scrolling story |
| `web/prediction.html` | Prediction form and results |
| `web/about.html` | Complete first-person research walkthrough, with editable sections and inline diagrams |
| `web/assets/site.css` | Shared original header, navigation and site defaults |
| `web/assets/squirrel.css` | Homepage layout and animation styles |
| `web/assets/prediction.css` | Prediction form and results styling |
| `web/assets/about.css` | Research cards, diagrams, tables and responsive layout |
| `web/assets/squirrel.js` | Homepage scroll animation |
| `web/assets/app.js` | Prediction API integration |
| `web/assets/about.js` | Four teaching sliders |

The three HTML pages use identical static header markup and one shared stylesheet. Keeping the markup static avoids a runtime fetch or framework dependency and preserves the header on pages with JavaScript disabled. If you edit the navigation links, make the same change in all three files. The About page uses one continuous research narrative, without numbering, pagination or a contents table. Section comments and descriptive IDs make the content easy to find.

The paper comparisons link to the original sources. The model comparison uses Table 7 of Briola, Turiel and Aste (2020). The paper's event-based horizons and three-class task are different from Model A's binary five-minute forecast. The historical experiment numbers are carried forward from the original About page, not a new training run.

## Backend

`app.py` serves static files and `/api/health` and `/api/predict`. `market_data.py` obtains quotes and trades from Alpaca. `model_adapter.py` builds the feature vector and calls `frozen_model.py`. The `model_a_source` directory contains the original feature calculations and the exported weights and scaler. The original research/training repository is separate from this deployment.

## Testing

```sh
uv run python -m unittest discover -s tests -v
```

The six offline regression tests cover exported-weight parity, feature parity and leakage, Alpaca pagination and fallback, static routes, credential handling and a mocked API prediction. They do not call Alpaca or retrain the model.

## Integrating this cleaned version

The ZIP excludes the original `.git`, `.env`, `.venv`, Python caches and macOS metadata. It includes the complete source, tests, model artifacts and deployment configuration. Keep your existing Git history and private credentials when copying this version into your repository.

If merging into an existing working tree, remove these obsolete files manually (they were present in the original ZIP but are not used by the current site):

- `web/assets/landing.js`
- `web/assets/images/squirrel-scene.webp`
- `squirrel.png` at the project root (duplicate of the homepage image in `web/assets/images/`)

The cleanup also removes unused historical CSV streaming/session helpers and unused inference helper methods from the deployed subset of Model A. The original weights, scaler, feature equations and REST fetch behavior remain unchanged. `pytz` is no longer needed in this deployment, and the lockfile removes only that dependency and updates the project name. The pinned dependency installation should be checked on the target Python 3.12 environment.
