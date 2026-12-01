import uuid

import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.database import ROOT, create_postgres_engine, database_url


def pytest_addoption(parser):
    parser.addoption(
        "--postgres",
        action="store_true",
        help="Run PostgreSQL tests in isolated temporary schemas",
    )


@pytest.fixture
def postgres(request):
    if not request.config.getoption("--postgres"):
        pytest.skip(
            "Pass --postgres with DATABASE_URL configured to run PostgreSQL integration tests"
        )
    url = database_url()
    if not url:
        pytest.fail("DATABASE_URL is required with --postgres")
    schema = f"quantci_test_{uuid.uuid4().hex}"
    admin = create_postgres_engine(url)
    engine = create_postgres_engine(url)

    @event.listens_for(engine, "connect")
    def set_schema(connection, record):
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL("SET search_path TO {}").format(sql.Identifier(schema))
            )
        connection.commit()

    created = False
    try:
        try:
            with admin.begin() as connection:
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            created = True
        except SQLAlchemyError:
            pytest.fail(
                "PostgreSQL is unavailable; check DATABASE_URL and docker compose ps",
                pytrace=False,
            )
        with engine.begin() as connection:
            config = Config(str(ROOT / "alembic.ini"))
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        if created:
            with admin.begin() as connection:
                connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()
