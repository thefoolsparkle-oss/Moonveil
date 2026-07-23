from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
# The development command runs from `backend/`; deployments should provide
# MOONVEIL_DATABASE_URL (for example PostgreSQL or MySQL) explicitly.
DEFAULT_DB_URL = "sqlite:///data/moonveil.db"
DATABASE_URL = os.getenv("MOONVEIL_DATABASE_URL", DEFAULT_DB_URL)
if DATABASE_URL == DEFAULT_DB_URL:
    (ROOT / "data").mkdir(parents=True, exist_ok=True)

def database_backend(database_url: str) -> str:
    backend = make_url(database_url).get_backend_name()
    if backend not in {"sqlite", "postgresql", "mysql"}:
        raise ValueError("MOONVEIL_DATABASE_URL must use SQLite, PostgreSQL, or MySQL")
    return backend


backend = database_backend(DATABASE_URL)
connect_args = {"check_same_thread": False} if backend == "sqlite" else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=backend != "sqlite", future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)


class Base(DeclarativeBase):
    pass


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite does not enforce declared foreign keys unless this PRAGMA is set."""
    module_name = dbapi_connection.__class__.__module__
    if module_name.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
