<div align="center">

# QuantCI

### Run smarter. Test less. Validate continuously.

**A repository-aware continuous test intelligence and budget-constrained test selection platform.**

[![CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.14.10-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white)
![Qiskit](https://img.shields.io/badge/Qiskit-Optional%20Research-6929C4?logo=qiskit&logoColor=white)

[Website](https://quant-ci-tawny.vercel.app) · [Workspace](https://quant-ci-tawny.vercel.app/app/repositories) · [API](https://quantci-api.onrender.com/api/v1/health) · [GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions) · [Documentation](docs/DEPLOYMENT.md)

</div>

---

## Overview

QuantCI helps software teams understand their repositories, learn from real CI execution history, and prioritize tests under an estimated execution-time budget. It combines authenticated JUnit report ingestion, repository-local statistical risk estimation, mandatory-test policies, shadow evaluation, and a classical optimization engine.

Unlike indiscriminate test skipping, QuantCI defaults to full-suite execution when evidence is incomplete. Selective pytest execution requires explicit opt-in and readiness checks. Tests execute in the repository's trusted CI runner, not on the QuantCI API server.

The production workspace starts empty: historical observations and recommendations are derived from connected repositories and submitted reports, not preloaded research metrics. Separate offline experiments investigate machine learning, classical optimization, and quantum optimization with QAOA.

> **Project status:** Working engineering and research prototype. Production CI savings, statistically guaranteed failure recall, and quantum advantage have not been established. Public links identify configured deployment targets; their current deployment revisions and availability must be verified independently.

## Table of contents

- [Problem and solution](#problem-and-solution)
- [Features](#features)
- [System architecture](#system-architecture)
- [End-to-end workflow](#end-to-end-workflow)
- [Historical data collection](#historical-data-collection)
- [Risk estimation and optimization](#risk-estimation-and-optimization)
- [Execution modes and safety](#execution-modes-and-safety)
- [Database design](#database-design)
- [Technology stack](#technology-stack)
- [Repository structure](#repository-structure)
- [Getting started](#getting-started)
- [GitHub Actions integration](#github-actions-integration)
- [API reference](#api-reference)
- [Configuration](#configuration)
- [Testing and verification](#testing-and-verification)
- [Offline research](#offline-research)
- [Security and privacy](#security-and-privacy)
- [Deployment](#deployment)
- [Limitations and roadmap](#limitations-and-roadmap)
- [Troubleshooting](#troubleshooting)
- [Documentation and contributing](#documentation-and-contributing)

## Problem and solution

Modern CI pipelines can spend significant time executing large regression suites, even when only a small portion of a repository has changed. Running fewer tests can reduce execution cost, but it also risks missing regressions. QuantCI approaches this as a constrained decision problem, rather than assuming test skipping is always safe.

| Challenge | QuantCI approach |
| --- | --- |
| Expensive regression suites | Budget-aware test recommendations |
| Missing historical datasets | Bounded GitHub artifact discovery and live JUnit ingestion |
| New or rarely executed tests | Mandatory policies and exploration safeguards |
| Uncertain prediction quality | Shadow recommendations evaluated against full-suite outcomes |
| Stale or incomplete evidence | Conservative full-suite fallback |
| Unclear selection decisions | Test-level risk, duration, ranking, and reason information |
| Research-to-production gap | Separate offline ML and quantum experiments |

## Features

| Module | Capabilities |
| --- | --- |
| Repository workspace | GitHub connection, repository registration, ownership isolation, archive/restore, execution settings |
| Historical collector | Workflow and artifact discovery, bounded ZIP/JUnit processing, checkpointing, cancellation, resume, deduplication |
| Continuous intelligence | Exact pytest identities when available, execution history, failure and duration statistics, data-quality indicators |
| Recommendation engine | Historical risk scores, mandatory tests, estimated execution budgets, ranked selections and explanations |
| Shadow evaluation | Compare recommendations with complete observed outcomes; track caught and missed failures |
| CI integration | Scoped credentials, downloadable workflow, pytest discovery, sanitized JUnit reporting, explicitly enabled selective execution |
| Source review | GitHub source, ZIP, Python file and notebook analysis; static inspection, test discovery and impact-analysis tools |
| Manual optimizer | User-supplied candidate risks and durations, including CSV workflows |
| Frontend | Responsive workspace, light/dark themes, animated landing page, real Three.js processor scene, reduced-motion and WebGL fallback |
| Research | Chronological evaluation, ML baselines, OR-Tools experiments, QUBO, Ising conversion and QAOA simulation |

## System architecture

QuantCI separates user interaction, API services, persistent execution evidence, trusted test execution, and optional research. The diagrams describe the implemented logical architecture; they do not imply every service runs in a separate container.

```mermaid
flowchart TB
    DEV[Developer or QA engineer]
    UI[React and Vite workspace]
    DEV --> UI
    UI -->|HTTPS API proxy| API

    subgraph Backend[FastAPI application]
        API[API and request validation]
        AUTH[Ownership and scoped authorization]
        REPO[Repository management]
        COL[Historical collection service]
        ING[Transactional JUnit ingestion]
        STATS[Temporal statistics and data quality]
        READY[Readiness and shadow analytics]
        OPT[Mandatory-aware classical optimizer]
        REVIEW[Static source review and manual optimizer]
        API --> AUTH
        AUTH --> REPO
        AUTH --> COL
        AUTH --> ING
        AUTH --> STATS
        AUTH --> READY
        AUTH --> OPT
        API --> REVIEW
        STATS --> OPT
        READY --> OPT
    end

    subgraph External[External sources and trusted execution]
        GH[GitHub API and CI artifacts]
        CI[Trusted GitHub Actions runner]
        PY[pytest discovery and execution]
        XML[Sanitized JUnit report]
        CI --> PY --> XML
    end

    COL -->|Discover and download artifacts| GH
    GH -->|Bounded ZIP and XML parsing| COL
    COL --> ING
    CI -->|Request recommendation| API
    API -->|Full or selective recommendation| CI
    XML -->|Authenticated report upload| API

    subgraph Storage[Persistent data]
        DB[(PostgreSQL)]
    end
    REPO --> DB
    COL --> DB
    ING --> DB
    DB --> STATS
    DB --> READY
    OPT --> DB

    subgraph Research[Optional offline research]
        DATA[Historical research datasets]
        ML[ML and classical baselines]
        Q[QUBO and QAOA experiments]
        EVAL[Held-out evaluation]
        DATA --> ML --> EVAL
        DATA --> Q --> EVAL
    end

    classDef frontend fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef service fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef database fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef external fill:#fef3c7,stroke:#d97706,color:#78350f
    class UI frontend
    class API,AUTH,REPO,COL,ING,STATS,READY,OPT,REVIEW service
    class DB database
    class GH,CI,PY,XML external
```

### Responsibility boundaries

| Layer | Responsibility |
| --- | --- |
| Frontend | Visualization, configuration, source review, recommendation workflows |
| API | Input validation, authentication, repository authorization and orchestration |
| Collector | Retrieve available artifacts without executing repository source code |
| Ingestion | Parse reports, validate run identity, deduplicate and persist observations |
| Statistics | Calculate repository-local, temporally eligible risk and duration estimates |
| Optimization | Preserve mandatory tests and select optional tests under a budget |
| Trusted runner | Discover and execute tests, report genuine outcomes |
| PostgreSQL | Persistent ownership, credentials, history, jobs, policies and recommendations |
| Research | Offline experimentation; not a dependency of production predictions |

## End-to-end workflow

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant UI as QuantCI workspace
    participant API as FastAPI
    participant GH as GitHub API
    participant DB as PostgreSQL
    participant CI as Trusted pytest runner

    Dev->>UI: Connect repository with owner credential
    UI->>API: Register accessible repository
    API->>GH: Verify metadata and discover workflows
    GH-->>API: Repository metadata
    API->>DB: Save repository registration
    Dev->>UI: Request historical collection
    UI->>API: Start bounded collection
    API-->>UI: Collection job identifier
    API->>GH: Discover runs and available artifacts
    GH-->>API: Available JUnit artifacts or empty result
    API->>DB: Store valid observations and checkpoints

    CI->>CI: Collect pytest candidates
    CI->>API: Request selection for commit and budget
    API->>DB: Read temporally eligible history and policy
    API-->>CI: Recommendation and execution mode
    alt Explicit opt-in and readiness checks pass
        CI->>CI: Execute validated selected tests
    else Full or shadow mode
        CI->>CI: Execute configured full suite
    end
    CI->>API: Upload sanitized JUnit report
    API->>DB: Persist validated observations and receipt
    UI->>API: Request history and readiness analytics
    API-->>UI: Actual observed outcomes and explanations
```

1. Connect a GitHub repository in the workspace using a QuantCI owner credential.
2. Collect available historical artifacts or install the CI integration to collect future reports.
3. Review observed tests, data quality, execution history and readiness reasons.
4. Request a recommendation using discovered candidates and an estimated time budget.
5. Evaluate selections in shadow mode while executing the configured full suite.
6. Explicitly enable selective execution only after reviewing the evidence and risk policy.

## Historical data collection

The collector supports pytest-compatible JUnit XML and generic JUnit test identities. Exact executable pytest IDs require the `quantci.nodeid` property; generic JUnit identities are reconstructed and may not be suitable for selective execution.

```mermaid
flowchart LR
    A[GitHub repository] --> B[Completed workflow runs]
    B --> C[Artifact discovery]
    C --> D{Accessible valid JUnit?}
    D -->|Yes| E[Validate ZIP and XML limits]
    E --> F[Parse outcomes and durations]
    F --> G[Check identity and ingestion receipts]
    G --> H[(PostgreSQL observations)]
    D -->|No| I[Record missing or unavailable evidence]
    H --> J[Data quality and risk statistics]
    I --> J
```

| Collection setting | Default | Maximum |
| --- | ---: | ---: |
| History window | 30 days | 365 days |
| Workflow runs | 100 | 500 |
| Examined artifacts | 100 | 500 |
| Downloaded archive | — | 20 MB |
| Expanded archive | — | 50 MB |
| Individual XML report | — | 5 MB |
| Archive entries | — | 500 |
| Observations per report | — | 20,000 |

- Historical artifacts may be missing, expired, inaccessible, or unrelated to testing. Workflow conclusions are not treated as test outcomes.
- Authorized GitHub artifact access may require a fine-grained token with repository metadata and Actions read permissions. Public access is not proof of repository ownership.
- Collection jobs use PostgreSQL checkpoints and a global advisory lock. Interrupted jobs can be resumed with transient authorization; automatic restart recovery is not implemented.
- Historical artifact completeness is unverified, so those records cannot by themselves establish matched full-suite or shadow evidence. Ambiguous rerun artifacts are skipped.
- Collection is idempotent through source identity and ingestion receipts. No valid reports means no invented observations.

CLI examples, with required credentials supplied through environment variables:

```powershell
python -m integrations.python_collector.cli --days 30 --max-runs 100
python -m integrations.python_collector.cli --dry-run
python -m integrations.python_collector.cli --resume COLLECTION_UUID
python -m integrations.python_collector.cli --discover-url https://github.com/pytest-dev/pytest --max-runs 3
```

The optional [scheduled collection workflow](.github/workflows/collect-history.yml) runs daily at 03:37 UTC when explicitly enabled with `QUANTCI_COLLECTION_ENABLED=true` and configured secrets. A reachable backend is still required.

## Risk estimation and optimization

### Statistical failure estimate

The current live estimator uses a beta-binomial posterior mean based on historical passed and failed observations:

$$
\widehat{p}_i = \frac{f_i + \alpha}{f_i + s_i + \alpha + \beta}
$$

Here $f_i$ is the number of failed observations, $s_i$ is the number of passed observations, and $\alpha, \beta$ are prior parameters (both default to 1). Skipped, error and unknown outcomes are tracked separately rather than silently converted into passes.

Both observation time and ingestion availability must precede the recommendation. The estimator is a statistical baseline, not a calibrated change-aware ML model. The current duration estimate uses the larger of the eligible mean and median positive duration when available.

### Budget-constrained selection

Given risk $r_i$, estimated duration $d_i$, a binary selection variable $x_i$, a time budget $B$, and mandatory-test set $M$:

$$
\text{maximize } \sum_{i=1}^{n} r_i x_i
$$

$$
\text{subject to } \sum_{i=1}^{n} d_i x_i \le B,
\qquad x_i \in \{0,1\},
\qquad x_i=1 \;\forall i\in M
$$

The live implementation reserves mandatory tests first and then ranks optional tests by risk per estimated second. It reports infeasibility rather than removing mandatory tests that exceed the budget. The greedy algorithm is fast, but does not guarantee a globally optimal knapsack solution.

Estimated duration is sequential test time, not measured end-to-end CI wall-clock time. Setup, fixtures, parallelism, collection and runner overhead can change actual runtime.

## Execution modes and safety

| Mode | Behavior |
| --- | --- |
| Full | Execute the configured full suite and collect observations |
| Shadow | Produce a recommendation but execute the configured full suite for comparison |
| Selective | Execute the recommended subset only when explicitly enabled and validated |

```mermaid
flowchart TD
    A[Discover candidate tests] --> B[Load policy and eligible history]
    B --> C{Verified discovery and usable evidence?}
    C -->|No| FULL[Run configured full suite]
    C -->|Yes| D[Reserve mandatory tests and optimize optional tests]
    D --> E{Feasible and mandatory tests resolved?}
    E -->|No| FULL
    E -->|Yes| F{Repository ready and selective opt-in?}
    F -->|No| SHADOW[Full execution with shadow recommendation]
    F -->|Yes| G{Periodic full suite due?}
    G -->|Yes| FULL
    G -->|No| H{CI client allows selection and validates candidate set?}
    H -->|No| FULL
    H -->|Yes| SELECT[Execute selected tests]
    FULL --> R[Ingest observed JUnit outcomes]
    SHADOW --> R
    SELECT --> R
```

### Default readiness policy

| Policy | Default |
| --- | ---: |
| Minimum complete full-suite runs | 5 |
| Minimum eligible observations | 20 |
| Minimum matched shadow runs | 5 |
| Minimum observed shadow failures | 20 |
| Minimum observed shadow failure recall | 95% |
| Stale history threshold | 14 days |
| Periodic full-suite interval | 10 recommendations or 7 days |
| Minimum observations per test | 3 |

These thresholds are configurable operator policies, not statistical safety guarantees. The browser does not certify complete discovery. CI selection also requires `--allow-selective`; the supplied workflow defaults to non-selective execution. Current discovery checks cannot prove every repository-specific pytest invocation covers its entire intended suite. Changed-test protection relies on change information supplied to the API; automated source-to-test impact mapping is not yet integrated into this live workflow.

## Database design

PostgreSQL persists repository-specific operational evidence. Alembic handles schema evolution. This is a conceptual entity relationship diagram; inspect the SQLAlchemy table definitions and migrations for exact columns and constraints.

```mermaid
erDiagram
    OWNER ||--o{ REPOSITORY : owns
    OWNER ||--o{ CREDENTIAL : issues
    REPOSITORY o|--o{ CREDENTIAL : scopes
    REPOSITORY ||--o{ COLLECTION : tracks
    REPOSITORY ||--o{ RUN : records
    REPOSITORY ||--o{ TEST_CASE : contains
    REPOSITORY ||--o{ OPTIMIZATION : requests
    RUN ||--o{ RECEIPT : receives
    RUN ||--o{ EXECUTION : contains
    TEST_CASE ||--o{ EXECUTION : observed_as
    OPTIMIZATION ||--o{ SELECTION : contains
    TEST_CASE o|--o{ SELECTION : references
    OPTIMIZATION o|--o{ RUN : evaluated_by

    REPOSITORY {
        uuid id PK
        string provider
        string mode
        json policy
    }
    RUN {
        uuid id PK
        string commit_sha
        string mode
        boolean complete
    }
    TEST_CASE {
        uuid id PK
        string canonical_id
        boolean critical
    }
    EXECUTION {
        string status
        float duration_seconds
        datetime observed_at
        datetime available_at
    }
    OPTIMIZATION {
        uuid id PK
        string commit_sha
        float budget_seconds
        string execution_mode
    }
    COLLECTION {
        uuid id PK
        string status
        json checkpoint
    }
```

Operational history is distinct from the optional offline research dataset. A clean production database does not require a research database import.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite, React Router, CSS, Lucide |
| Visual experience | Three.js, GSAP, locally served fonts |
| Backend | Python 3.14.10, FastAPI, Uvicorn, Pydantic |
| Persistence | PostgreSQL, SQLAlchemy, Psycopg, Alembic |
| Integration | GitHub REST API, GitHub Actions, pytest, JUnit XML, defusedxml |
| Optimization | Bayesian-smoothed statistics, greedy risk-per-second selection |
| Optional research | pandas, scikit-learn, OR-Tools, Qiskit, Qiskit Aer |
| Testing | pytest, Ruff, Vitest, Testing Library, Playwright, axe, ESLint, Prettier |
| Infrastructure | Docker, Vercel, Render, GitHub Actions |

## Repository structure

Selected directories and entry points (not an exhaustive tree):

```text
Quant-CI/
├── .github/workflows/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── continuous/
│   │   ├── core/
│   │   ├── history/
│   │   ├── uploads/
│   │   ├── database.py
│   │   ├── deployment.py
│   │   ├── main.py
│   │   └── start.py
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   └── App.jsx
│   ├── e2e/
│   ├── validation/
│   └── package.json
├── integrations/
│   ├── github-actions/quantci.yml
│   ├── python_collector/
│   └── quantci_ci/
├── scripts/validation/
├── docs/
├── research/
├── data/
├── results/
├── experiments/
├── models/
├── src/
├── tests/
├── .env.example
├── Dockerfile
├── render.yaml
├── requirements-runtime.txt
├── requirements.txt
└── README.md
```

Raw datasets and large generated assets may be excluded from version control.

## Getting started

### Prerequisites

- Git
- Python 3.14.10 (the repository's documented version)
- Node.js 22 and npm
- PostgreSQL, or Docker with Docker Compose

### 1. Clone and install backend dependencies

Windows PowerShell, from a development directory:

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
cd Quant-CI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-runtime.txt
```

Use `requirements.txt` instead for the complete research and test environment.

### 2. Configure PostgreSQL

For a fresh Docker-backed local database, run:

```powershell
.\scripts\setup_postgres.ps1
docker compose up -d --wait postgres
```

The setup script creates local credentials; skip it if `.env` already exists. Alternatively, copy `.env.example` to `.env` and configure an existing PostgreSQL instance. Example connection URL (replace placeholders):

```dotenv
QUANTCI_ENV=development
DATABASE_URL=postgresql+psycopg://quantci:YOUR_PASSWORD@127.0.0.1:55432/quantci
```

URL-encode special characters in the password. Never commit `.env` or credentials. For more details, see [PostgreSQL setup](docs/POSTGRESQL.md).

### 3. Migrate and provision an owner

```powershell
python -m alembic upgrade head
python -m backend.app.continuous.provision --name "My workspace"
```

Save the displayed owner credential securely. It is used for the repository workspace, not for CI workflows.

### 4. Start the backend

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Development API: `http://127.0.0.1:8000` · OpenAPI: `http://127.0.0.1:8000/docs`

### 5. Start the frontend

In a separate terminal, from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. The development proxy forwards API calls to port 8000. Enter the owner credential in the repository workspace to start using the live platform.

## GitHub Actions integration

1. Register the target repository and generate a repository-scoped integration credential in QuantCI.
2. Copy the [CI client](integrations/quantci_ci/) into the target repository and adapt its [workflow template](integrations/github-actions/quantci.yml) for your dependency installation, test paths and default branch.
3. Install pytest and `defusedxml` in the target project's CI environment.
4. Configure these GitHub Actions secrets:

| Secret | Purpose |
| --- | --- |
| `QUANTCI_API_URL` | HTTPS backend origin, without API path |
| `QUANTCI_API_TOKEN` | Scoped QuantCI integration credential (appropriate read, optimize and report permissions) |
| `QUANTCI_REPOSITORY_ID` | Registered QuantCI repository UUID |
| `QUANTCI_GITHUB_TOKEN` | Optional authorized GitHub token for historical collection |

Trusted CI invocation with required ingestion:

```powershell
python -m integrations.quantci_ci.client --require-ingestion -- tests -q
```

Only after readiness checks, risk review and explicit repository opt-in:

```powershell
python -m integrations.quantci_ci.client --require-ingestion --allow-selective -- tests -q
```

Replace `tests` with the intended complete suite configuration. The supplied workflow uses full-suite execution for untrusted pull requests without integration credentials. `--require-ingestion` can fail an otherwise successful CI job if report ingestion fails; choose this behavior deliberately. Never use an owner credential as a CI integration secret.

## API reference

The live repository API is rooted at `/api/v1/repositories`. Repository routes require the appropriate bearer credential; complete development schemas are available through `/docs`. Production disables interactive API documentation and offline research endpoints.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Service health, capabilities and revision |
| GET | `/api/v1/readiness` | Production database/migration readiness |
| GET / POST | `/api/v1/repositories` | List or register repositories |
| POST | `/api/v1/repositories/connect` | Connect accessible GitHub metadata |
| GET / PATCH | `/api/v1/repositories/{id}` | Repository details and settings |
| POST | `/api/v1/repositories/{id}/collections` | Start collection |
| GET | `/api/v1/repositories/{id}/collections` | Collection history |
| GET | `/api/v1/repositories/{id}/collections/{job}` | Collection job details |
| POST | `/api/v1/repositories/{id}/collections/{job}/cancel` | Request cancellation |
| POST | `/api/v1/repositories/{id}/collections/{job}/resume` | Resume from checkpoint |
| GET | `/api/v1/repositories/{id}/collection-status` | Latest collection |
| GET | `/api/v1/repositories/{id}/data-quality` | Data quality and observed outcomes |
| POST | `/api/v1/repositories/{id}/reports` | Authenticated JUnit ingestion |
| GET | `/api/v1/repositories/{id}/tests` | Observed test inventory |
| GET | `/api/v1/repositories/{id}/runs` | Execution runs |
| GET | `/api/v1/repositories/{id}/statistics` | Historical statistics |
| GET | `/api/v1/repositories/{id}/readiness` | Selective execution readiness |
| GET | `/api/v1/repositories/{id}/analytics` | Shadow analytics |
| POST | `/api/v1/repositories/{id}/optimize` | Generate recommendation |
| GET | `/api/v1/repositories/{id}/optimizations` | Recommendation history |
| PATCH | `/api/v1/repositories/{id}/tests/critical` | Update critical test policy |
| GET / POST | `/api/v1/repositories/{id}/integrations` | List or issue integration credentials |
| DELETE | `/api/v1/repositories/{id}/integrations/{credential_id}` | Revoke credential |
| GET | `/api/v1/repositories/{id}/workflow` | Download CI template |
| POST | `/api/v1/intelligence/github` | Inspect GitHub source |
| POST | `/api/v1/intelligence/source-file` | Submit source input |
| POST | `/api/v1/intelligence/uploads/{upload_id}/review` | Review an uploaded project |
| POST | `/api/optimization/select` | Stateless manual risk-based optimization |

### Manual optimization example

The following data is illustrative input, not a historical test result:

```powershell
$body = @{
    candidates = @(
        @{ test_id = "test_login"; risk_score = 0.95; estimated_duration = 10 },
        @{ test_id = "test_payment"; risk_score = 0.85; estimated_duration = 20 },
        @{ test_id = "test_dashboard"; risk_score = 0.30; estimated_duration = 15 }
    )
    budget_seconds = 30
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8000/api/optimization/select" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

This endpoint uses supplied scores and durations; it is separate from authenticated repository-specific recommendations.

## Configuration

| Environment variable | Purpose |
| --- | --- |
| `QUANTCI_ENV` | `development`, `test` or `production` |
| `DATABASE_URL` | PostgreSQL connection URL |
| `PORT` | Production startup port (default 10000) |
| `QUANTCI_CORS_ORIGINS` | Explicit allowed frontend origins |
| `QUANTCI_MAX_UPLOAD_BYTES` | General upload size limit |
| `QUANTCI_MAX_CONCURRENT_JOBS` | Supported analysis concurrency (1) |
| `QUANTCI_DB_POOL_SIZE` | Database pool size (default 5) |
| `QUANTCI_DB_MAX_OVERFLOW` | Additional pooled connections (default 5) |
| `QUANTCI_DB_POOL_TIMEOUT` | Pool checkout timeout (default 10 seconds) |
| `QUANTCI_DB_CONNECT_TIMEOUT` | Connection timeout (default 5 seconds) |
| `QUANTCI_DB_STATEMENT_TIMEOUT_MS` | Statement timeout (default 30000 ms) |
| `QUANTCI_BUILD_REVISION` | Revision metadata for manual builds |

Use `.env.example` and hosting secrets. JUnit and collector limits are separate from general upload limits.

## Testing and verification

### Recorded validation

| Check | Recorded result |
| --- | --- |
| GitHub Actions, main commit `30b9c87` | Successful CI run |
| Backend regression with PostgreSQL, 3 Dec 2026 | 811 passed, no skips |
| Prior full frontend unit regression | 28 passed |
| Prior full browser regression | 23 passed |
| Final minimal landing revision | 11 targeted browser scenarios verified |
| Frontend lint, formatting and build | Passed in recorded validation |
| Production Docker smoke tests | Passed in earlier backend validation |
| Public collection smoke test | 3 runs, 9 artifacts, 0 matching JUnit artifacts, 0 observations |
| Authenticated real GitHub artifact backfill | Not yet verified |

Sources: [CI run](https://github.com/karthikkb0580-cmd/Quant-CI/actions/runs/47249624415), [backend report](docs/LIVE_VALIDATION.md), [frontend report](frontend/validation/results.md). Counts refer to their recorded verification phases; the final landing revision did not repeat the entire earlier browser regression. These are not new test runs performed for this README.

### Backend checks

```powershell
python -m pip install -r requirements.txt
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "2"
python -m pytest backend/tests tests -q
python -m pytest backend/tests tests --postgres -q
python -m ruff check backend src tests scripts/validation integrations
python -m ruff format --check backend src tests scripts/validation integrations
python -m scripts.validation.check_frontend_data
```

Use a dedicated local test database with schema-creation permissions for PostgreSQL integration tests. Never point test tooling at a production database.

### Frontend checks

```powershell
cd frontend
npm ci
npm run lint
npm test
npm run format:check
npm run build
```

For browser integration tests, start the isolated preview helper from the repository root:

```powershell
python -m scripts.validation.serve_continuous_preview
```

In a second terminal from the repository root:

```powershell
$env:QUANTCI_TEST_URL = "http://127.0.0.1:8010"
$env:QUANTCI_BROWSER_SESSION = Join-Path (Get-Location) ".validation/browser-session.json"
cd frontend
npm run test:e2e
```

See the [frontend delivery notes](frontend/FRONTEND_DELIVERY.md) for preview requirements and recorded motion/accessibility checks.

## Offline research

The original research dataset contains **706,691 historical CI execution records** associated with Apache ActiveMQ and Apache HBase. These are research observations, not preloaded operational data for connected Python repositories.

| Research project | Historical observations | Held-out groups | Held-out observations | Held-out failures |
| --- | ---: | ---: | ---: | ---: |
| Apache ActiveMQ | 159,402 | 59 | 49,557 | 48 |
| Apache HBase | 547,289 | 82 | 88,765 | 25 |
| Combined | 706,691 | 141 | 138,322 | 73 |

### Recorded held-out failure recall

| Estimated duration budget | QuantCI detected failures | QuantCI recall |
| --- | ---: | ---: |
| 5% | 35 / 73 | 47.95% |
| 10% | 46 / 73 | 63.01% |
| 25% | 58 / 73 | 79.45% |
| 50% | 67 / 73 | 91.78% |
| 100% | 73 / 73 | 100.00% |

The historical evaluation uses chronological held-out execution groups, training-only risk and duration estimates, and comparisons with random and shortest-first baselines. Candidate observations are not necessarily unique tests. These results are dataset-specific and do not demonstrate measured production CI savings or equivalent Python-repository performance.

[Held-out summary](results/evaluation/heldout_summary_v2.json) · [Chronological split](results/history/chronological_split_v2.json) · [Research notes](research/README.md)

### Classical, ML and quantum experiments

The optional research code investigates statistical baselines, logistic regression, greedy selection, OR-Tools, QUBO formulation, Ising conversion and QAOA using Qiskit Aer.

```mermaid
flowchart LR
    D[Historical datasets] --> S[Chronological split]
    S --> R[Training-only risk and duration estimates]
    R --> C[Classical solvers]
    R --> Q[QUBO and QAOA simulator]
    C --> E[Held-out comparison]
    Q --> E
    E --> M[Recall, objective, feasibility and runtime]
```

QAOA is an offline research path. The production optimizer is classical and does not require quantum hardware, Qiskit, or research model files. No quantum speedup or advantage is claimed.

## Security and privacy

- Cryptographically generated bearer credentials, hashed storage, constant-time comparison, expiration and revocation.
- Repository-scoped authorization and cross-owner resource isolation.
- Transient GitHub credentials excluded from stored collection options and checkpoints.
- Bounded artifact processing, safe XML parsing, DTD/entity/external-reference rejection and transactional ingestion receipts.
- Sanitized JUnit reports; raw XML, stack traces and console logs are not persisted in PostgreSQL. Test names and node IDs remain data and should never contain secrets.
- The API does not execute third-party repository tests. pytest runs in a trusted CI process; its child environment excludes the QuantCI API token.
- Production API documentation is disabled; the production container runs as a non-root user.

Internet-facing operation additionally requires rate limiting, TLS, monitoring, backup/restore procedures, capacity planning, and independent security review. Automated checks are not a security certification.

## Deployment

The repository includes Vercel frontend configuration, a Render Docker service definition and GitHub Actions CI. The frontend and backend deploy independently; verify their revisions before relying on the public deployment.

```mermaid
flowchart LR
    DEV[Git push to main] --> CI[GitHub Actions checks]
    DEV --> V[Vercel frontend build]
    CI -->|Checks pass| R[Render Docker API]
    U[User browser] --> V
    V -->|HTTPS API proxy| R
    R -->|Persistent connection| DB[(PostgreSQL)]
    R --> GH[GitHub API]
```

| Component | Configuration |
| --- | --- |
| Vercel | Root `frontend`, Node 22, `npm ci`, `npm run build`, output `dist` |
| Render | Docker, repository root, `Dockerfile`, main branch, health check `/api/v1/readiness` |
| PostgreSQL | Persistent database, TLS as required, migration permissions and tested backups |
| Production startup | `python -m backend.app.start` validates configuration, applies migrations and starts the API |

Build and verify locally with Docker:

```powershell
$revision = git rev-parse HEAD
docker build --build-arg "QUANTCI_BUILD_REVISION=$revision" -t quantci:local .
python -m scripts.validation.docker_smoke --image quantci:local --expected-revision $revision
```

Verify a deployed revision:

```powershell
$revision = git rev-parse HEAD
python -m scripts.validation.smoke_deployment `
    --frontend-url https://quant-ci-tawny.vercel.app `
    --api-url https://quantci-api.onrender.com `
    --expected-revision $revision
```

See [deployment guide](docs/DEPLOYMENT.md). Back up and restore-test PostgreSQL before applying migrations to existing production data.

## Limitations and roadmap

| Priority | Limitation | Planned improvement |
| --- | --- | --- |
| P0 | Changed-file metadata is not automatically sent by the current CI client | Git diff integration with conservative fallback |
| P0 | Source-to-test impact mapping is incomplete for live selection | Dependency and coverage-aware change analysis |
| P0 | Discovery completeness can be affected by suite filtering | Authoritative suite inventory and configuration validation |
| P0 | Successful authenticated real-artifact collection remains unverified | Real authorized Python repository backfill and onboarding tests |
| P1 | Greedy selection may be suboptimal | CP-SAT / exact solver benchmarking and bounded fallback |
| P1 | Readiness thresholds are not confidence guarantees | Confidence-aware, time-separated and clustered shadow evaluation |
| P1 | Runtime estimates are not wall-clock savings | Matched CI benchmarks with fixture and parallelism overhead |
| P1 | Collection restart recovery requires manual resume | Durable worker leases and credential-aware recovery |
| P2 | Historical risk is not a change-aware calibrated ML model | Train and evaluate richer features against the baseline |
| P2 | Quantum advantage is not established | Controlled classical versus QAOA comparison |
| P2 | Enterprise security and scale remain unverified | Load testing, independent security assessment and access-control expansion |

These items are proposed future improvements, not currently implemented capabilities.

## Troubleshooting

| Symptom | Suggested checks |
| --- | --- |
| Database unavailable | Check `DATABASE_URL`, PostgreSQL availability, credentials and `python -m alembic current` |
| Empty repository dashboard | Connect a repository and ingest genuine JUnit reports; no research data is automatically loaded |
| No matching historical artifacts | Verify artifact retention, names, report format and authorized Actions access; install the CI integration if needed |
| Full-suite fallback | Review readiness reasons, mandatory policies, discovery completeness, duration coverage and budget |
| API unavailable from frontend | Confirm backend health, proxy configuration and matching deployed revisions |
| CI report ingestion failure | Check scoped token, repository ID, API URL, XML limits and backend availability |
| Browser motion unavailable | Reduced-motion preference and unsupported WebGL use conservative visual fallbacks |

## Documentation and contributing

- [Deployment](docs/DEPLOYMENT.md)
- [PostgreSQL](docs/POSTGRESQL.md)
- [Live repository intelligence](docs/LIVE_REPOSITORY_INTELLIGENCE.md)
- [Live validation](docs/LIVE_VALIDATION.md)
- [Frontend delivery](frontend/FRONTEND_DELIVERY.md)
- [Frontend verification](frontend/validation/results.md)
- [Research](research/README.md)
- [CI workflow template](integrations/github-actions/quantci.yml)

Contributions should preserve repository isolation, temporal evaluation boundaries, mandatory tests and conservative execution fallbacks. Add regression tests for behavior changes, run the relevant backend/frontend checks, and document any new assumptions or limitations. Never include credentials, raw private reports or generated secrets in commits.

## Author

**Karthik K B**  
B.Tech — Artificial Intelligence and Machine Learning  
[GitHub profile](https://github.com/karthikkb0580-cmd)

QuantCI builds on the open-source Python, React, FastAPI, PostgreSQL, pytest, OR-Tools and Qiskit ecosystems. The offline research includes historical execution records associated with Apache ActiveMQ and Apache HBase.

## License

No root `LICENSE` file was found in the reviewed revision. Do not assume an open-source distribution license until the repository owner specifies one.

---

<div align="center">

**QuantCI — Evidence-driven test selection, with conservative execution safeguards.**

[Explore QuantCI](https://quant-ci-tawny.vercel.app) · [View source](https://github.com/karthikkb0580-cmd/Quant-CI)

</div>
