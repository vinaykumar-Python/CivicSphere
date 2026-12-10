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

## Production SLA scheduling

The web application starts its in-process SLA scheduler only in development.
Do not enable it in production web workers: run the existing escalation
command from one dedicated scheduler or cron job instead, using the same
production environment variables and database as the application.

For example, on a Linux host, schedule this command every five minutes:

```cron
*/5 * * * * cd /srv/civiccare-ai && APP_ENV=production /srv/civiccare-ai/.venv/bin/python -m app.run_sla_escalations
```

Set `DATABASE_URL` in the scheduler's environment (or in the protected
production `.env` file available from the project directory). Install project
dependencies in the deployment environment; do not include its virtual
environment or secrets in a shared archive.

## Sharing a project ZIP

Create a distributable ZIP with `python package_project.py`. It is written next
to the project folder and excludes `.env` files (except `.env.example`),
virtual environments, `.git`, caches, local database files, and logs. Review
the archive contents before sharing; `.gitignore` alone does not filter files
from manually-created ZIPs.

## Optional MySQL configuration

To run against MySQL instead of the bundled local SQLite database, configure
`DATABASE_URL` in `.env` using the `mysql+pymysql://` format and start the app
with Uvicorn. Configure SMTP variables in `.env` if email verification is
needed. Keep database credentials and other secrets out of source control.
