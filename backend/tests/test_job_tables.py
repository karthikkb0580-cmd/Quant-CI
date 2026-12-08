from sqlalchemy import inspect

from backend.app.continuous.job_tables import background_jobs


def test_background_job_table_exists(postgres):
    inspector = inspect(postgres)
    assert "live_background_jobs" in inspector.get_table_names()


def test_background_job_columns(postgres):
    inspector = inspect(postgres)
    actual = {
        column["name"]
        for column in inspector.get_columns("live_background_jobs")
    }
    assert actual == set(background_jobs.columns.keys())


def test_background_job_primary_key(postgres):
    inspector = inspect(postgres)
    primary_key = inspector.get_pk_constraint("live_background_jobs")
    assert primary_key["constrained_columns"] == ["id"]


def test_background_job_ownership_constraint(postgres):
    inspector = inspect(postgres)
    constraints = inspector.get_foreign_keys("live_background_jobs")

    assert any(
        constraint["constrained_columns"] == ["repository_id", "owner_id"]
        and constraint["referred_table"] == "live_repositories"
        for constraint in constraints
    )


def test_background_job_unique_active_index(postgres):
    inspector = inspect(postgres)
    indexes = inspector.get_indexes("live_background_jobs")

    assert any(
        index["name"] == "uq_background_job_active"
        and index["unique"]
        and index["column_names"] == ["repository_id", "job_type"]
        and index["dialect_options"].get("postgresql_where")
        for index in indexes
    )


def test_background_job_check_constraints(postgres):
    inspector = inspect(postgres)
    constraints = {
        constraint["name"]
        for constraint in inspector.get_check_constraints(
            "live_background_jobs"
        )
    }

    assert {
        "ck_background_job_status",
        "ck_background_job_type",
        "ck_background_job_attempts",
        "ck_background_job_lease",
        "ck_background_job_completion",
    }.issubset(constraints)
