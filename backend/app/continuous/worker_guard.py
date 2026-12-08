from contextlib import contextmanager

from sqlalchemy import text


SOURCE_WORKER_LOCK = 817430503


@contextmanager
def source_worker_guard(engine):
    with engine.connect() as connection:
        acquired = connection.scalar(
            text("SELECT pg_try_advisory_lock(:key)"),
            {"key": SOURCE_WORKER_LOCK},
        )

        connection.commit()

        try:
            yield bool(acquired)

        finally:
            if acquired:
                try:
                    released = connection.scalar(
                        text("SELECT pg_advisory_unlock(:key)"),
                        {"key": SOURCE_WORKER_LOCK},
                    )

                    connection.commit()

                    if not released:
                        connection.invalidate()

                except BaseException:
                    connection.invalidate()
                    raise
