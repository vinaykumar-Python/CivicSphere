from sqlalchemy import create_engine

import app.database as database


def test_check_database_connection_supports_sqlite(monkeypatch):
    sqlite_engine = create_engine("sqlite://")
    monkeypatch.setattr(database, "engine", sqlite_engine)

    assert database.check_database_connection() == {
        "database": None,
        "user": None,
    }

    sqlite_engine.dispose()
