import os
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def database_url():
    value = os.getenv("DATABASE_URL", "").strip()
    if value and make_url(value).drivername != "postgresql+psycopg":
        raise ValueError("DATABASE_URL must use postgresql+psycopg")
    if not value and os.getenv("QUANTCI_ENV") == "production":
        raise ValueError("DATABASE_URL is required in production")
    return value


def positive_setting(name, default):
    value = int(os.getenv(name, str(default)))
    if value < 1:
        raise ValueError(f"{name} must be positive")
    return value


def create_postgres_engine(url):
    if make_url(url).drivername != "postgresql+psycopg":
        raise ValueError("A postgresql+psycopg URL is required")
    return create_engine(
        url,
        pool_size=positive_setting("QUANTCI_DB_POOL_SIZE", 5),
        max_overflow=positive_setting("QUANTCI_DB_MAX_OVERFLOW", 5),
        pool_timeout=positive_setting("QUANTCI_DB_POOL_TIMEOUT", 10),
        pool_recycle=1800,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={
            "connect_timeout": positive_setting("QUANTCI_DB_CONNECT_TIMEOUT", 5),
            "options": (
                f"-c statement_timeout={positive_setting('QUANTCI_DB_STATEMENT_TIMEOUT_MS', 30000)}"
                " -c idle_in_transaction_session_timeout=60000"
            ),
        },
    )


@lru_cache(maxsize=1)
def postgres_engine(url):
    return create_postgres_engine(url)


@contextmanager
def history_connection(sqlite_path):
    url = database_url()
    if url:
        with postgres_engine(url).connect() as connection:
            yield connection
        return

    # Legacy analysis and tests use SQLite without creating missing databases.
    engine = create_engine(
        URL.create(
            "sqlite+pysqlite",
            database=f"file:{sqlite_path.resolve().as_posix()}",
            query={"mode": "ro", "uri": "true"},
        ),
        poolclass=NullPool,
    )
    try:
        with engine.connect() as connection:
            yield connection
    finally:
        engine.dispose()
