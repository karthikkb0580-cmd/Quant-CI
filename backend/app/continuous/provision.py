import argparse
import json
from uuid import UUID, uuid4

from sqlalchemy import select, update

from backend.app.continuous.auth import issue_credential, utcnow
from backend.app.continuous.tables import credentials, owners
from backend.app.database import create_postgres_engine, database_url


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Provision local operator-managed owner credentials"
    )
    parser.add_argument("--name")
    parser.add_argument("--owner-id", type=UUID)
    parser.add_argument("--revoke", type=UUID)
    parser.add_argument("--days", type=int, default=90)
    args = parser.parse_args()
    if not 1 <= args.days <= 365:
        parser.error("days must be between 1 and 365")
    url = database_url()
    if not url:
        parser.error("DATABASE_URL is required")
    engine = create_postgres_engine(url)
    try:
        with engine.begin() as connection:
            if args.revoke:
                changed = connection.execute(
                    update(credentials)
                    .where(credentials.c.id == args.revoke)
                    .values(revoked_at=utcnow())
                )
                if not changed.rowcount:
                    parser.error("Credential not found")
                result = {"revoked": str(args.revoke)}
            else:
                owner_id = args.owner_id or uuid4()
                if args.owner_id:
                    if (
                        connection.execute(
                            select(owners.c.id).where(owners.c.id == owner_id)
                        ).scalar_one_or_none()
                        is None
                    ):
                        parser.error("Owner not found")
                else:
                    if not args.name or not 1 <= len(args.name.strip()) <= 200:
                        parser.error("Supply an owner name of 1–200 characters")
                    connection.execute(
                        owners.insert().values(
                            id=owner_id, name=args.name.strip(), created_at=utcnow()
                        )
                    )
                record, token = issue_credential(
                    connection, owner_id, "Owner access", ["owner"], args.days
                )
                result = {
                    "owner_id": str(owner_id),
                    "credential_id": str(record["id"]),
                    "token": token,
                    "expires_at": record["expires_at"].isoformat(),
                }
        print(json.dumps(result))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
