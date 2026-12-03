# Live repository validation report

Date: 2026-12-03. Original revision: `f410f18b0fb0c01d7d2d60102cf77c6247013e2d`. Feature branch: `feature/live-repository-intelligence`.

## Delivered behavior

Production UI research snapshots and version branding were removed. GitHub connection, bounded collection, persistent checkpoints, cancellation/resume, artifact security, source-aware ingestion, repository data-quality analytics, recommendation configuration, and stronger readiness rules are implemented. Existing ownership, authentication, source review, live CI integration, manual/CSV optimization, and research assets remain.

Backend mutations required by this phase precede the separately requested frontend-only transformation. That later phase will establish its own file-hash baseline to verify backend and workflow immutability.

## Actual checks

| Command/check | Observed result |
|---|---|
| Initial `npm test -- --reporter=dot` | 20 passed |
| First completed backend regression | 256 passed, 38 PostgreSQL tests skipped; not a pristine-revision baseline |
| Focused collector/security/PostgreSQL tests | 37 passed |
| Frontend `npm test -- --reporter=dot` after collection UI | 26 passed |
| `npm run test:e2e` with isolated preview | 17 passed; includes axe accessibility and responsive checks |
| Extended `test_ci_end_to_end.py --postgres` | Passed; 22 actual local pytest client runs, 43 observations, 20 matched failures required before opt-in |
| Python lint and formatting | Passed across backend, source, tests, validation scripts, and integrations |
| Frontend lint / formatting | Passed |
| `npm run build` | Passed |
| `python -m pip check` | No broken requirements |
| `python -m scripts.validation.check_frontend_data` | Passed; no production research snapshot imports |
| `git diff --check` | Passed; only Git line-ending conversion notices |

Final `python -m pytest backend/tests tests --postgres -q --tb=short`: **811 passed in 170.58 seconds**, with no skipped tests. All migrations and the finalized unknown-mode/nullable-exit-code schema were included.

Production Docker image build passed. `python -m scripts.validation.docker_smoke --image quantci-live-validation --expected-revision f151c3df57b3fc334d0a7311bfe9d8f62897f57b` passed against a disposable empty PostgreSQL container, including deep links, API proxy, authentication, analytics/workflow routes, fractional budgets, revision matching, readiness, container restart, and idempotent migrations.

Tests initially exposed three issues during implementation: repeated binary-float duration averages could exceed an exact budget; older CI tests expected opt-in after one failure; a migration check overlapped an in-progress nullable-column edit. Duration averaging now uses PostgreSQL numeric aggregation, CI tests enforce the stronger threshold, and the final suite runs against the finished schema. No failing tests were deleted to hide these changes.

## PostgreSQL and startup

The originally configured localhost:55432 database was unavailable. An isolated PostgreSQL 19 database was initialized under `.validation/live-postgres`, listening only on 127.0.0.1:55433. Tests use disposable schemas. Existing user or production databases were not migrated.

Validation includes schema creation from empty, repeated startup migration, SQLAlchemy/Alembic drift checks, migration from revision `0005_run_reference` preserving an existing owner, repository ownership, ingestion idempotency, and production startup while research-file access raises `FileNotFoundError`.

## Actual public collection attempt

Public repository: `pytest-dev/pytest`, GitHub ID `37489525`. No GitHub credential was used. The standalone discovery CLI and the real local API were exercised. The API collection used a 30-day window, a three-run limit, and a 20-artifact limit.

Observed result: 3 completed workflow runs discovered, 9 artifacts examined, 0 matching JUnit artifacts processed, 0 execution observations ingested. Artifacts exposed package/metadata/README outputs. The job reported `partially_completed` because its run limit was reached. Failure rate, duration coverage and average duration remained null, with no invented records. The result is preserved in `.validation/public-collection.json`.

This proves the inspected public discovery/empty-result path, not successful authenticated live JUnit backfill. Successful ingestion/deduplication is validated with deterministic test artifacts in isolated PostgreSQL schemas. Private-repository credentials and usable authorized artifacts were not supplied, so authenticated live ingestion remains unverified.

## Files

Created backend files: `api/collections.py`, `continuous/collection_tables.py`, `continuous/quality.py`, migration `0006_collections.py`, and collector/migration test modules.

Created collector package: `integrations/python_collector/{__init__,github_client,artifact_reader,collector,cli}.py`.

Created frontend files: collection panel and recommendation configuration components with tests. Modified landing/workspace/repository/optimizer pages, repository/optimizer hooks, API error rendering, and browser coverage.

Modified backend files: application router registration, repository connection API, production research-route guards, live tables/schemas/ingestion/JUnit/statistics/analytics, migration metadata registration, and relevant tests. Deployment context now excludes research/results/models/experiments through `.dockerignore`.

Created scheduled workflow: `.github/workflows/collect-history.yml`, opt-in only. Added `scripts/validation/collect_public_smoke.py`; changed production snapshot validation to enforce research isolation.

Relocated, not deleted: former frontend evaluation JSON/helper, EvaluationDemo and research Dashboard into `research/frontend`; prior README into `research/LEGACY_README.md`. Original Java datasets, evaluation files, models and experiments are untouched. Updated README and added architecture/security/migration/research documentation.

## Acceptance status and limitations

Implemented and locally exercised: empty production startup, no research metrics in production UI, verified repository connection, workflow discovery, secure mocked artifact processing, PostgreSQL ingestion/deduplication, persisted checkpoint/resume, truthful partial/empty states, repository analytics and optimization, cold-start fallback, protected mandatory tests, stronger readiness, ownership isolation, research separation, and security regressions.

Not complete or externally unverified:

- Successful real authenticated artifact ingestion: the public sample contained no matching JUnit reports, and no private token was supplied.
- Scheduled workflow execution and hosted Vercel/Render release: prepared but not enabled/deployed or independently verified.
- Fully automatic restart recovery: jobs/checkpoints persist; resume requires resupplying transient GitHub authorization. No token persistence or external worker infrastructure was added.
- General job/attempt attribution for reruns and verified historical full-suite completeness: ambiguous artifacts are skipped or retained as unverified, never promoted to readiness evidence.
- Measured CI savings, calibrated ML, confidence guarantees, and production quantum acceleration: not implemented or claimed.

The original acceptance criteria are therefore not all complete. Successful authorized live-artifact ingestion remains a release-validation task. Docker validation became possible after starting the existing local engine and passed. The agent did not push or deploy changes. A repository commit appeared during work (`f151c3d`); it was not created by an agent command in this session.
