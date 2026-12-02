import os
from ipaddress import ip_address

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Add it to the project's .env file."
    )


def validate_database_url(database_url: str, app_env: str) -> None:
    if app_env.lower() != "production":
        return

    try:
        parsed_url = make_url(database_url)
    except ArgumentError as error:
        raise RuntimeError("Production DATABASE_URL is invalid.") from error

    if parsed_url.drivername != "mysql+pymysql":
        raise RuntimeError(
            "Production DATABASE_URL must use the mysql+pymysql driver."
        )

    host = (parsed_url.host or "").lower().rstrip(".")
    if host == "localhost":
        raise RuntimeError(
            "Production DATABASE_URL must point to a remotely hosted database."
        )

    try:
        is_loopback = ip_address(host).is_loopback
    except ValueError:
        is_loopback = False

    if is_loopback:
        raise RuntimeError(
            "Production DATABASE_URL must point to a remotely hosted database."
        )


validate_database_url(
    DATABASE_URL,
    os.getenv("APP_ENV", "development"),
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


def check_database_connection() -> dict:
    with engine.connect() as connection:
        if engine.dialect.name == "sqlite":
            connection.execute(text("SELECT 1"))
            return {
                "database": engine.url.database,
                "user": None,
            }

        row = connection.execute(
            text(
                "SELECT DATABASE() AS database_name, "
                "CURRENT_USER() AS db_user"
            )
        ).mappings().one()

    return {
        "database": row["database_name"],
        "user": row["db_user"],
    }