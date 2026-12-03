from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    revision: str
    capabilities: list[str]


class ReadinessResponse(BaseModel):
    status: str
    upload_limit_bytes: int
    max_concurrent_jobs: int
    database: str
    revision: str
