import pytest
from sqlalchemy.exc import OperationalError

from backend.app.database import (
    create_postgres_engine,
    database_url,
    history_connection,
)


def test_production_requires_postgres(monkeypatch):
    monkeypatch.setenv("QUANTCI_ENV", "production")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="required in production"):
        database_url()


@pytest.mark.parametrize(
    "url",
    ["sqlite:///data.db", "postgresql+psycopg2://localhost/db", "mysql://localhost/db"],
)
def test_database_url_requires_psycopg(url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", url)
    with pytest.raises(ValueError, match="postgresql\\+psycopg"):
        database_url()


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+psycopg"])
def test_hosted_postgres_url_is_normalized_without_losing_credentials(
    scheme, monkeypatch
):
    from sqlalchemy.engine import make_url

    monkeypatch.setenv(
        "DATABASE_URL",
        f"{scheme}://owner:p%40ss%2Fword@host.example/db?sslmode=require",
    )
    parsed = make_url(database_url())
    assert parsed.drivername == "postgresql+psycopg"
    assert parsed.password == "p@ss/word"
    assert parsed.query["sslmode"] == "require"


def test_missing_legacy_database_is_not_created(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("QUANTCI_ENV", "test")
    path = tmp_path / "missing.sqlite3"
    with pytest.raises(OperationalError), history_connection(path):
        pass
    assert not path.exists()


def test_pool_configuration(monkeypatch):
    monkeypatch.setenv("QUANTCI_DB_POOL_SIZE", "3")
    engine = create_postgres_engine("postgresql+psycopg://localhost/test")
    try:
        assert engine.pool.size() == 3
        assert engine.hide_parameters
    finally:
        engine.dispose()


def test_invalid_pool_configuration(monkeypatch):
    monkeypatch.setenv("QUANTCI_DB_POOL_SIZE", "0")
    with pytest.raises(ValueError, match="must be positive"):
        create_postgres_engine("postgresql+psycopg://localhost/test")
