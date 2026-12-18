import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parent

os.environ["APP_ENV"] = "development"
load_dotenv()

os.environ["DATABASE_URL"] = URL.create(
    "sqlite",
    database=str(PROJECT_ROOT / "civiccare_local.db"),
).render_as_string(hide_password=False)
os.chdir(PROJECT_ROOT)

from setup_departments import setup_departments


if __name__ == "__main__":
    setup_departments()
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=int(os.getenv("PORT", "8000")),
    )
