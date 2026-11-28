import pytest

from backend.app.core.config import Settings


def test_default_configuration():
    settings = Settings()

    assert settings.max_upload_bytes == 500_000_000
    assert settings.hard_upload_ceiling_bytes == 1_000_000_000
    assert settings.max_concurrent_jobs == 1


def test_upload_limit_above_ceiling_rejected():
    with pytest.raises(ValueError):
        Settings(max_upload_bytes=1_000_000_001)


def test_zero_upload_limit_rejected():
    with pytest.raises(ValueError):
        Settings(max_upload_bytes=0)


def test_multiple_workers_rejected():
    with pytest.raises(ValueError):
        Settings(max_concurrent_jobs=2)


def test_invalid_environment_rejected():
    with pytest.raises(ValueError):
        Settings(environment="invalid")
