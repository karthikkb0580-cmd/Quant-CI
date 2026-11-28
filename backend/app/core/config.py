from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_name: str = "QuantCI Live Analysis API"
    app_version: str = "2.0.0"
    environment: str = "development"
    max_upload_bytes: int = 500_000_000
    hard_upload_ceiling_bytes: int = 1_000_000_000
    max_concurrent_jobs: int = 1

    def __post_init__(self):
        if not 0 < self.max_upload_bytes <= self.hard_upload_ceiling_bytes:
            raise ValueError("Invalid upload limits")

        if self.max_concurrent_jobs != 1:
            raise ValueError("Only one concurrent job is supported")

        if self.environment not in {"development", "test", "production"}:
            raise ValueError("Invalid environment")


def get_settings() -> Settings:
    return Settings(
        environment=os.getenv("QUANTCI_ENV", "development"),
        max_upload_bytes=int(
            os.getenv("QUANTCI_MAX_UPLOAD_BYTES", "500000000")
        ),
        max_concurrent_jobs=int(
            os.getenv("QUANTCI_MAX_CONCURRENT_JOBS", "1")
        ),
    )
