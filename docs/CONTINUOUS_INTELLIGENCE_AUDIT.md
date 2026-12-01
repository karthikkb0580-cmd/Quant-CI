# Continuous intelligence upgrade audit

Audit date: 2026-12-02. Frontend branding remains **Quant Ci**.

## Existing implementation

The React/Vite workspace has manual selection, research-history selection, static repository review, and session-only CSV previews. FastAPI serves the built frontend and retains its existing routes. SQLAlchemy Core, psycopg, and Alembic manage the historical PostgreSQL store. `ci_executions` and `import_sources` hold the research dataset; they do not implement user ownership or live CI runs.

The online greedy optimizer handles fractional budgets. Offline `src/optimization` and `src/quantum` contain OR-Tools and QAOA research, with regression coverage. Source review does not execute submitted code. Upload sessions have expiring bearer capabilities but are temporary and store their capability in local metadata. These capabilities are not repository accounts.

## Gaps and risks

- No persistent repository registration, owner authentication, scoped CI credentials, JUnit ingestion, live statistics, or shadow evaluation exists.
- CSV preview results disappear with the session and cannot serve as a CI history store.
- Research identities must never be used as history for newly registered repositories.
- Existing public clone/upload routes need deployment-level abuse controls. Local upload storage and concurrency locks are designed for one API process.
- Existing health/readiness responses do not prove database connectivity.
- The README contains explicitly marked placeholder deployment URLs. No successful public deployment is established by this audit.
- The Docker image currently installs all research dependencies, including quantum simulation. A separate runtime dependency set will keep normal API operation independent of those packages.
- Existing CI generates a JUnit artifact but does not ingest it, and it omits PostgreSQL integration tests unless explicitly configured.

## Baseline observations

Python 3.14.10 is installed. `pip check` and `ruff check backend src tests scripts/validation` pass. Frontend unit tests: 20 passed. The first full Python run produced 713 passes and 11 database setup errors because Docker was stopped. This is an environment failure, not a passing database baseline. The database checks must pass before schema implementation proceeds.

## Design decisions

Keep a modular monolith. Add repository-scoped live tables alongside the existing research tables. Use operator-provisioned owner bearer credentials, hashed high-entropy tokens, and expiring/revocable repository integration credentials. A supplied GitHub identifier is metadata, never proof of account ownership. Each operator-created owner controls only that owner's internal repositories.

Use bounded, hardened JUnit parsing and transactional idempotent ingestion. Distinguish run ID, workflow attempt, job, report, and execution attempt. Preserve unknown durations and skipped/error outcomes. Derive reproducible statistics from execution rows available before selection, including receipt time to prevent leakage from late uploads.

Start in shadow mode. Mandatory policy violations, unresolved identities, missing durations, insufficient history, stale history, and scheduled validation require explicit full-suite fallback. Recall is computed only from matched, complete full-suite outcomes; no failures means undefined recall.

## Planned files and verification

Create `backend/app/continuous/` for schema, authorization, repository management, JUnit ingestion, statistics, safety selection, and analytics. Add routers under `backend/app/api/`, immutable Alembic revisions, owner provisioning and CI client commands, a trusted-context GitHub Actions template, integration/security tests, and a small pytest demonstration repository. Add repository views to the existing React workspace.

Modify `backend/app/main.py`, migration metadata configuration, dependency files, `.env.example`, CI checks, deployment dependency installation, and README/documentation. Preserve existing API response shapes and research data. Do not push or deploy automatically.

Each implementation phase records its files, commands, observed tests, limitations, and remaining work in `docs/CONTINUOUS_INTELLIGENCE_PROGRESS.md`. Database tests run in disposable schemas, not against application records.
