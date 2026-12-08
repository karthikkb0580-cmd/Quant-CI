import hashlib
import hmac
import json
import os
from pathlib import Path
from uuid import UUID, uuid4

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import event, select, text

from backend.app.continuous.auth import issue_credential, utcnow
from backend.app.continuous.tables import credentials, owners
from backend.app.database import ROOT, create_postgres_engine, database_url
from backend.app.main import create_app


def main():
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit("Build the frontend first: cd frontend; npm run build")
    engine = create_postgres_engine(database_url())
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS quantci_local"))
    engine.dispose()

    @event.listens_for(engine, "connect")
    def set_schema(connection, record):
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO quantci_local")
        connection.commit()

    access_file = Path(ROOT) / ".quantci/local-access.json"
    with engine.begin() as connection:
        configuration = Config(str(ROOT / "alembic.ini"))
        configuration.attributes["connection"] = connection
        command.upgrade(configuration, "head")
        access = None
        if access_file.is_file():
            try:
                stored = json.loads(access_file.read_text(encoding="utf-8"))
                record = (
                    connection.execute(
                        select(credentials).where(
                            credentials.c.id == UUID(stored["credential_id"])
                        )
                    )
                    .mappings()
                    .first()
                )
                if (
                    record
                    and not record["revoked_at"]
                    and record["expires_at"] > utcnow()
                    and isinstance(stored.get("token"), str)
                    and hmac.compare_digest(
                        record["token_hash"],
                        hashlib.sha256(stored["token"].encode()).hexdigest(),
                    )
                ):
                    access = stored
            except ValueError, KeyError, TypeError:
                pass
        if access is None:
            owner_id = connection.execute(
                select(owners.c.id).where(owners.c.name == "Local workspace")
            ).scalar_one_or_none()
            if owner_id is None:
                owner_id = uuid4()
                connection.execute(
                    owners.insert().values(
                        id=owner_id, name="Local workspace", created_at=utcnow()
                    )
                )
            record, token = issue_credential(
                connection, owner_id, "Local owner access", ["owner"], days=90
            )
            access = {"credential_id": str(record["id"]), "token": token}
    access_file.parent.mkdir(exist_ok=True)
    access_file.write_text(json.dumps(access), encoding="utf-8")
    port = int(os.getenv("QUANTCI_LOCAL_PORT", "8000"))
    application = create_app()
    application.state.live_engine = engine
    print(f"QuantCI: http://127.0.0.1:{port}", flush=True)
    print(f"Owner credential file: {access_file}", flush=True)
    try:
        uvicorn.run(application, host="127.0.0.1", port=port, log_level="warning")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
