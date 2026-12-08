from alembic import context

from backend.app.continuous.job_tables import background_jobs

from backend.app.continuous.collection_tables import metadata as live_metadata
from backend.app.database import create_postgres_engine, database_url
from backend.app.history.tables import metadata


def run_migrations():
    supplied = context.config.attributes.get("connection")
    if supplied is not None:
        context.configure(
            connection=supplied, target_metadata=[metadata, live_metadata]
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    url = database_url()
    if not url:
        raise ValueError("Set DATABASE_URL before running Alembic")

    if context.is_offline_mode():
        context.configure(
            url=url, target_metadata=[metadata, live_metadata], literal_binds=True
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_postgres_engine(url)
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection, target_metadata=[metadata, live_metadata]
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
