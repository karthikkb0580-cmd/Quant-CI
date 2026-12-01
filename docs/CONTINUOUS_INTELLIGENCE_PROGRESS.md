# Continuous intelligence implementation

## Phase 0 — Audit

Inspected repository structure, README, dependencies, database schema/migration, routes, upload authorization, optimizers, deployment files, CI workflows, configuration, and tests. See `CONTINUOUS_INTELLIGENCE_AUDIT.md` for findings and design.

Observed baseline: 713 Python tests passed and 11 PostgreSQL tests initially failed to connect because Docker was stopped. Started the existing Docker installation and existing PostgreSQL container; reran all 11 database tests successfully. Frontend: 20 passed. Python 3.14.10; dependency consistency and Ruff checks passed. No deployment was performed.

## Phase 1 — Persistence and ownership

Added `continuous/tables.py`, `auth.py`, `schemas.py`, `provision.py`, `api/repositories.py`, migration `0002_ownership.py`, and ownership tests. Modified migration metadata, app router/CORS/error registration, and test fixtures.

The operator provisions owners locally. Bearer secrets contain 256 random bits and are stored only as SHA-256 hashes. Owner and repository integration credentials expire and can be revoked. Repository authorization uses internal owner IDs; supplied GitHub metadata grants no privileges. Integration credentials cannot manage repositories or create credentials. Archiving preserves data and revokes integrations. The new composite foreign key also prevents cross-owner credential associations at the database level.

No new dependency was required. Existing API routes and research tables remain unchanged. In isolated PostgreSQL schemas, all 16 ownership and migration regression tests passed. Credentials are returned once on creation; list responses exclude both secrets and hashes.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests/test_repository_ownership.py backend/tests/test_postgres_migration.py -q --postgres
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.app.continuous.provision --name "Local owner"
```

The provisioning command prints a secret once; run it privately and save the credential securely. No owner credential has been generated for the user's live database during development. Provisioning another credential for an existing owner uses `--owner-id`; revocation uses `--revoke CREDENTIAL_ID`. Operator access to the database is the trust boundary. This is not GitHub OAuth or proof of GitHub repository ownership.

Remaining phases: authenticated JUnit ingestion; live statistics/readiness; safety-aware selection; CI client/workflow; shadow evaluation; frontend integration; explicitly enabled selective execution; research verification; final integrated tests and documentation.
