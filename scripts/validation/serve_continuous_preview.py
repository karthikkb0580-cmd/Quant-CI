import json
from pathlib import Path
from uuid import uuid4

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import event, text

from backend.app.continuous.auth import issue_credential, utcnow
from backend.app.continuous.tables import owners
from backend.app.database import ROOT, create_postgres_engine, database_url
from backend.app.main import create_app


def main() -> None:
    schema = f"quantci_browser_{uuid4().hex}"
    engine = create_postgres_engine(database_url())
    admin = create_postgres_engine(database_url())
    session_file = Path(ROOT) / ".validation/browser-session.json"

    @event.listens_for(engine, "connect")
    def set_schema(connection, record):
        with connection.cursor() as cursor:
            cursor.execute(f'SET search_path TO "{schema}"')
        connection.commit()

    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    try:
        with engine.begin() as connection:
            configuration = Config(str(ROOT / "alembic.ini"))
            configuration.attributes["connection"] = connection
            command.upgrade(configuration, "head")
            owner = uuid4()
            connection.execute(
                owners.insert().values(
                    id=owner, name="Browser verification", created_at=utcnow()
                )
            )
            _, token = issue_credential(
                connection, owner, "Temporary browser verification", ["owner"], days=1
            )
        session_file.parent.mkdir(exist_ok=True)
        session_file.write_text(json.dumps({"token": token}), encoding="utf-8")
        application = create_app()
        application.state.live_engine = engine
        uvicorn.run(application, host="127.0.0.1", port=8010, log_level="warning")
    finally:
        session_file.unlink(missing_ok=True)
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


if __name__ == "__main__":
    main()
