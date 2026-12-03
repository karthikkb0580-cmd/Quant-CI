# Live repository implementation and security

## Initial audit

Initial revision: `f410f18b0fb0c01d7d2d60102cf77c6247013e2d`. Initial branch: `main`; working tree clean. Changes are on `feature/live-repository-intelligence`. No commit, push, or deployment was requested or performed.

The repository already implemented PostgreSQL ownership/credential tables, secure JUnit parsing, transactional/idempotent live ingestion, temporal statistics, classical optimization, mandatory policies, shadow evaluation, pytest integration, and revision-aware deployment. These were reused. Missing areas were automated historical artifact collection and a production UI independent of precomputed research results. Frontend is React/JSX, not TypeScript; it was preserved to avoid an unrelated rewrite.

Inspected areas include backend entry points/routes, live and research tables, migration chain, authentication, ingestion, statistics, optimizer, CI integration, workflow/deployment configuration, runtime/full dependencies, frontend routes/hooks, static snapshots, and regression/browser tests. The initial frontend baseline passed 20 tests. Initial sandboxed backend attempts stalled; the first completed backend regression run occurred after initial changes and passed 256 tests with 38 database tests skipped. It is not a pristine-revision baseline result.

## Persistence and migration

Migration `0006_collections` is additive:

- `live_collections`: repository-scoped jobs, bounded options, run snapshots and completed-artifact checkpoints, summaries, timestamps, cancellation and error codes.
- `live_repositories.github_metadata`: verified external ID metadata, workflows, language/visibility/default branch, access-check time, and explicit read-only authority.
- `live_runs.source_type` and `source_metadata`: live versus historical evidence, workflow/run/artifact/report identifiers, and unverified completeness. Existing runs default to the existing live CI source. The run-mode constraint also permits `unknown`, and exit code becomes nullable so historical collection never invents a full-suite mode or process exit status.

Existing history tables and datasets are retained. SQLAlchemy metadata includes the new table for migration drift checking. Historical observations use existing test/run/execution/receipt tables and uniqueness constraints. Source identities avoid combining unrelated reports under a purported job. Exact pytest IDs are retained; reconstructed JUnit IDs also include available file paths. Existing reconstructed identities without a file path are not automatically merged with richer identities.

Before production migration: take a PostgreSQL custom-format backup, verify its restoration in an isolated database, record the current Alembic revision and application revision, then run `python -m alembic upgrade head`. Readiness requires the current revision. Keep the backup and old application build for recovery. This migration deliberately refuses a destructive downgrade; restore a verified backup for schema rollback. The schema is compatible with existing data, but the new UI requires the new API.

## Security decisions

| Threat | Control and remaining boundary |
|---|---|
| Cross-tenant access | Existing owner/repository scopes checked before each API operation; collection performs periodic authorization and revocation checks |
| Forged ownership | Public metadata/read access never confers GitHub ownership; no repository write action is implemented |
| Credential exposure | Transient GitHub secrets, Pydantic secret fields, sanitized errors, no storage/logging of token values, no returned download URLs |
| SSRF and redirects | Only constructed GitHub REST paths; HTTPS download hosts allowlisted; no arbitrary download endpoint; redirects never forward authorization |
| Rate limits and outages | Timeouts, bounded exponential retries/jitter, Retry-After/reset handling, finite job execution window, resumable failure states |
| ZIP traversal/bombs | No filesystem extraction; reject absolute/traversing paths, symlinks, encrypted entries, duplicates and nested archives; expanded size, ratio and entry limits |
| XML entities/resource abuse | Reused defusedxml parser forbids DTD/entities/external access; report bytes, tree depth/nodes and test counts bounded |
| Replay/duplicate ingestion | Repository/run/artifact/report identities, checksums and existing transactional receipts; checkpoints written after ingestion so replay after interruption is safe |
| Untrusted outcomes | Workflow success/failure is metadata only; parsed test outcomes remain explicit; ambiguous retries are skipped; historical completeness is unverified |
| Sensitive reports | Store required execution metadata only; do not persist stdout, stderr, failure text, full XML, or artifact credentials |
| XSS/SQL injection | React escapes displayed text; SQLAlchemy bound parameters; test IDs and repository URLs remain validated and bounded |
| Resource exhaustion | One active collector through a database advisory lock, bounded runs/artifacts/reports, 14-minute worker time limit, existing API request limits |
| Statistical overconfidence | Full-suite/shadow gates retained; at least 20 observed failures required; policy thresholds are explicitly not confidence guarantees |

Background tasks are durable in intent/checkpoint, not durable in-memory execution. Restarts can interrupt work; manual/CLI resume resupplies credentials. Collection authorization may be revoked between bounded operations; it is rechecked at the next boundary. The response cache is per client, limited to 32 bounded entries; it is not a persistent ETag store.

Archive buffers are bounded in memory and no downloaded archive members are written to disk. XML files exceeding limits, invalid encodings or unsafe structure are rejected. A mixed artifact may have earlier valid reports ingested before a later invalid report; its job is partial, and receipt deduplication keeps retry safe.

## Evidence and product boundaries

The dashboard, collection progress, outcome history, daily trend table, estimates, recommendation history and readiness come from authenticated repository APIs. Zero is reserved for actual observed empty counts. Unknown ratios and durations are null. Historical reports do not establish job/attempt association unless evidence exists; the current collector skips rerun artifacts and stores initial-run report jobs as unattributed.

Historical observation time uses the workflow update timestamp as a conservative proxy; source metadata records that provenance and the frontend labels it as evidence time. It is not a verified individual test-completion timestamp. Historical execution mode is unknown and exit code is null.

There is no GitHub App installation/OAuth flow, webhook receiver, automatic token persistence, or claim of ML calibration. Existing provisioned owner authentication remains in place. A server-scoped GitHub token is not silently reused across tenants. CI execution happens on authorized runners, never in the production API process.

Official API references checked during implementation:

- [GitHub artifacts API](https://docs.github.com/en/rest/actions/artifacts)
- [Workflow runs API](https://docs.github.com/en/rest/actions/workflow-runs)
- [Workflows API](https://docs.github.com/en/rest/actions/workflows)
- [REST API best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)

The current client sends GitHub REST API version `2026-03-10`, as shown in the official documentation reviewed for this implementation. Fine-grained authenticated collection needs Actions read permission. Public discovery does not prove that artifact download is available without authentication.
