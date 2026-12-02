import pytest

from app.database import validate_database_url


@pytest.mark.parametrize(
    "host",
    ["localhost", "127.0.0.1", "127.0.0.2", "[::1]"],
)
def test_production_database_url_rejects_loopback_hosts(host):
    with pytest.raises(
        RuntimeError,
        match="remotely hosted database",
    ):
        validate_database_url(
            f"mysql+pymysql://user:password@{host}:3306/civiccare",
            "production",
        )


def test_production_database_url_requires_pymysql_driver():
    with pytest.raises(
        RuntimeError,
        match=r"mysql\+pymysql",
    ):
        validate_database_url(
            "mysql://user:password@db.example.com:3306/civiccare",
            "production",
        )


def test_production_database_url_accepts_remote_mysql_host():
    validate_database_url(
        "mysql+pymysql://user:password@db.example.com:3306/civiccare",
        "production",
    )


def test_development_database_url_can_use_loopback():
    validate_database_url(
        "mysql+pymysql://user:password@localhost:3306/civiccare",
        "development",
    )
