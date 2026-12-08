import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from backend.app.database import database_url


@dataclass(frozen=True)
class Settings:
    app_name: str = "QuantCI Live Analysis API"
    app_version: str = "1.0.0"
    environment: str = "development"
    max_upload_bytes: int = 500_000_000
    hard_upload_ceiling_bytes: int = 1_000_000_000
    max_concurrent_jobs: int = 1
    source_worker_enabled: bool = False
    source_worker_poll_seconds: int = 3
    cors_origins: tuple[str, ...] = ()

    def __post_init__(self):
        if not 0 < self.max_upload_bytes <= self.hard_upload_ceiling_bytes:
            raise ValueError("Invalid upload limits")

        if not 1 <= self.source_worker_poll_seconds <= 60:
            raise ValueError("Invalid source worker polling interval")

        if self.max_concurrent_jobs != 1:
            raise ValueError("Only one concurrent job is supported")

        if self.environment not in {"development", "test", "production"}:
            raise ValueError("Invalid environment")

        for origin in self.cors_origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.netloc
                or parsed.path
                or parsed.query
                or parsed.fragment
                or parsed.username
            ):
                raise ValueError("Invalid CORS origin")


def get_settings() -> Settings:
    database_url()
    return Settings(
        environment=os.getenv("QUANTCI_ENV", "development"),
        source_worker_enabled=os.getenv(
            "QUANTCI_SOURCE_WORKER_ENABLED", "false"
        ).lower()
        == "true",
        source_worker_poll_seconds=int(
            os.getenv("QUANTCI_SOURCE_WORKER_POLL_SECONDS", "3")
        ),
        max_upload_bytes=int(os.getenv("QUANTCI_MAX_UPLOAD_BYTES", "500000000")),
        max_concurrent_jobs=int(os.getenv("QUANTCI_MAX_CONCURRENT_JOBS", "1")),
        cors_origins=tuple(
            filter(
                None,
                (
                    value.strip()
                    for value in os.getenv("QUANTCI_CORS_ORIGINS", "").split(",")
                ),
            )
        ),
    )
