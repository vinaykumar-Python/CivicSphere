# CivicCare AI

CivicCare AI is a FastAPI application that serves its web frontend and API
from the same process.

## Run locally

Run the app locally with SQLite; a MySQL server is not required:

1. Install dependencies with `python -m pip install -r requirements.txt`.
2. Run `python run_local.py` from the project root.
3. Open `http://127.0.0.1:8000`.

The runner creates `civiccare_local.db` in the project root and seeds the
departments on startup. It uses this local database regardless of `DATABASE_URL`
in `.env`.

## Run tests

Run the automated test suite with `python -m pytest`.

## Optional MySQL configuration

To run against MySQL instead of the bundled local SQLite database, configure
`DATABASE_URL` in `.env` using the `mysql+pymysql://` format and start the app
with Uvicorn. Configure SMTP variables in `.env` if email verification is
needed. Keep database credentials and other secrets out of source control.
