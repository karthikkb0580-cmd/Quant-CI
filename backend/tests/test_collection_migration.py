from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from backend.app.database import ROOT


def test_upgrade_from_existing_revision_preserves_owner(postgres):
    schema = "quantci_upgrade_" + uuid4().hex
    owner_id = uuid4()
    with postgres.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
        configuration = Config(str(ROOT / "alembic.ini"))
        configuration.attributes["connection"] = connection
        command.upgrade(configuration, "0005_run_reference")
        connection.execute(
            text(
                "INSERT INTO live_owners (id,name,created_at) VALUES (:id,'existing owner',now())"
            ),
            {"id": owner_id},
        )
        command.upgrade(configuration, "head")
        assert (
            connection.scalar(
                text("SELECT name FROM live_owners WHERE id=:id"), {"id": owner_id}
            )
            == "existing owner"
        )
        assert "live_collections" in inspect(connection).get_table_names(schema=schema)
        command.check(configuration)
        connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
