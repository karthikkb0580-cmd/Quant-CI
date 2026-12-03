import logging
import os
import re
import time
from functools import lru_cache

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from backend.app.database import ROOT

logger = logging.getLogger("quantci.deployment")
MIGRATION_LOCK = 817430501
CAPABILITIES = ("repository-history", "shadow-evaluation", "pytest-selective-execution")


def build_revision() -> str:
    value = os.getenv("QUANTCI_BUILD_REVISION") or os.getenv("RENDER_GIT_COMMIT", "")
    return value.lower() if re.fullmatch(r"[a-fA-F0-9]{40,64}", value) else "unknown"


@lru_cache(maxsize=1)
def required_revision() -> str:
    return ScriptDirectory.from_config(
        Config(str(ROOT / "alembic.ini"))
    ).get_current_head()


def database_is_ready(engine: Engine) -> bool:
    with engine.connect() as connection:
        versions = set(
            connection.scalars(text("SELECT version_num FROM alembic_version"))
        )
        return versions == {required_revision()}


def migrate(engine: Engine, attempts: int = 6, delay: float = 5) -> None:
    for attempt in range(attempts):
        try:
            with engine.begin() as connection:
                locked = connection.scalar(
                    text("SELECT pg_try_advisory_xact_lock(:key)"),
                    {"key": MIGRATION_LOCK},
                )
                if locked:
                    configuration = Config(str(ROOT / "alembic.ini"))
                    configuration.attributes["connection"] = connection
                    command.upgrade(configuration, "head")
                    return
        except OperationalError:
            logger.warning(
                "Database connection unavailable during startup; attempt %s/%s",
                attempt + 1,
                attempts,
            )
        if attempt + 1 < attempts:
            time.sleep(delay)
    raise RuntimeError(
        "Database migration could not acquire a connection and migration lock"
    )
