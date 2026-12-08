import pytest

from backend.app.continuous.worker_guard import source_worker_guard


def test_worker_lock_acquisition(postgres):
    with source_worker_guard(postgres) as acquired:
        assert acquired


def test_worker_lock_exclusion(postgres):
    with source_worker_guard(postgres) as first:
        assert first

        with source_worker_guard(postgres) as second:
            assert not second


def test_worker_lock_released(postgres):
    with source_worker_guard(postgres) as first:
        assert first

    with source_worker_guard(postgres) as second:
        assert second


def test_worker_lock_released_after_failure(postgres):
    with pytest.raises(RuntimeError):
        with source_worker_guard(postgres) as acquired:
            assert acquired
            raise RuntimeError("Simulated worker failure")

    with source_worker_guard(postgres) as acquired:
        assert acquired
