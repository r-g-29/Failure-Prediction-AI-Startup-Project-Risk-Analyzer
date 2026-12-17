# Backend additions

This update is based on the supplied `Failure-Prediction-AI-Startup-Project-Risk-Analyzer.zip` project. Existing Milestones 1–4 engines and the existing frontend source are retained.

## Added backend files

- `database/core_schema.py` — idempotent, additive initialization for core project, market-analysis, and report tables.
- `services/market_intelligence_service.py` — wraps the existing Gemini market-analysis implementation, labels generated estimates as unverified, and optionally retrieves contextual country indicators from World Bank Open Data.
- `services/report_service.py` — builds reports from saved database results, records unavailable sections and stale-data warnings, and stores JSON/PDF report history.
- `services/pdf_report_service.py` — renders the saved report as a PDF.

## Updated backend files

- `main.py` — integrates core schema initialization, market-analysis persistence, and report endpoints. Authentication is intentionally not enabled: no auth router, auth dependency, or global bearer-token requirement is registered.
- `requirements.txt` — adds the PDF dependency and pins scikit-learn to the model's training version (1.10.0).
- `.env.example` — documents required environment variables.

## New endpoints

- `POST /projects/{pid}/market-analysis`
- `GET /projects/{pid}/market-analysis`
- `POST /projects/{pid}/reports`
- `GET /projects/{pid}/reports`
- `GET /projects/{pid}/reports/{report_id}`
- `GET /projects/{pid}/reports/{report_id}/pdf`

All existing project, Milestone 2, Milestone 3, and Milestone 4 endpoints remain in `main.py`.

## Setup

1. Create/activate your virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `DATABASE_URL` and `GEMINI_API_KEY`.
4. Start the API with `uvicorn main:app --reload` from the project root.

The startup migration is additive and uses `CREATE TABLE IF NOT EXISTS` / `ADD COLUMN IF NOT EXISTS`; it is not intended to delete existing project data.

## Validation notes

- All Python files passed `py_compile`.
- 41 tests passed after temporarily training a local test model with the execution environment's scikit-learn 1.8.0; the original supplied `ml/failure_model.pkl` and `ml/training_metrics.json` were restored immediately afterward.
- The supplied model was serialized with scikit-learn 1.10.0 (also confirmed by the uploaded virtual environment metadata), so install the pinned version from `requirements.txt` before running model-dependent tests or endpoints.
- Live Neon/PostgreSQL and Gemini/World Bank calls require the user's credentials and were not executed here.

## Authentication status

Authentication remains disabled as requested. Project endpoints are therefore not protected by user-level authorization; do not expose this API publicly until access control is added.
