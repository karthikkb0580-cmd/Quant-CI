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


@pytest.fixture
def live(postgres):
    from fastapi.testclient import TestClient

    from backend.app.continuous.auth import issue_credential, utcnow
    from backend.app.continuous.tables import owners
    from backend.app.core.config import Settings
    from backend.app.main import create_app

    tokens = []
    with postgres.begin() as connection:
        for name in ("Owner A", "Owner B"):
            owner_id = uuid.uuid4()
            connection.execute(
                owners.insert().values(id=owner_id, name=name, created_at=utcnow())
            )
            _, token = issue_credential(connection, owner_id, name, ["owner"])
            tokens.append(token)
    application = create_app(Settings(environment="test"))
    application.state.live_engine = postgres
    with TestClient(application) as client:
        yield client, postgres, tokens
