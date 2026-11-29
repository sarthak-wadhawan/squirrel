# Seer on Vercel

This package uses the previously approved Seer dark frontend, unchanged HTML/CSS and animation. It adds a same-origin FastAPI endpoint to the existing form. If you have newer local frontend/backend edits, compare and merge rather than replacing them blindly.

## Attach your actual model

The binary checkpoint is not bundled here. Clone the public Model-A repository on your Mac, then attach it:

```sh
cd ~/Desktop
git clone https://github.com/sarthak-wadhawan/model-a.git model-a-vercel-source
cd ~/Desktop/Seer_Vercel
python3 attach_model.py ../model-a-vercel-source
```

This copies the original inference modules, `model.pt` and `scaler.json` into `model_a_source/` (outside the public web directory). It does not change your model repository, retrain, or write reports. The adapter reuses the live helpers; it rejects a forecast whose five-minute horizon has already elapsed.

## Local test (optional but recommended)

Install uv and Python 3.12 if needed (`brew install uv`, `uv python install 3.12`). Run `uv sync`. Export `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` securely in your shell (do not commit them or include them in client JavaScript). Then:

```sh
uv run uvicorn app:app --port 5500
```

Open http://127.0.0.1:5500 and http://127.0.0.1:5500/api/health. Test the prediction during a session with usable recent data. Health only verifies required paths and environment variables, not credentials or live data.

## Vercel deployment

1. Create a new private GitHub repository (e.g. seer-web), and commit this directory **including model_a_source/**, excluding secrets and virtual environments. Verify with `git status`.
2. Import the repository on Vercel. Select FastAPI if not autodetected, root directory `./`, leave build/install/output overrides at defaults. Python 3.12 is configured.
3. In Vercel Project Settings > Environment Variables, set APCA_API_KEY_ID and APCA_API_SECRET_KEY for the intended environments. Use your existing credentials; do not put them in GitHub. 
4. Deploy. Check /api/health and runtime logs. Test /prediction.html with live data. If the build exceeds the standard 500 MB Python function limit, check eligibility for Large Functions beta and set VERCEL_SUPPORT_LARGE_FUNCTIONS=1, then redeploy. CPU-only PyTorch is configured for Linux. Actual cloud build size is not measured here.
5. Before opening to unrestricted traffic, check Alpaca data-use rights and set appropriate Vercel request/rate protection for /api/predict to prevent abuse of your API quota and compute budget.

No Railway or separate hostname is required if the Vercel build and live inference succeed. No actual cloud deployment or live Alpaca request has been performed here. No API keys are included.
