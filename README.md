# Server (FastAPI)

Backend service for the Cobay app with MongoDB and scheduled jobs.

## Prerequisites
- Python 3.10+ and pip
- MongoDB connection URI

## Setup
```bash
python -m venv .venv
.\\.venv\\Scripts\\activate      # on Windows
pip install -r requirements.txt
```

Create `.env` in `server/` with at least:
```
MONGODB_URI=mongodb://localhost:27017/your-db
```
Add any email/Google API credentials required by your deployment (see config usage in `app/config.py`).

## Run locally
```bash
uvicorn app.main:app --reload
```
Default dev host: `http://127.0.0.1:8000`.

## Project notes
- Routers live in `app/routes/`, services in `app/services/`, models/schemas in `app/models` and `app/schemas`.
- APScheduler jobs are under `app/cron/`.
- Keep secrets out of version control; `.env` is gitignored.
