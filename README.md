# QuantCI

QuantCI learns from repository-specific CI execution reports and recommends budget-aware test subsets. Critical tests stay protected, and incomplete evidence keeps CI in full-suite or shadow mode.

The production dashboard starts empty. It contains no preloaded benchmark results, synthetic test history, or sample performance metrics. The original research datasets and experiments remain optional assets.

## Workflow

Connect repository → collect history → inspect outcomes and data quality → configure a budget → generate a recommendation → measure full-suite outcomes.

1. Authenticate with the existing QuantCI owner credential.
2. Connect a GitHub repository. QuantCI verifies its accessible metadata and discovers workflows. Public read access is not proof of GitHub ownership.
3. Collect available JUnit artifacts, or install the CI integration when historical reports are unavailable.
4. Inspect repository-specific test statistics, daily outcomes, readiness reasons, and recommendations.
5. Supply a commit, candidate test IDs, and an estimated execution budget. The CI client performs actual pytest discovery; browser requests leave discovery unverified and use full-suite execution.
6. Use shadow evaluations before explicitly enabling selective execution. Unknown duration, unresolved mandatory tests, stale evidence, or periodic validation requirements trigger full-suite fallback.

## Architecture

```mermaid
flowchart LR
  UI[React repository workspace] --> API[FastAPI authentication and ownership]
  API --> C[Bounded Python collector]
  C --> GH[GitHub workflows and artifacts]
  GH --> ZIP[ZIP validation and secure JUnit parsing]
  ZIP --> ING[Transactional ingestion and receipts]
  CI[Trusted pytest CI client] --> ING
  ING --> DB[(PostgreSQL)]
  DB --> R[Temporal statistics and readiness]
  R --> O[Classical budget optimizer]
  O --> UI
  O --> CI
  RES[Optional research assets]
```

Existing authentication, repository scopes, integration credential revocation, source review, uploads, manual/CSV optimization, and CI clients are retained. Historical collection reuses the existing secure JUnit parser and ingestion service. No third-party repository code is executed by the collector.

## Installation

Use Python 3.14.10, Node 22, and PostgreSQL. Runtime dependencies are separate from the research/test environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-runtime.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` to your PostgreSQL connection string. Keep it out of source control. The application also supports `QUANTCI_ENV`, `QUANTCI_CORS_ORIGINS`, bounded database pool settings, and `QUANTCI_BUILD_REVISION`. See [deployment](docs/DEPLOYMENT.md) and [PostgreSQL setup](docs/POSTGRESQL.md).

```powershell
python -m alembic upgrade head
python -m backend.app.continuous.provision --name "My workspace"
python -m backend.app.start
```

The provision command displays an owner credential once. Save it securely and enter it in the repository workspace. Frontend credentials remain in memory and clear on disconnect or leaving the repository page. Owner credentials must not be used in CI.

For frontend development, run `npm ci` and `npm run dev` inside `frontend`; its API proxy targets localhost:8000. For a production bundle, run `npm run build`. Backend startup applies migrations before serving readiness. An empty migrated database requires no research files.

## Historical collection

The collector supports Python/pytest-compatible JUnit reports and generic JUnit identities. Other frameworks can supply JUnit observations but exact executable pytest IDs require `quantci.nodeid` properties.

Public workflow discovery can work without a GitHub token. Private repositories and authenticated artifact downloads require authorized access. Use a fine-grained token restricted to the repository with **Actions: read** and repository metadata access. Tokens submitted for connection or collection remain transient; they are excluded from persisted options, checkpoints, responses, and logs. A managed GitHub App installation flow is not implemented.

Defaults: 30 days, 100 completed workflow runs, 100 examined artifacts. API maxima: 365 days, 500 runs, 500 artifacts. Artifact name patterns are configurable. ZIP contents, not names, determine report validity. Downloads are limited to 20 MB, total expanded archives to 50 MB, individual XML reports to 5 MB, archives to 500 entries, and each report to 20,000 test observations. Parsing never extracts or executes archive files.

Collection is globally serialized with a PostgreSQL advisory lock. Jobs and checkpoints survive process restarts. Background work does not persist GitHub secrets: after interruption, resume with a new transient token. A queued/collecting job without updates for 15 minutes is shown as interrupted. Automatic restart recovery without resupplying credentials is intentionally not implemented. Retries are bounded, and long rate limits produce a resumable unavailable state.

Historical artifacts have **unverified completeness**. Workflow conclusions never become test outcomes. Reports are stored under explicit unattributed artifact/report identities; job identity remains null. Workflow reruns with ambiguous artifact-attempt association are skipped. These observations cannot count as verified full-suite or matched shadow evidence.

Repeated processing uses source identity and existing ingestion receipts, so it does not duplicate stored observations. A resumed job keeps its original run snapshot; create a new collection to discover later runs. New jobs provide incremental collection through receipt deduplication, not a claim of unlimited historical coverage.

CLI configuration uses environment variables, never command-line secrets:

```powershell
python -m integrations.python_collector.cli --days 30 --max-runs 100
python -m integrations.python_collector.cli --dry-run
python -m integrations.python_collector.cli --resume COLLECTION_UUID
python -m integrations.python_collector.cli --discover-url https://github.com/pytest-dev/pytest --max-runs 3
```

For server-backed jobs set `QUANTCI_API_URL` (HTTPS origin), `QUANTCI_REPOSITORY_ID`, `QUANTCI_API_TOKEN` (repository credential with read/reports scopes), and optionally `QUANTCI_GITHUB_TOKEN`.

The [scheduled workflow](.github/workflows/collect-history.yml) is disabled unless repository variable `QUANTCI_COLLECTION_ENABLED=true`. Add the same values as GitHub Actions secrets, then enable it explicitly. It runs daily at 03:37 UTC or on manual dispatch, prevents overlapping workflow runs, waits for completion, and uploads no report artifacts. No laptop needs to remain running; the configured backend must be available. Free-tier hosting sleep and usage limits still apply.

## Live CI integration and optimization

Download the workflow in the Integration tab. Follow [the CI template](integrations/github-actions/quantci.yml) and [the client](integrations/quantci_ci/client.py). Adjust test paths and dependency installation for your repository. Trusted default-branch runs use a scoped QuantCI credential. Untrusted pull requests continue to run the full suite without integration secrets.

The existing classical optimizer uses repository-local, temporally eligible evidence. Both observation time and ingestion availability must precede a recommendation. Bayesian-smoothed failure estimates are statistical estimates, not calibrated ML predictions. New and under-observed tests remain protected under repository policy. Mandatory tests exceeding a budget are preserved and reported as infeasible.

Readiness requires sufficient complete full-suite history, usable duration coverage, matched shadow outcomes, recall thresholds, freshness, and at least 20 observed failures. The minimum is an operator safety floor, not a statistical guarantee. Explicit repository opt-in and CI `--allow-selective` are still required. The original one-failure readiness behavior is no longer permitted.

## API

Development OpenAPI documentation: `/docs`. Production API documentation endpoints remain disabled.

New endpoints under `/api/v1/repositories`:

| Method and path | Purpose |
|---|---|
| `POST /connect` | Verify accessible GitHub metadata, then register under the authenticated QuantCI owner |
| `POST /{id}/collections` | Request bounded backfill or dry-run discovery |
| `GET /{id}/collections` | Paginated collection history |
| `GET /{id}/collections/{job}` | Status, counters, options, errors, interruption indicator |
| `POST /{id}/collections/{job}/cancel` | Request cancellation between bounded operations |
| `POST /{id}/collections/{job}/resume` | Resume a persistent checkpoint with transient authorization |
| `GET /{id}/collection-status` | Latest collection or null |
| `GET /{id}/data-quality` | Observed outcome counts, duration coverage, source breakdown, daily outcomes |

Existing repository, integration, reports, statistics, tests, runs, optimization, analytics, readiness, and policy endpoints are retained. Collection mutations require the existing repository reports scope; reads require read scope. Registration still requires an owner credential. Cross-owner access returns 404.

Research optimization endpoints are disabled in production. The standalone manual optimizer continues to accept user-supplied candidates and scores, clearly separated from repository history.

## Metric definitions

| Metric | Meaning |
|---|---|
| Unique observed tests | Distinct persisted identities in eligible repository history |
| Execution observations | Persisted observations, including separate explicit retries |
| Passed / failed / error / skipped / unknown | Actual parsed report categories; no workflow-derived labels |
| Historical failure rate | Failed / (passed + failed); null with no eligible outcomes |
| Observed duration coverage | Observations with known duration / all observations; null for no history |
| Readiness duration coverage | Tests with positive eligible duration / observed tests; null for no history |
| Average observed duration | Mean known report duration, including observed zero; null when absent |
| Estimated runtime | Estimated sequential duration; excludes setup, parallelism, and runner overhead |
| Failure recall | Detected failures / actual failures in eligible matched full-suite evaluations; null without ground truth/failures |
| Measured CI savings | Unavailable; no matched wall-clock savings measurement is implemented |
| Collection report observations | Observations in reports processed by that job, not newly inserted row count |
| Daily outcomes | Observed counts grouped by UTC execution date over the preceding 30 days |

No denominator or missing evidence is displayed as an invented zero. Observed empty collection counts can legitimately be zero. Identity provenance is `quantci.nodeid`/exact or JUnit metadata/reconstructed. Unknown durations remain null.

## Validation and deployment

```powershell
python -m pip install -r requirements.txt
python -m pytest backend/tests tests -q
python -m pytest backend/tests tests --postgres -q
python -m ruff check backend src tests scripts/validation integrations
python -m ruff format --check backend src tests scripts/validation integrations
python -m scripts.validation.check_frontend_data
```

The `--postgres` suite creates and removes isolated temporary schemas and needs a local test database account with schema-creation permission. Do not point test tooling at production.

Inside `frontend`, run `npm run lint`, `npm test`, `npm run format:check`, `npm run build`, and `npm run test:e2e` against a local preview. Browser integration fixtures are isolated and are never production observations.

Vercel/Render configuration and revision tracking are preserved. The new additive Alembic migration must run before the updated UI/API are released. Back up and restore-test the database first. See [migration and security notes](docs/LIVE_REPOSITORY_INTELLIGENCE.md) and the [validation report](docs/LIVE_VALIDATION.md) for actual checks and incomplete acceptance criteria. No production deployment is performed by this change.

## Research and limitations

Research snapshots and their previous UI are preserved under [research](research/README.md). Original Java datasets, results, models, and quantum experiments remain at their existing paths. They do not supply production repository predictions, and no quantum advantage is claimed. Production requirements do not load Qiskit or research model assets.

Historical artifacts may be missing, expired, inaccessible, non-JUnit, or ambiguous. Such cases produce empty/partial/error states, not synthetic observations. Authenticated private-repository collection, platform-managed GitHub App integration, fully automatic restart recovery, advanced ML calibration, and measured CI savings require further work or external validation. See the validation report for the public smoke-test outcome.
