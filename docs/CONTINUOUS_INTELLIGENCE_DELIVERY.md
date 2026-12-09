# Quant Ci continuous intelligence delivery

Updated 3 December 2026 (Asia/Calcutta).

## What is implemented

The existing React/FastAPI/PostgreSQL modular application now supports an owned repository lifecycle, authenticated JUnit ingestion, temporal repository-specific history, conservative mandatory-aware selection, matched shadow evaluation, and explicitly enabled pytest selection. Existing source review, upload handling, historical optimizer APIs, and optional research modules remain available. The landing page has a scrollable continuous-intelligence section and the frontend consistently uses Quant Ci.

The new workspace is `/app/repositories`. Its data comes from PostgreSQL, with loading, failure, unauthorized, and empty states. It includes repository registration, readiness, observed tests, CI history, recommendation explanations, integration credentials, workflow download, execution settings, and archive/restore. Lists are deliberately bounded: first 100 repositories/tests, latest 50 runs, latest 20 recommendations, and 50 credentials. Additional pages are available through the API.

## Local startup

Use Python 3.14.10 and Node 22. The existing `.env` database configuration and Docker installation were preserved. Start PostgreSQL with your existing Compose configuration, then run from the repository root:

```powershell
python -m venv .venv-runtime
.\.venv-runtime\Scripts\python.exe -m pip install -r requirements-runtime.txt
.\.venv-runtime\Scripts\python.exe -m alembic upgrade head
Push-Location frontend
npm ci
npm run build
Pop-Location
.\.venv-runtime\Scripts\python.exe -m backend.app.continuous.provision --name "My workspace"
.\.venv-runtime\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

The provisioning command prints an owner credential once. Run it privately, save it securely, and paste it into the repository workspace. No real owner credential was generated as part of verification. The browser keeps it in component memory only; navigating away or reloading requires reconnecting. Administrator credential renewal uses `--owner-id UUID`; revocation uses `--revoke CREDENTIAL_ID`. Keep the owner UUID and credential IDs in your secure administrative record.

Open `http://127.0.0.1:8000/app/repositories`. Register an authorized GitHub URL, create a repository integration credential, and follow Integration. Repository registration is an internal tenancy operation, not GitHub OAuth or proof of GitHub ownership.

For the full development/research environment, use the existing `requirements.txt`. Optional research dependencies are not needed to import or run the web application. The Dockerfile uses the runtime requirements; the modified full Docker image has not been rebuilt in this verification session.

## GitHub Actions setup

Copy `integrations/quantci_ci/` into the target repository, retaining the package structure. Install pytest and `defusedxml==0.7.1` with that project's dependencies. Copy `integrations/github-actions/quantci.yml` to `.github/workflows/quantci.yml`. The template is executable for this Python project; adjust its branch, Python version, test paths, and dependency installation for another project.

Configure repository secrets:

| Secret | Value |
| --- | --- |
| `QUANTCI_API_URL` | Reachable HTTPS origin of your Quant Ci server, without an API path |
| `QUANTCI_REPOSITORY_ID` | Registered internal repository UUID |
| `QUANTCI_API_TOKEN` | Repository-scoped credential created in Integration |

The default command is:

```powershell
python -m integrations.quantci_ci.client --require-ingestion -- tests backend/tests -q
```

Locally, supply `--commit` with the actual commit SHA; GitHub supplies `GITHUB_SHA`, run ID, attempt, branch, and job. Full-suite execution remains the default. The client asks for a recommendation after exact pytest collection, runs the suite, retains only sanitized XML, then ingests it. A failing test always leaves CI failed. `--require-ingestion` also fails a passing run if ingestion is unavailable. Selection/network/configuration errors conservatively execute the full suite.

The API checks repository mode, readiness, mandatory tests, budget and the periodic full-run policy before proposing a subset. The CI client applies a separate checkout safety check before passing a proposal to pytest. A full execution with a recommendation is recorded as a shadow run.

For a local comparison, pass `--base-commit <full-base-sha> --commit <checked-out-full-sha>`. The workflow supplies the pre-push SHA for pushes and the PR base SHA for the checked-out merge commit on pull requests. Manual dispatch has no implicit baseline. Both Git objects must be available locally. The client reads committed Python blobs and stores core candidate counts, reason codes and example dependency chains for each snapshot in `.quantci/code_findings.json`.

The current analyzer returns a detected core candidate or unknown impact. Both require the full configured pytest suite, including when `--allow-selective` is set and the API proposes a subset. A missing baseline, a checkout mismatch, incomplete evidence, or the 90-second analysis timeout also requires the full suite. A copied standalone client needs the matching QuantCI `backend.app.intelligence` analysis modules on its Python path to produce the dependency evidence. If they are unavailable it can still run tests and ingest results.

The workflow exposes integration credentials only on the trusted default branch. Pull requests and non-default manual branches run without them. Fork-PR ingestion is intentionally unsupported. There is no `pull_request_target`, remote artifact execution, or automatic workflow installation. Immutable action revisions were verified against the official Git repositories. See [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use) and [pytest JUnit output](https://docs.pytest.org/en/latest/how-to/output.html).

## Architecture and schema

`backend/app/continuous` contains authentication, tables, validation schemas, bounded XML parsing, transactional ingestion, temporal statistics, selection, shadow analytics, and request limits. `backend/app/api/repositories.py` is the HTTP boundary. Existing historical tables are separate from `live_*` records; public research history cannot become a new repository's evidence.

| Migration | Tables / change |
| --- | --- |
| `0002_ownership` | `live_owners`, `live_repositories`, `live_credentials` |
| `0003_ingestion` | `live_runs`, `live_test_cases`, `live_receipts`, `live_executions` |
| `0004_selection` | `live_optimizations`, `live_selections` |
| `0005_run_reference` | Composite repository/recommendation foreign key on runs |

Internal UUIDs identify repositories independently of names. A supplied GitHub numeric ID is optional metadata, never an authorization claim. Automatic GitHub rename/transfer synchronization is not implemented. Composite foreign keys enforce repository associations. Unique constraints cover registration, CI run/job/attempt, report identity/checksum, and per-test retry attempts. Migrations are additive; the local upgrade preserved all 706,691 pre-existing research executions. Alembic metadata comparison passed in isolated-schema tests.

## API

All paths below start with `/api/v1/repositories`, require a bearer credential, and enforce ownership. Owner credentials manage configuration; integration scopes are `read`, `reports`, and `optimize`.

| Method / suffix | Purpose |
| --- | --- |
| `GET`, `POST` `/` | List/register owned repositories |
| `GET`, `PATCH` `/{id}` | Read/configure/archive/restore |
| `POST`, `GET` `/{id}/integrations` | Issue/list expiring scoped credentials |
| `DELETE` `/{id}/integrations/{credential}` | Revoke credential |
| `GET` `/{id}/workflow` | Download the non-secret workflow template |
| `POST` `/{id}/reports` | Validate and ingest JUnit with immutable run metadata |
| `GET` `/{id}/tests` | Paginated temporal per-test statistics |
| `GET` `/{id}/statistics` | Counts, full-suite coverage, duration coverage |
| `GET` `/{id}/readiness` | Current state, requirements, operator thresholds |
| `GET` `/{id}/runs` | Paginated run history and mode filter |
| `PATCH` `/{id}/tests/critical` | Owner-controlled critical test identities |
| `POST` `/{id}/optimize` | Persist recommendation from current candidate discovery |
| `GET` `/{id}/optimizations` | Paginated immutable recommendation snapshots |
| `GET` `/{id}/analytics` | Matched shadow measurements and limitations |

The request/response schemas are in `continuous/schemas.py` and development OpenAPI at `/docs`. Production disables interactive API documentation. `/api/v1/health` reports liveness and the deployed revision. In production, `/api/v1/readiness` additionally checks PostgreSQL connectivity and the current migration revision, returning 503 when either check fails. See the [deployment guide](DEPLOYMENT.md) for automatic migrations, hosting settings, and post-push verification.

## Statistical and execution semantics

Pass/fail observations form the risk denominator; skipped, error, and unknown outcomes are counted separately. Retry attempts remain distinct observations and can affect estimates; this is not a retry-adjusted flaky-test model. Default smoothing is Beta(1,1), with posterior uncertainty exposed. New tests receive a 0.5 prior labeled limited history. No calibration or future detection guarantee is claimed.

Only observations whose event time **and server availability time** precede the recommendation cutoff are eligible. Duration uses the larger of the eligible positive-duration mean and median. Missing/zero-only timing history remains unknown. The budget is estimated sequential test runtime, not runner wall time. Runtime estimation is not a calibrated tail guarantee.

Mandatory policies include explicit IDs, critical flags, supplied markers/categories, new tests, explicitly changed tests/files, and under-observed or stale tests. The CI client supplies node IDs/markers/categories; automatic source-diff/coverage mapping is not implemented, so callers must supply change metadata when using that policy. Missing mandatory IDs and unknown timing trigger full execution. If mandatory duration exceeds the budget, the response retains those tests and reports infeasibility explicitly. Optional tests use the existing greedy risk-per-second strategy.

Default readiness requires 5 complete full-suite runs, 20 eligible observations, complete duration coverage, 5 evaluable shadow runs, at least 1 observed failure, and aggregate failure recall of 0.95. These are disclosed operator thresholds, not a statistical guarantee. Zero observed failures leave recall undefined. Selective runs cannot supply omitted-test ground truth. At most 100 latest linked runs are examined; reused recommendation IDs count at most once. Skips/errors/unknowns or missing/mismatched candidate identities disqualify a run from shadow certification.

Periodic full execution is forced after the configured recommendation interval (default 10), after 7 days without a full suite, or when readiness/history is stale. Unknown candidates and unsuccessful collection also conservatively fall back. Full-suite reports update future estimates; they never retroactively change stored recommendation snapshots.

## Security and privacy

Bearer secrets have 256 random bits and are stored as SHA-256 hashes with constant-time comparison. They expire, are revocable, and repository credentials cannot mint credentials or change owner policy. Cross-owner resources return 404. Archiving preserves history and revokes active integrations. Responses are non-cacheable and error logging omits request bodies/authorization.

XML rejects DTDs, entities, and external references, with 5 MB XML, 20,000 test-record, 150,000 node, and depth-32 limits. HTTP mutation bodies are capped at 8 MB with a 30-second read deadline. Request/identity lengths are bounded. A repository transaction lock protects concurrent idempotency. Raw XML, stack traces, and console logs are not stored in PostgreSQL. Client-retained artifacts remove failure/error text, log elements, and unrelated properties. Test names and node IDs are retained and can themselves contain sensitive parameter values; avoid putting secrets in test identifiers.

The service does not execute repository tests. pytest collection and execution occur in the trusted CI process; that code can execute imports/hooks and must not receive unrelated secrets. The client removes its integration token from pytest's child environment, but trusted-job isolation remains an operator responsibility. HTTPS is required for remote submission and redirects are disabled. localhost HTTP is allowed for local verification only.

No public signup, GitHub OAuth, SSO, distributed rate limiter, administrative audit UI, backup restore automation, retention scheduler, or organization-level RBAC is implemented. Internet exposure requires a trusted reverse proxy with TLS, request/concurrency/rate limits, secret management, monitoring, PostgreSQL backups, and tested restore procedures. These protections are operational requirements, not claims that a successful local test makes the service enterprise-ready.

## Verification and measurements

Final complete Python regression: **773 passed in 37.83 seconds**, including real PostgreSQL, CI subprocesses, input validation, bulk ingestion, and optional research modules. Frontend unit/integration tests: **20 passed**. Final Edge browser suite: **17 passed in 42.3 seconds**, covering desktop/mobile layouts, axe accessibility, existing project review, historical optimization, credential creation/revocation, workflow download, and repository settings. All four initially failing mobile cases were fixed. Ruff, ESLint, formatting checks, dependency consistency, and the production frontend build passed. Temporary browser credentials, their isolated database schema, and the preview server were removed after verification. No public deployment or GitHub-hosted workflow was executed.

The real HTTP end-to-end test executes three pytest runs in an isolated PostgreSQL schema. It verifies exact IDs, sanitized reports, failure exit status, mandatory selection, full-suite shadow ground truth, owner opt-in, actual selective execution, and updated statistics. Separate tests cover ownership/scopes/expiry/revocation, unsafe XML, duplicate and concurrent reports, partial reports, retries, cutoff leakage, unknown durations, infeasible mandatory budgets, missing identities, filtered discovery, and periodic validation.

One local 1,000-test sample measured ingestion **0.358 s**, duplicate detection **0.030 s**, selection **0.311 s**, and statistics **0.020 s** using FastAPI TestClient and Docker PostgreSQL. See `results/validation/continuous_performance.json`. This is one local sample with one client, not a load test, latency percentile, or throughput guarantee. Runtime savings from deployed CI have not been measured.

The separate four-qubit compatibility experiment used seed 42 and 512 shots: greedy 0.00017 s, OR-Tools 0.0068 s, QAOA optimization 0.192 s plus sampling 0.0014 s. All found a feasible objective of 0.9; 72.7% of sampled QAOA test subsets were budget-feasible. This does not establish quantum advantage. Existing chronological research comparisons (random, shortest-first, historical/smoothed baselines, greedy, classical, and quantum experiments) retain their own datasets, scopes, and limitations. They are not live repository accuracy evidence.

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
.\.venv\Scripts\python.exe -m pytest backend/tests tests --postgres -q --junitxml=.validation/continuous-final.xml
.\.venv\Scripts\ruff.exe check backend src tests scripts/validation integrations
.\.venv\Scripts\ruff.exe format --check backend src tests scripts/validation integrations
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.validation.research_smoke
Push-Location frontend
npm run lint
npm test
npm run format:check
npm run build
Pop-Location
```

For isolated browser verification, start `python -m scripts.validation.serve_continuous_preview` in one terminal. In a second terminal set `QUANTCI_TEST_URL=http://127.0.0.1:8010` and `QUANTCI_BROWSER_SESSION=E:/QuantCI/.validation/browser-session.json`, then run `npm run test:e2e` from `frontend`. Stop the preview with Ctrl+C; it removes its temporary credential file and database schema. Do not use this test owner for real CI.

## Production suitability and remaining limits

Suitable for a controlled, operator-managed single-service pilot, initially in shadow mode. Selective execution is implemented and tested, but an organization must establish its own acceptable evidence, mandatory tests, and full-suite cadence. There is no universal safety or coverage guarantee.

Unsupported or limited scenarios include automatic fork-PR ingestion, GitHub App ownership verification, automatic repository rename/transfer sync, automatic source-to-test impact mapping, non-pytest selective execution, distributed/sharded full-suite aggregation across jobs, automatic retry plugins with ambiguous identities, and multi-tenant internet exposure without external operational controls. Generic JUnit can be ingested when identities are unambiguous, but exact pytest IDs are required for pytest selection. Filtered suites are not certified complete.

No known unresolved failure remains in the verified paths after fixes; this is not proof that the software is bug-free. Real hosting, TLS, credentials, trusted workflow installation, backup/restore, load testing, and deployment-specific monitoring remain rollout work. The local application build and additive migrations are delivered; no public site is claimed to contain this upgrade.
