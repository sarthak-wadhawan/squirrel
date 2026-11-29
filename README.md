# Seer on Vercel — lightweight inference

This is the full project from the supplied Seer_Vercel.zip, with every file under `web/` preserved byte-for-byte. The original trained checkpoint was converted, not retrained. The original project remains the source of truth for training and research.

## Runtime

The same-origin FastAPI routes remain `/api/predict` and `/api/health`. The original market microstructure feature calculator and trade signer are unchanged. `weights.json` contains the four learned float32 tensors extracted from the supplied 20 → 8 → 1 checkpoint. `scaler.json` is unchanged. Inference applies the original float64 scaling, casts to float32, and evaluates Linear → tanh → Linear → sigmoid in NumPy. The original classification threshold is 0.5.

The direct Alpaca v2 REST client replaces the heavyweight SDK, requests historical quotes and trades in ascending order, and follows pagination. It prefers IEX, falls back to SIP on HTTP 400/403 only (not authentication failures, rate limits or timeouts), and rejects expired forecasts. A request has a 45-second market-data budget checked between pages; individual network timeouts are capped at 10 seconds. No prediction reports are written. The frontend/API contract is unchanged. Non-SPY model accuracy and probability calibration have not been established by these numerical equivalence tests.

The deployment needs only FastAPI, Uvicorn, NumPy and pytz plus their dependencies. No PyTorch, scikit-learn, pandas or Alpaca SDK is needed. No original binary checkpoint, duplicate clone, Git history, virtual environment or .env is included. Keep your original backup for training.

## Update the existing GitHub repository

Keep the old project intact as a backup. Extract this ZIP on your Desktop; the extracted folder is `Seer_Vercel_Optimized`. If your old `Seer_Vercel` folder has the Git repository you already pushed, copy its Git metadata to the new folder (not its source or `.env`):

```sh
cd ~/Desktop/Seer_Vercel_Optimized
cp -R ../Seer_Vercel/.git .
git status -sb
git fetch origin
git status -sb
git add -A
git diff --cached --stat
git commit -m "Replace PyTorch with lightweight Model-A inference"
git push origin main
```

If the remote has new commits or the original working tree has uncommitted changes you want to keep, reconcile those before committing or pushing. Do not force push. Verify `git ls-files .env` produces no output. If real keys were previously committed, revoke/rotate them; deleting the file is insufficient. The uploaded archive included a local `.env`; it is intentionally excluded from this delivery.

## Vercel

Keep the existing Vercel project linked to `seer-web`, FastAPI framework preset, root directory `./`, default build/install/output settings, Python 3.12. Keep `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` as sensitive server-side environment variables. A large-functions beta flag is no longer needed for this design and can be removed. Deploy the new GitHub commit (automatic if enabled). Check build logs for dependency installation and bundle size. Then open `/api/health`; `model_ready: true` confirms weights loaded and credentials present, not live connectivity. Test a ticker during a session with usable recent market data. Before unrestricted public use, configure rate protection and confirm Alpaca data-use permissions.

## Optional local run and tests

With uv installed, from this project folder:

```sh
uv sync
uv run uvicorn app:app --port 5500
```

Set your existing credentials as shell environment variables before starting if testing live requests. The app does not load `.env` automatically. Open http://127.0.0.1:5500. For offline tests (no keys required):

```sh
uv run --group test python -m unittest discover -s tests -v
```

## Verification

Actual uploaded PyTorch checkpoint compared with the exported NumPy model on 12,002 synthetic feature vectors (including scaled random and stress cases). Maximum absolute probability error: 4.172325134277344e-07; no classification disagreements. Exact original feature vectors matched on synthetic event streams with and without pre-roll. Six offline regression tests passed, covering numerical fixtures, causal features, REST pagination, fallback and rate-limit errors, API routes, missing credentials, protected files, and mocked market-data inference. The numerical tests do not measure predictive accuracy. The local installed runtime dependency estimate was about 81 MiB (Linux Python 3.13), not a measured Vercel build. Actual Vercel deployment (Python 3.12) and live Alpaca inference remain unverified. The original checkpoint and scaler SHA-256 hashes are recorded in the exported weights file.
