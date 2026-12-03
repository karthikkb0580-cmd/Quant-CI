# Quant Ci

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
### Continuous Test Intelligence Platform

Quant Ci helps teams understand their repositories, learn from CI execution history, and select tests within an estimated execution budget.

The platform combines repository analysis, authenticated JUnit ingestion, repository-specific test history, mandatory test policies, shadow evaluation, and explicitly enabled pytest selection. It also includes historical evaluation and optional machine learning, classical optimization, and quantum computing research.

[![CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml)

[Website](https://quant-ci-tawny.vercel.app) ·
[Backend](https://quantci-api.onrender.com) ·
[GitHub](https://github.com/karthikkb0580-cmd/Quant-CI) ·
[Deployment Guide](docs/DEPLOYMENT.md)

---

## Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Local Setup](#local-setup)
- [Repository Workspace](#repository-workspace)
- [CI Integration](#ci-integration)
- [Selection and Readiness](#selection-and-readiness)
- [API Reference](#api-reference)
- [Configuration](#configuration)
- [Database and Migrations](#database-and-migrations)
- [Testing and Verification](#testing-and-verification)
- [Docker](#docker)
- [GitHub, Vercel, and Render Deployment](#github-vercel-and-render-deployment)
- [Verify a Public Deployment](#verify-a-public-deployment)
- [Historical Evaluation](#historical-evaluation)
- [Optimization and Research](#optimization-and-research)
- [Security and Operational Boundaries](#security-and-operational-boundaries)
- [Troubleshooting](#troubleshooting)
- [Limitations and Future Work](#limitations-and-future-work)
- [Contributing](#contributing)
- [Documentation and Project Links](#documentation-and-project-links)
- [Author and Acknowledgements](#author-and-acknowledgements)

---

## Overview

Running every test on every change can consume substantial CI time. Choosing fewer tests introduces a different problem: determining which tests must run, which tests are worth prioritizing, and when the available evidence is insufficient to make that decision.

Quant Ci supports this workflow:

1. Register a repository in an operator-managed workspace.
2. Connect a trusted CI workflow using a scoped credential.
3. Collect exact pytest test identities and execute the full suite.
4. Ingest sanitized JUnit reports.
5. Build repository-specific execution history.
6. Evaluate recommendations against complete full-suite results in shadow mode.
7. Explicitly enable selective execution when the configured requirements are satisfied.
8. Continue periodic full-suite execution to refresh the evidence.

The API produces recommendations and stores execution history. Tests execute in the repository’s trusted CI runner.

Quant Ci also retains its source review, manual optimization, historical optimization, and offline research capabilities.

---

## Features

### Repository workspace

Available at `/app/repositories`.

- Repository registration and ownership isolation.
- Repository configuration, archive, and restore.
- Observed test inventory and execution history.
- Repository statistics and readiness indicators.
- Recommendation history and selection explanations.
- Shadow evaluation analytics.
- Mandatory and critical test policies.
- Expiring, scoped integration credentials.
- Credential revocation.
- Downloadable GitHub Actions workflow template.
- Loading, empty, error, and unauthorized states.

### Continuous test intelligence

- Authenticated JUnit ingestion.
- Validation of repository, run, job, attempt, and report identity.
- Transactional duplicate handling.
- Separate observations for retries.
- Temporal history eligibility checks.
- Smoothed historical failure estimates.
- Estimated test durations.
- Mandatory-aware budget selection.
- Conservative fallback to full execution.
- Matched shadow evaluation.
- Explicit pytest selective execution.
- Periodic full-suite validation.

### Source review and optimization

- GitHub repository analysis.
- ZIP, Python source, and notebook input.
- Static source inspection.
- Test discovery and dependency analysis.
- Change-impact analysis tools.
- Structured review reports.
- Manual risk-based optimization.
- Historical risk-based optimization when the required history is available.

Static analysis tools do not automatically provide complete source-to-test impact mapping for continuous selective execution.

### Deployment and engineering

- React frontend and FastAPI backend.
- PostgreSQL persistence.
- Alembic migrations.
- Production startup migrations.
- Database-aware readiness checks.
- Separate production and research dependency sets.
- Multi-stage Docker build.
- GitHub Actions regression checks.
- Production container startup and restart verification.
- Frontend/backend commit identification.
- Public deployment verification workflow.

---

## Architecture

```mermaid
flowchart TB
    Developer[Developer] --> UI[React workspace]

    subgraph Hosting
        UI --> Proxy[Vercel API proxy]
        Proxy --> API[FastAPI on Render]
    end

    subgraph Application
        API --> Review[Source review and static analysis]
        API --> Repositories[Repository ownership and credentials]
        API --> History[JUnit ingestion and temporal history]
        API --> Selection[Mandatory-aware test selection]
        API --> Analytics[Shadow analytics and readiness]
    end

    Repositories --> DB[(PostgreSQL)]
    History --> DB
    Selection --> DB
    Analytics --> DB

    subgraph TrustedCI[Trusted repository CI runner]
        Collection[pytest collection] --> Client[Quant Ci CI client]
        Client --> Execution[Full or explicitly selective execution]
        Execution --> Report[Sanitized JUnit report]
    end

    Client -->|Request recommendation| API
    Report -->|Authenticated ingestion| API

    subgraph Research[Optional offline research]
        Dataset[Historical CI datasets] --> Evaluation[Chronological evaluation]
        Evaluation --> Classical[Classical optimization]
        Evaluation --> Quantum[QUBO and QAOA experiments]
        Evaluation --> Artifacts[Evaluation artifacts]
    end

    Artifacts -.-> UI
```

The production application and offline research modules use separate dependency sets.

Live repository observations are stored separately from the historical research dataset. Research results do not become evidence for a newly registered repository.

---

## Technology Stack

| Area | Technologies |
| --- | --- |
| Frontend | React, Vite, React Router, JavaScript, CSS |
| Interface motion | GSAP |
| Frontend testing | Vitest, Testing Library |
| Browser testing | Playwright, axe |
| Backend | Python 3.14.10, FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Psycopg |
| Migrations | Alembic |
| Python checks | pytest, Ruff |
| Frontend checks | ESLint, Prettier |
| Runtime packaging | Docker, Docker Compose |
| CI | GitHub Actions |
| Hosting configuration | Vercel frontend, Render Docker API |
| Optional research | NumPy, Pandas, SciPy, scikit-learn, OR-Tools, Qiskit, Qiskit Aer |

Node.js 22 is used for frontend development and builds.

The local Compose configuration uses PostgreSQL 17.12.

Dependency versions are maintained in:

- `requirements-runtime.txt`
- `requirements.txt`
- `frontend/package.json`
- `frontend/package-lock.json`

---

## Repository Structure

```text
Quant-CI/
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── verify-deployment.yml
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── continuous/
│   │   ├── core/
│   │   ├── history/
│   │   ├── schemas/
│   │   ├── database.py
│   │   ├── deployment.py
│   │   ├── main.py
│   │   └── start.py
│   ├── migrations/
│   └── tests/
├── frontend/
│   ├── e2e/
│   ├── src/
│   │   └── data/
│   ├── package.json
│   ├── package-lock.json
│   ├── playwright.config.js
│   ├── vercel.json
│   └── vite.config.js
├── integrations/
│   ├── github-actions/
│   └── quantci_ci/
├── scripts/
│   ├── audit/
│   ├── evaluation/
│   └── validation/
├── src/
│   ├── data/
│   ├── evaluation/
│   ├── features/
│   ├── ml/
│   ├── optimization/
│   └── quantum/
├── tests/
├── results/
├── docs/
├── .env.example
├── .dockerignore
├── .gitignore
├── alembic.ini
├── compose.yaml
├── Dockerfile
├── render.yaml
├── requirements-runtime.txt
├── requirements.txt
└── README.md
```

Local credentials, virtual environments, dependencies, raw datasets, databases, and generated frontend build folders are excluded from version control.

---

## Local Setup

The examples below use PowerShell.

### 1. Prerequisites

Install:

- Git.
- Python 3.14.10.
- Node.js 22 and npm.
- Docker Desktop with Linux containers, or an accessible PostgreSQL instance.

Microsoft Edge is required for the repository’s current Playwright configuration.

### 2. Clone the repository

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
Set-Location Quant-CI
```

### 3. Create a Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

For the web application:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.txt
```

For development, the complete test suite, and optional research:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The production Docker image installs `requirements-runtime.txt`.

### 4. Configure PostgreSQL

For a fresh checkout, copy the environment template:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set a strong local database password.

```dotenv
QUANTCI_ENV=development

POSTGRES_DB=quantci
POSTGRES_USER=quantci
POSTGRES_PORT=55432
POSTGRES_PASSWORD=REPLACE_WITH_A_STRONG_LOCAL_PASSWORD

DATABASE_URL=postgresql+psycopg://quantci:URL_ENCODED_PASSWORD@127.0.0.1:55432/quantci
```

Replace both password placeholders with corresponding values. URL-encode special characters in the connection URL.

Start PostgreSQL:

```powershell
docker compose up -d postgres
docker compose ps
```

The Compose database port is bound to localhost. Database files persist in the Compose-managed volume.

### 5. Apply migrations

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

### 6. Build the frontend

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
```

### 7. Provision an owner credential

```powershell
.\.venv\Scripts\python.exe -m backend.app.continuous.provision --name "My workspace"
```

The command prints:

- Owner ID.
- Credential ID.
- Owner token.
- Expiration timestamp.

Save these values privately. The token is shown only when issued.

### 8. Start the application

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open:

| Page | Local URL |
| --- | --- |
| Application | http://127.0.0.1:8000 |
| Repository workspace | http://127.0.0.1:8000/app/repositories |
| Health | http://127.0.0.1:8000/api/v1/health |
| Readiness | http://127.0.0.1:8000/api/v1/readiness |
| Development API documentation | http://127.0.0.1:8000/docs |

Interactive API documentation is disabled in production.

### Frontend development server

For frontend development, keep the backend running on port 8000 and start Vite in a second terminal:

```powershell
Set-Location frontend
npm run dev
```

Open `http://127.0.0.1:5173`.

Vite proxies `/api` requests to the local backend.

---

## Repository Workspace

Open `/app/repositories` and connect using the owner token.

The usual setup sequence is:

1. Register a repository you are authorized to manage.
2. Review its settings and mandatory test policy.
3. Create a repository-scoped integration credential.
4. Download the workflow template.
5. Configure the target repository’s GitHub Actions secrets.
6. Run complete suites to establish repository history.
7. Review readiness and matched shadow evaluation.
8. Enable selective mode only when appropriate.

Repository registration creates an internal ownership association. It is not GitHub OAuth or proof of control over a GitHub repository.

### Credentials

Owner credentials manage repositories and integration credentials.

Repository credentials use scopes such as:

- `read`
- `reports`
- `optimize`

Credentials expire and can be revoked.

The frontend keeps the connected credential in component memory. Reloading or leaving the workspace requires reconnecting.

Administrative renewal and revocation are available through the provisioning CLI:

```powershell
python -m backend.app.continuous.provision --help
```

### Pagination

The workspace displays bounded result sets. Additional pages are available through the API.

Current UI bounds include:

- First 100 repositories.
- First 100 tests.
- Latest 50 runs.
- Latest 20 recommendations.
- Up to 50 integration credentials.

---

## CI Integration

Quant Ci includes a pytest integration client and a GitHub Actions template.

### Install the integration

In the repository whose tests will be monitored:

1. Copy `integrations/quantci_ci/`, preserving its package structure.
2. Install pytest and `defusedxml==0.7.1` alongside that project’s dependencies.
3. Copy `integrations/github-actions/quantci.yml` into `.github/workflows/quantci.yml`.
4. Adjust the Python version, dependency installation, branch configuration, and test paths for the target project.

### Configure secrets

| GitHub Actions secret | Purpose |
| --- | --- |
| `QUANTCI_API_URL` | Reachable HTTPS server origin, without an API path |
| `QUANTCI_REPOSITORY_ID` | Registered internal repository UUID |
| `QUANTCI_API_TOKEN` | Repository-scoped integration credential |

Use a repository credential for CI, rather than an owner credential.

### Default execution

```powershell
python -m integrations.quantci_ci.client --require-ingestion -- tests backend/tests -q
```

The paths after `--` are pytest arguments. Replace them with the target project’s actual test paths.

The client:

1. Collects exact pytest test identities.
2. Requests a recommendation when configured.
3. Runs the suite.
4. Sanitizes the JUnit report.
5. Submits execution results to Quant Ci.

Full-suite execution is the default.

A failing test keeps the CI job failed. With `--require-ingestion`, unavailable ingestion also fails an otherwise passing run.

For local use, supply the actual commit using `--commit`. GitHub Actions supplies commit and run metadata through its environment.

### Selective execution

Selective execution requires:

- Explicit repository opt-in.
- Sufficient repository history and matched shadow evidence.
- Successful readiness checks.
- The `--allow-selective` client option.

```powershell
python -m integrations.quantci_ci.client --require-ingestion --allow-selective -- tests backend/tests -q
```

The plugin validates selected identities, mandatory membership, and the candidate set before deselecting tests.

Tests retain pytest collection order. Recommendation ranking does not reorder fixture execution.

### Trusted workflow boundaries

The supplied template exposes integration credentials only on the trusted default branch.

Pull requests and other manual branches run without integration credentials. Automatic fork-PR ingestion is not supported.

---

## Selection and Readiness

### Historical risk estimates

For live repository history, the default smoothed estimate uses a Beta(1,1) prior:

```text
estimated failure probability = (failures + 1) / (pass/fail observations + 2)
```

New tests receive a prior estimate of 0.5 and are labeled as having limited history.

Skipped, errored, and unknown outcomes are counted separately from pass/fail observations.

Retries remain separate observations. These estimates are not a calibrated flaky-test model.

### Temporal eligibility

An observation is eligible only when both:

- Its event time precedes the recommendation cutoff.
- Its server availability time precedes the recommendation cutoff.

Later-ingested information cannot retroactively influence an earlier recommendation.

### Duration estimates

Live selection uses the larger of the eligible positive-duration mean and median.

Unknown or zero-only timing history remains unknown.

The budget represents estimated sequential test runtime. It is not a guarantee about CI wall-clock duration, parallel execution, setup costs, or runtime variance.

### Mandatory tests

Policies can protect:

- Explicit test IDs.
- Critical tests.
- Supplied markers and categories.
- New tests.
- Explicitly changed tests or files.
- Under-observed tests.
- Tests with stale history.

Callers must provide supported change metadata. Automatic coverage-based source-to-test mapping is not implemented.

Missing mandatory identities or unknown durations trigger conservative behavior. When mandatory tests exceed the budget, the response retains them and reports infeasibility.

### Default readiness requirements

| Requirement | Default |
| --- | ---: |
| Complete full-suite runs | 5 |
| Eligible observations | 20 |
| Duration coverage | Complete |
| Evaluable shadow runs | 5 |
| Observed failures | At least 1 |
| Aggregate shadow failure recall | At least 0.95 |

These are operator-configurable requirements, not a statistical guarantee.

A history with no observed failures leaves failure recall undefined.

Selective runs cannot reveal the outcomes of tests that were not executed. Matched full-suite shadow results provide the evidence used for evaluation.

Periodic full execution is forced according to configured cadence and staleness rules. Defaults include a 10-recommendation interval and a seven-day full-suite staleness threshold.

---

## API Reference

### Health and readiness

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Application liveness, revision, and capabilities |
| GET | `/api/v1/readiness` | Production database connectivity and migration readiness |

Production readiness returns HTTP 503 when PostgreSQL is unavailable or the migration revision is incomplete.

Development and test readiness report that the production database check was not performed.

Liveness is separate from database readiness.

### Repository API

All repository endpoints require bearer authentication and enforce ownership.

Base path: `/api/v1/repositories`

| Method | Suffix | Purpose |
| --- | --- | --- |
| GET | Base path | List owned repositories |
| POST | Base path | Register a repository |
| GET | `/{id}` | Retrieve repository configuration |
| PATCH | `/{id}` | Update, archive, or restore |
| POST | `/{id}/integrations` | Issue an integration credential |
| GET | `/{id}/integrations` | List integration credentials |
| DELETE | `/{id}/integrations/{credential_id}` | Revoke a credential |
| GET | `/{id}/workflow` | Download the workflow template |
| POST | `/{id}/reports` | Ingest a JUnit report |
| GET | `/{id}/tests` | Retrieve observed test statistics |
| PATCH | `/{id}/tests/critical` | Update critical test identities |
| GET | `/{id}/statistics` | Retrieve repository history statistics |
| GET | `/{id}/readiness` | Retrieve selection readiness |
| GET | `/{id}/runs` | Retrieve run history |
| POST | `/{id}/optimize` | Generate and persist a recommendation |
| GET | `/{id}/optimizations` | Retrieve recommendation history |
| GET | `/{id}/analytics` | Retrieve matched shadow analytics |

### Existing analysis and optimization APIs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/uploads` | Upload supported input |
| GET | `/api/v1/uploads/{upload_id}` | Retrieve upload information |
| DELETE | `/api/v1/uploads/{upload_id}` | Delete an upload |
| POST | `/api/v1/intelligence/github` | Analyze GitHub source |
| POST | `/api/v1/intelligence/source-file` | Submit source input |
| POST | `/api/v1/intelligence/uploads/{upload_id}/review` | Review uploaded source |
| GET | `/api/v1/static-analysis/uploads/{upload_id}` | Static analysis |
| GET | `/api/v1/test-discovery/uploads/{upload_id}` | Discover tests |
| POST | `/api/v1/test-impact/uploads/{upload_id}` | Evaluate test impact |
| POST | `/api/optimization/select` | Manual risk-based optimization |
| POST | `/api/optimization/select-from-history` | Historical optimization |
| GET | `/api/optimization/historical-tests` | Retrieve historical candidates |

Use development OpenAPI documentation for complete request and response schemas.

### Manual optimization example

```powershell
$body = @{
    candidates = @(
        @{
            test_id = "test_login"
            risk_score = 0.95
            estimated_duration = 10
        },
        @{
            test_id = "test_payment"
            risk_score = 0.85
            estimated_duration = 20
        },
        @{
            test_id = "test_dashboard"
            risk_score = 0.30
            estimated_duration = 15
        }
    )
    budget_seconds = 30
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/optimization/select" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

This stateless endpoint uses the supplied risks and durations. Repository-specific persistent recommendations use the authenticated repository API.

---

## Configuration

### Application settings

| Variable | Purpose |
| --- | --- |
| `QUANTCI_ENV` | `development`, `test`, or `production` |
| `DATABASE_URL` | PostgreSQL connection URL |
| `PORT` | Production startup port; defaults to 10000 |
| `QUANTCI_MAX_UPLOAD_BYTES` | General upload size limit |
| `QUANTCI_MAX_CONCURRENT_JOBS` | Supported analysis concurrency: 1 |
| `QUANTCI_CORS_ORIGINS` | Optional comma-separated allowed origins |
| `QUANTCI_BUILD_REVISION` | Revision for manually built production images |

The Render configuration sets the general upload limit to 20,000,000 bytes. JUnit ingestion has separate, stricter limits.

### Database pool settings

| Variable | Default |
| --- | ---: |
| `QUANTCI_DB_POOL_SIZE` | 5 |
| `QUANTCI_DB_MAX_OVERFLOW` | 5 |
| `QUANTCI_DB_POOL_TIMEOUT` | 10 seconds |
| `QUANTCI_DB_CONNECT_TIMEOUT` | 5 seconds |
| `QUANTCI_DB_STATEMENT_TIMEOUT_MS` | 30000 milliseconds |

### Supported database URL formats

```text
postgres://USER:PASSWORD@HOST:PORT/DATABASE
postgresql://USER:PASSWORD@HOST:PORT/DATABASE
postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE
```

The application normalizes supported URLs to the Psycopg driver.

Preserve SSL parameters required by the database provider.

### Revision metadata

- Vercel builds use `VERCEL_GIT_COMMIT_SHA`.
- Render uses its supplied `RENDER_GIT_COMMIT`.
- Manual Docker builds use `QUANTCI_BUILD_REVISION`.

The frontend publishes its revision in `/build.json`. The backend reports its revision through health and readiness responses.

Revision metadata does not change the frontend’s **Quant Ci** branding.

---

## Database and Migrations

PostgreSQL stores live ownership, credentials, repositories, runs, test observations, and recommendations.

| Migration | Purpose |
| --- | --- |
| `0001_history` | Historical data schema |
| `0002_ownership` | Owners, repositories, and credentials |
| `0003_ingestion` | Runs, test cases, receipts, and executions |
| `0004_selection` | Recommendations and selected tests |
| `0005_run_reference` | Repository/recommendation association constraint |

### Development migrations

```powershell
python -m alembic upgrade head
python -m alembic current
```

### Production startup

The Docker image starts with:

```powershell
python -m backend.app.start
```

Startup:

1. Validates configuration.
2. Connects to PostgreSQL.
3. Acquires a migration lock.
4. Applies Alembic migrations.
5. Starts Uvicorn after migration succeeds.

A startup migration failure prevents the server from starting.

The configured database account needs permission to apply the schema migrations.

### Historical dataset import

Schema migration does not import the research dataset.

If the expected local historical SQLite source has been prepared, the repository includes:

```powershell
python -m backend.app.history.migrate_sqlite --expected-rows 706691
```

Review the import configuration and target database before running it.

The recorded local migration preserved 706,691 existing historical executions. This does not establish that the public database contains those records.

---

## Testing and Verification

### Recorded verification

| Check | Recorded result |
| --- | --- |
| Clean-source Python regression, including PostgreSQL | 780 passed |
| Production-dependency backend tests | 289 passed |
| Frontend unit/integration tests | 20 passed |
| Earlier complete Edge browser verification | 17 passed |
| Python lint and formatting | Passed |
| Frontend lint and formatting | Passed |
| Frontend production build | Passed |
| Evaluation snapshot consistency | Passed |
| Production Docker build | Passed |
| Empty-database startup and migrations | Passed |
| Container frontend/API smoke checks | Passed |
| Container restart and idempotent migrations | Passed |

The production-dependency tests overlap with the full regression suite; the counts should not be added together.

The 17-test browser result belongs to the preceding application verification. It was not rerun during the final deployment-only changes.

### Full Python suite

Install `requirements.txt`, configure PostgreSQL, and run:

```powershell
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "2"

python -m pytest backend/tests tests --postgres -q
```

PostgreSQL integration tests use temporary isolated schemas. The configured test database account needs schema creation permission.

Without `--postgres`, PostgreSQL integration tests are skipped.

### Python checks

```powershell
python -m pip check
python -m ruff check backend src tests scripts/validation integrations
python -m ruff format --check backend src tests scripts/validation integrations
python -m scripts.validation.check_frontend_data
```

### Production-dependency backend tests

In an environment containing `requirements-runtime.txt`:

```powershell
python -m pip install pytest==9.2.0 httpx==0.29.0

python -m pytest backend/tests --postgres -q `
    --ignore=backend/tests/test_history_ml_baseline.py `
    --ignore=backend/tests/test_history_evaluate_optimizer.py
```

The two excluded files test offline ML experiments and remain covered by the full dependency suite.

### Frontend checks

```powershell
Push-Location frontend
npm ci
npm run lint
npm test
npm run format:check
npm run build
Pop-Location
```

### Browser checks

Build the frontend first.

Start an isolated browser-test server from the repository root:

```powershell
python -m scripts.validation.serve_continuous_preview
```

In a second PowerShell terminal at the repository root:

```powershell
$env:QUANTCI_TEST_URL = "http://127.0.0.1:8010"
$env:QUANTCI_BROWSER_SESSION = Join-Path (Get-Location) ".validation/browser-session.json"

Push-Location frontend
npm run test:e2e
Pop-Location
```

The current Playwright configuration uses Microsoft Edge.

Stop the preview server with Ctrl+C after testing. Normal shutdown removes its temporary credential file and database schema.

### Optional research compatibility check

With the full dependency environment installed:

```powershell
python -m scripts.validation.research_smoke
```

---

## Docker

The multi-stage image:

1. Builds the frontend using Node.js 22.
2. Installs the Python runtime dependencies.
3. Copies the frontend build into the application image.
4. Runs as a non-root user.
5. Applies migrations before starting the API.

### Build

```powershell
$revision = git rev-parse HEAD

docker build `
    --build-arg "QUANTCI_BUILD_REVISION=$revision" `
    -t quantci:local .
```

A local build includes uncommitted source changes. Its supplied revision label alone does not prove that it matches the committed tree.

### Verify the production image

```powershell
python -m scripts.validation.docker_smoke `
    --image quantci:local `
    --expected-revision $revision
```

The script creates:

- A temporary Docker network.
- An empty PostgreSQL container.
- An application container.

It verifies startup, migration readiness, frontend routes, API authentication, optimization, and restart behavior.

The script removes its temporary containers and network after verification.

### Run against a configured database

Provide a PostgreSQL URL reachable from inside the container through the host environment:

```powershell
docker run --rm `
    --name quantci-local `
    -p 127.0.0.1:8000:10000 `
    -e QUANTCI_ENV=production `
    -e DATABASE_URL `
    -e QUANTCI_MAX_UPLOAD_BYTES=20000000 `
    quantci:local
```

The example expects `DATABASE_URL` to be set in the invoking shell.

A container’s `localhost` refers to that container. A database running on the host or another container needs the appropriate reachable hostname.

---

## GitHub, Vercel, and Render Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the deployment checklist.

### GitHub Actions

`.github/workflows/ci.yml` runs:

- Full Python dependency and regression checks.
- Python lint and formatting.
- Frontend evaluation snapshot consistency.
- Frontend lint, tests, formatting, and build.
- PostgreSQL integration tests with production dependencies.
- Production Docker build.
- Container startup, migration, API, frontend, and restart verification.

### Vercel frontend

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Root directory | `frontend` |
| Framework | Vite |
| Node.js | 22 |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |

Enable **Automatically expose System Environment Variables** so the build receives `VERCEL_GIT_COMMIT_SHA`.

`frontend/vercel.json` contains:

- Build configuration.
- API proxy rules.
- SPA fallback routing.
- A non-cacheable build manifest header.

The frontend evaluation snapshot is stored inside `frontend/src/data`. The build does not require importing that snapshot from outside Vercel’s frontend root.

### Render API

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Runtime | Docker |
| Root directory | Repository root |
| Dockerfile | `./Dockerfile` |
| Docker context | `.` |
| Start command override | Empty; use the Docker CMD |
| Health check path | `/api/v1/readiness` |
| Automatic deployment | After CI Checks Pass |

Configure:

```dotenv
QUANTCI_ENV=production
DATABASE_URL=YOUR_PRIVATE_POSTGRESQL_CONNECTION_URL
QUANTCI_MAX_UPLOAD_BYTES=20000000
QUANTCI_MAX_CONCURRENT_JOBS=1
OMP_NUM_THREADS=1
MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1
```

Render supplies the service port and Git commit metadata.

`render.yaml` describes the intended configuration. An existing manually configured service must have matching dashboard settings; repository configuration does not automatically change every existing hosting project.

### PostgreSQL

Use a persistent PostgreSQL database reachable by the API.

Configure:

- Provider-required TLS settings.
- Migration permissions.
- Backups.
- A tested restoration process.
- Appropriate capacity and connection limits.

### Deployment sequence

1. Commit all changed and new source files.
2. Push to the configured production branch.
3. Confirm GitHub Actions passes.
4. Wait for Vercel and Render deployments.
5. Verify both services report the intended commit.
6. Run the public deployment verification workflow.

Vercel and Render deploy independently. A successful frontend deployment does not establish that the backend has updated.

---

## Verify a Public Deployment

Run **Verify public deployment** from GitHub Actions and enter the full commit SHA expected on both services.

Alternatively:

```powershell
$revision = git rev-parse HEAD

python -m scripts.validation.smoke_deployment `
    --frontend-url https://quant-ci-tawny.vercel.app `
    --api-url https://quantci-api.onrender.com `
    --expected-revision $revision
```

The verifier checks:

- Frontend and backend commit agreement.
- Expected application capabilities.
- Production database readiness.
- Frontend deep-link delivery.
- API proxy behavior.
- Authentication enforcement.
- Analytics and workflow route availability.
- Stateless optimization with a fractional duration budget.

It does not create repositories, credentials, or persistent execution history.

A failed verification can identify stale builds, mismatched commits, unavailable databases, missing routes, or incorrect proxy behavior.

### Frontend evaluation snapshot

Canonical report:

```text
results/evaluation/heldout_summary_v2.json
```

Frontend copy:

```text
frontend/src/data/heldout_summary_v2.json
```

When updating the report, update both files in the same commit.

Verify consistency with:

```powershell
python -m scripts.validation.check_frontend_data
```

---

## Historical Evaluation

The historical research dataset contains 706,691 CI execution records.

| Project | Historical records |
| --- | ---: |
| Apache ActiveMQ | 159,402 |
| Apache HBase | 547,289 |
| Total | 706,691 |

The source projects are:

- [Apache ActiveMQ](https://github.com/apache/activemq)
- [Apache HBase](https://github.com/apache/hbase)

These links identify the represented software projects. The execution dataset is maintained separately from their source repositories.

### Held-out evaluation scope

| Project | Evaluation groups | Candidate observations | Actual failures |
| --- | ---: | ---: | ---: |
| Apache ActiveMQ | 59 | 49,557 | 48 |
| Apache HBase | 82 | 88,765 | 25 |
| Combined | 141 | 138,322 | 73 |

Candidate counts represent observations across evaluation groups, not necessarily unique test identities.

### Failure recall

| Estimated runtime budget | Random mean | Shortest-test-first | Quant Ci |
| --- | ---: | ---: | ---: |
| 5% | 7.81% | 28.77% | 47.95% |
| 10% | 13.56% | 30.14% | 63.01% |
| 25% | 28.77% | 57.53% | 79.45% |
| 50% | 53.20% | 75.34% | 91.78% |
| 100% | 100.00% | 100.00% | 100.00% |

The random baseline is the mean across 30 evaluation seeds.

### Detected failures

| Budget | Detected failures |
| --- | ---: |
| 5% | 35 / 73 |
| 10% | 46 / 73 |
| 25% | 58 / 73 |
| 50% | 67 / 73 |
| 100% | 73 / 73 |

These are offline historical results. They do not establish production CI time savings, calibrated future failure probabilities, or equivalent results on other repositories.

### Evaluation methodology

- Chronological, build-grouped evaluation.
- Training-period risk estimates.
- Training-derived duration estimates.
- Held-out execution groups.
- Comparison with random and shortest-test-first baselines.
- Separate evaluation of optional research methods.

### Artifacts

```text
results/evaluation/heldout_summary_v2.json
results/evaluation/heldout_comparison_v2.csv
results/evaluation/method_comparison_v2.json
results/history/chronological_split_v2.json
```

Raw datasets and large generated databases are excluded from version control.

---

## Optimization and Research

### Budget-constrained selection

For candidate test `i`:

- `r_i` is an estimated risk score.
- `d_i` is an estimated duration.
- `x_i` indicates whether the test is selected.
- `B` is the execution budget.

The basic objective is:

```text
maximize: sum(r_i × x_i)

subject to:
sum(d_i × x_i) <= B
x_i ∈ {0, 1}
```

Live repository selection additionally applies mandatory-test policies, readiness checks, and conservative fallbacks.

The greedy strategy prioritizes optional candidates using risk relative to estimated duration. It does not guarantee the globally optimal solution.

### Classical and ML research

Optional experiments include:

- Historical and smoothed failure baselines.
- Logistic regression.
- Random selection.
- Shortest-test-first selection.
- Risk-aware greedy selection.
- OR-Tools optimization.
- Budget sensitivity and failure recall analysis.

### Quantum research

The research modules include:

- QUBO formulation.
- Ising conversion.
- QAOA experiments.
- Qiskit Aer simulation.
- Comparison with classical approaches.

The production web application does not require quantum hardware or the optional quantum dependency stack.

Recorded small-instance experiments do not establish quantum advantage or large-scale production feasibility.

---

## Security and Operational Boundaries

### Implemented controls

- Owner and repository authorization.
- Scoped, expiring, revocable credentials.
- Cryptographically random bearer secrets.
- Hashed credential storage.
- Constant-time credential comparison.
- Cross-owner resource isolation.
- Composite database constraints.
- Transactional ingestion and duplicate handling.
- Bounded XML parsing.
- DTD, entity, and external-reference rejection.
- Sanitized CI report artifacts.
- Request size and processing limits.
- Non-cacheable authenticated repository responses.
- Non-root production container.
- Production API documentation disabled.

### Report limits and privacy

JUnit ingestion includes bounds on XML size, test records, node count, and nesting depth.

Raw report XML, stack traces, and console logs are not stored in PostgreSQL.

Test names and pytest node IDs are retained. Avoid embedding secrets in test names or parametrized identifiers.

### CI execution boundary

The server does not execute submitted repository tests.

pytest collection and execution run in the trusted CI process, where repository imports and hooks can execute code. Use trusted workflows and avoid exposing unrelated secrets to those jobs.

The client removes its integration token from the pytest child environment.

### Operational requirements

An internet-facing deployment still needs suitable:

- TLS termination.
- Request and concurrency limits.
- Rate limiting.
- Secret management.
- Monitoring.
- PostgreSQL backups and restoration procedures.
- Capacity planning.

Passing automated tests does not establish that every deployment configuration or workload is safe.

---

## Documentation and Project Links

| Resource | Location |
| --- | --- |
| Deployment guide | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| Continuous intelligence guide | [docs/CONTINUOUS_INTELLIGENCE_DELIVERY.md](docs/CONTINUOUS_INTELLIGENCE_DELIVERY.md) |
| Implementation phase log | [docs/CONTINUOUS_INTELLIGENCE_PROGRESS.md](docs/CONTINUOUS_INTELLIGENCE_PROGRESS.md) |
| GitHub repository | [Quant-CI](https://github.com/karthikkb0580-cmd/Quant-CI) |
| GitHub Actions | [Workflow runs](https://github.com/karthikkb0580-cmd/Quant-CI/actions) |
| Website | [Quant Ci](https://quant-ci-tawny.vercel.app) |
| Backend | [Render API](https://quantci-api.onrender.com) |
| Health | [API health](https://quantci-api.onrender.com/api/v1/health) |
| Readiness | [API readiness](https://quantci-api.onrender.com/api/v1/readiness) |

Older verification documents describe their recorded verification phase. Use the deployment guide and commit verification workflow to assess a new deployment.

---

## Author and Acknowledgements

**Karthik K B**

B.Tech — Artificial Intelligence and Machine Learning

[GitHub profile](https://github.com/karthikkb0580-cmd)

Quant Ci is built on open-source tools including Python, React, FastAPI, PostgreSQL, SQLAlchemy, pytest, scikit-learn, OR-Tools, Qiskit, Docker, and GitHub Actions.

Historical research includes execution records associated with Apache ActiveMQ and Apache HBase.

Reported results remain specific to their datasets, evaluation methods, and recorded environments.
````
