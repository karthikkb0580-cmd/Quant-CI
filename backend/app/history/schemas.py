import re
from datetime import UTC, datetime
from enum import Enum
from pathlib import PurePosixPath

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SHA_PATTERN = re.compile(r"^[0-9a-fA-F]{7,64}$")


class TestOutcome(str, Enum):
    passed = "passed"
    failed = "failed"
    skipped = "skipped"
    error = "error"


class HistoricalTestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    test_id: str = Field(min_length=1, max_length=1024)
    outcome: TestOutcome
    duration_seconds: float | None = Field(default=None, ge=0)


class HistoricalBuild(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository: str = Field(min_length=1, max_length=256)
    build_id: str = Field(min_length=1, max_length=256)
    commit_sha: str
    committed_at: datetime
    changed_files: list[str] = Field(min_length=1, max_length=10000)
    tests: list[HistoricalTestResult] = Field(min_length=1, max_length=100000)

    @field_validator("repository", "build_id")
    @classmethod
    def validate_identifier(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Identifier cannot be empty")

        return value

    @field_validator("commit_sha")
    @classmethod
    def validate_sha(cls, value):
        if not SHA_PATTERN.fullmatch(value):
            raise ValueError("Invalid commit SHA")

        return value.lower()

    @field_validator("committed_at")
    @classmethod
    def validate_timestamp(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Timestamp must include timezone information")

        return value.astimezone(UTC)

    @field_validator("changed_files")
    @classmethod
    def validate_changed_files(cls, values):
        normalized = []

        for value in values:
            if not isinstance(value, str):
                raise ValueError("Changed file path must be a string")  # noqa: TRY004 -- Pydantic validators require ValueError.

            path = value.replace("\\", "/").strip()

            if not path or path.startswith("/"):
                raise ValueError("Invalid changed file path")

            if ":" in path or "\x00" in path:
                raise ValueError("Invalid changed file path")

            parts = PurePosixPath(path).parts

            if ".." in parts or "." in parts:
                raise ValueError("Path traversal is not allowed")

            normalized.append(path)

        if len(normalized) != len(set(normalized)):
            raise ValueError("Duplicate changed file paths")

        return sorted(normalized)

    @model_validator(mode="after")
    def validate_test_ids(self):
        test_ids = [test.test_id for test in self.tests]

        if len(test_ids) != len(set(test_ids)):
            raise ValueError("Duplicate test IDs within build")

        return self


class HistoricalDataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    builds: list[HistoricalBuild] = Field(min_length=1, max_length=100000)

    @model_validator(mode="after")
    def validate_builds(self):
        keys = [(build.repository, build.build_id) for build in self.builds]

        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate repository/build ID")

        return self
