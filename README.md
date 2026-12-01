# QuantCI

### AI-Assisted CI Test Prioritization and Runtime-Budget Optimization

![Python](https://img.shields.io/badge/Python-3.14-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql)
![Qiskit](https://img.shields.io/badge/Qiskit-Quantum-6929C4?logo=qiskit)
![Tests](https://img.shields.io/badge/Frontend_Tests-20%2F20-brightgreen)
![GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)

## 1. Project Overview

QuantCI is an AI-assisted software engineering platform designed to improve Continuous Integration (CI) workflows through intelligent test prioritization, historical failure prediction, repository analysis, and runtime-budget optimization.

Instead of executing every available test after every code change, QuantCI identifies relevant and high-risk tests and selects a subset that fits within a specified execution-time budget.

The project combines software engineering, machine learning, classical optimization, and experimental quantum computing.

## 2. Key Results

| Metric | Result |
|---|---:|
| Historical execution records | 706,691 |
| ActiveMQ execution records | 159,402 |
| HBase execution records | 547,289 |
| Historical repositories | 2 |
| Held-out observed failures | 73 |
| Failure recall at 5% runtime budget | 47.95% |
| Failure recall at 10% runtime budget | 63.01% |
| Failure recall at 25% runtime budget | 79.45% |
| Failure recall at 50% runtime budget | 91.78% |
| Failure recall at 100% runtime budget | 100% |
| Historical local Python tests passed | 701 |
| Frontend unit tests passed | 20 |
| Historical browser tests passed | 11 |
| Latest local frontend build time | 2.56 seconds |
| Frontend modules transformed | 1,618 |

The research results represent retrospective evaluations under estimated runtime budgets rather than measured production CI wall-clock savings.

## 3. Problem Statement

Modern software repositories contain large test suites that can require significant execution time and computational resources.

Traditional CI systems frequently execute complete test suites regardless of the scope or risk of individual code changes.

This introduces several challenges:

- Increased CI execution time
- Delayed developer feedback
- Higher computational costs
- Redundant test execution
- Inefficient resource utilization
- Delayed detection of software failures

QuantCI addresses these challenges using historical test intelligence and budget-constrained test selection.

## 4. Project Objectives

- Identify high-risk software tests.
- Analyze repositories and source code.
- Discover test dependencies.
- Predict test failure risk using historical information.
- Estimate test execution duration.
- Optimize test selection under runtime constraints.
- Compare machine learning and historical baselines.
- Evaluate classical and quantum optimization techniques.
- Provide an interactive software analysis platform.

## 5. Key Features

### Repository Intelligence

- Public GitHub repository analysis
- Project ZIP analysis
- Python source code inspection
- Jupyter Notebook inspection
- Static source analysis
- Test discovery
- Dependency-aware test impact analysis
- Source-level risk identification

### Machine Learning Intelligence

- Historical failure probability estimation
- Logistic regression experiments
- Historical baseline comparison
- Feature engineering
- Chronological dataset splitting
- Commit-disjoint evaluation
- Historical duration estimation
- Cold-start handling

### Test Optimization

- Runtime-budget configuration
- Risk-based test prioritization
- Greedy optimization
- Risk-per-second selection
- OR-Tools optimization experiments
- Classical algorithm benchmarking
- Estimated runtime savings

### Quantum Computing Research

- Quadratic Unconstrained Binary Optimization
- Ising model formulation
- Quantum Approximate Optimization Algorithm
- Qiskit simulation
- Hybrid classical-quantum experiments
- Classical versus quantum benchmarking

Quantum optimization is an experimental research component and does not establish quantum advantage.

### Interactive Dashboard

- React-based user interface
- Project review workspace
- Test optimization workspace
- Historical evaluation visualization
- Manual risk scoring
- Historical risk scoring
- CSV history preview
- Responsive application interface

## 6. System Architecture

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[FastAPI Backend]

    C --> D[Repository Intelligence]
    C --> E[Historical Intelligence]
    C --> F[Test Impact Analysis]
    C --> G[Optimization Engine]

    D --> H[Static Analysis]
    D --> I[Test Discovery]

    E --> J[(PostgreSQL Database)]
    E --> K[Historical Risk Estimation]
    E --> L[Duration Estimation]

    K --> G
    L --> G
    F --> G

    G --> M[Greedy Test Selection]
    M --> N[Optimization Results]
    N --> B

    O[Offline Research Pipeline] --> P[Machine Learning]
    O --> Q[Classical Optimization]
    O --> R[Quantum Optimization]

    P --> S[Evaluation Artifacts]
    Q --> S
    R --> S
```

## 7. Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.14 |
| Frontend | React, Vite, JavaScript |
| Backend | FastAPI, Uvicorn |
| Database | PostgreSQL, SQLite |
| ORM | SQLAlchemy |
| Database Migration | Alembic |
| Machine Learning | scikit-learn |
| Data Processing | NumPy, Pandas |
| Classical Optimization | OR-Tools, Greedy Algorithms |
| Quantum Computing | Qiskit, Qiskit Aer |
| Visualization | Matplotlib, Plotly |
| Backend Testing | pytest |
| Frontend Testing | Vitest |
| Browser Testing | Playwright |
| Accessibility Testing | axe-core |
| Python Code Quality | Ruff |
| Frontend Code Quality | ESLint, Prettier |
| Containerization | Docker |
| Continuous Integration | GitHub Actions |
| Version Control | Git, GitHub |

## 8. Dataset Information

QuantCI uses historical Continuous Integration execution records from real-world Apache software repositories.

| Repository | Execution Records | Dataset Contribution |
|---|---:|---:|
| Apache ActiveMQ | 159,402 | 22.56% |
| Apache HBase | 547,289 | 77.44% |
| Total | 706,691 | 100% |

### Dataset Processing

The research pipeline includes:

1. Historical data extraction
2. Data normalization
3. Duplicate handling
4. Commit grouping
5. Chronological partitioning
6. Feature engineering
7. Historical risk estimation
8. Model training
9. Runtime-budget optimization
10. Held-out evaluation

Chronological and commit-disjoint partitions are used to reduce temporal data leakage.

## 9. Machine Learning Methodology

QuantCI evaluates historical failure prediction and machine learning ranking approaches.

### Historical Baseline

The historical baseline estimates test failure risk using previous execution outcomes.

### Logistic Regression

Logistic regression is evaluated as a supervised machine learning approach for ranking tests according to estimated failure probability.

### Evaluation Metrics

- Accuracy
- Precision
- Recall
- ROC-AUC
- Average Precision
- Recall at K
- Failure Detection Recall
- Estimated Runtime Reduction
- Budget Utilization
- Optimization Execution Time

The logistic regression model improved ranking metrics in reported validation experiments. However, the historical baseline performed better in the evaluated greedy runtime-budget selection experiments.

Automatic ML inference is not currently integrated into the frontend optimization workflow.

## 10. Runtime-Budget Optimization

The optimization problem selects a subset of tests that maximizes estimated failure risk coverage while satisfying a runtime constraint.

### Objective Function

$$
\max \sum_{i=1}^{n} p_i x_i
$$

Subject to:

$$
\sum_{i=1}^{n} t_i x_i \leq B
$$

Where:

| Symbol | Description |
|---|---|
| p_i | Estimated failure risk of test i |
| t_i | Estimated execution duration |
| x_i | Binary test selection variable |
| B | Available runtime budget |
| n | Number of candidate tests |

The deployed greedy selection approach prioritizes tests using estimated risk per unit of execution time.

$$
Score_i = \frac{p_i}{t_i}
$$

## 11. Held-Out Evaluation Results

The held-out evaluation contains 73 observed failures.

| Repository | Observed Failures |
|---|---:|
| ActiveMQ | 48 |
| HBase | 25 |
| Total | 73 |

### Failure Detection Recall

| Estimated Runtime Budget | QuantCI | Shortest-First | Random (Single Seed) |
|---|---:|---:|---:|
| 5% | 47.95% | 28.77% | 5.48% |
| 10% | 63.01% | 30.14% | 8.22% |
| 25% | 79.45% | 57.53% | 26.03% |
| 50% | 91.78% | 75.34% | 46.58% |
| 100% | 100.00% | 100.00% | 100.00% |

### Number of Failures Detected

The following counts are derived from the reported recall percentages and the 73 observed failures.

| Runtime Budget | QuantCI | Shortest-First | Random |
|---|---:|---:|---:|
| 5% | 35 / 73 | 21 / 73 | 4 / 73 |
| 10% | 46 / 73 | 22 / 73 | 6 / 73 |
| 25% | 58 / 73 | 42 / 73 | 19 / 73 |
| 50% | 67 / 73 | 55 / 73 | 34 / 73 |
| 100% | 73 / 73 | 73 / 73 | 73 / 73 |

### Recall Improvement

| Runtime Budget | Improvement Over Shortest-First | Improvement Over Random |
|---|---:|---:|
| 5% | +19.18 percentage points | +42.47 percentage points |
| 10% | +32.87 percentage points | +54.79 percentage points |
| 25% | +21.92 percentage points | +53.42 percentage points |
| 50% | +16.44 percentage points | +45.20 percentage points |
| 100% | 0.00 percentage points | 0.00 percentage points |

### Research Findings

- QuantCI detected 46 out of 73 failures using a 10% estimated runtime budget.
- QuantCI detected 58 out of 73 failures using a 25% estimated runtime budget.
- QuantCI detected 67 out of 73 failures using a 50% estimated runtime budget.
- QuantCI outperformed shortest-first and single-seed random selection at every evaluated budget below 100%.
- Random selection was additionally evaluated across 30 seeds per repository and runtime budget.

These results do not establish equivalent reductions in actual CI wall-clock execution time.

## 12. Historical Duration Estimation

QuantCI supports historical test duration estimation using:

- Test-specific historical median duration
- Global historical median for unseen tests
- Explicit cold-start handling
- Timestamp-based historical processing
- Experimental completion-aware estimation

The duration estimator validation processed 20,000 historical records in timestamp batches.

The completion-aware adapter remains experimental and is not integrated into the production feature-generation pipeline.

## 13. Quantum Optimization Research

QuantCI explores quantum approaches to runtime-constrained test selection.

The experimental workflow includes:

1. Candidate test selection
2. QUBO formulation
3. Ising Hamiltonian conversion
4. QAOA circuit construction
5. Classical parameter optimization
6. Quantum simulation
7. Solution decoding
8. Runtime constraint validation
9. Classical benchmark comparison

### Experimental Configurations

| Experiment | Configuration |
|---|---|
| E1 | Candidate pruning |
| E2 | Increased simulation shots |
| E3 | Increased circuit depth |
| E4 | Increased optimization iterations |

Experiments include random seeds 42, 123, and 2026.

The quantum component is intended for comparative research rather than production test selection.

No quantum speedup or quantum advantage is claimed.

## 14. Project Structure

```text
Quant-CI/
├── .github/
│   └── workflows/
│       └── ci.yml
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── history/
│   │   ├── schemas/
│   │   ├── uploads/
│   │   ├── database.py
│   │   └── main.py
│   └── tests/
├── frontend/
│   ├── e2e/
│   ├── src/
│   │   ├── components/
│   │   ├── data/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── pages/
│   │   └── App.jsx
│   ├── package.json
│   └── vite.config.js
├── data/
├── docs/
├── models/
├── results/
│   ├── benchmark/
│   ├── evaluation/
│   ├── history/
│   ├── optimization/
│   ├── quantum/
│   └── quantum_experiments/
├── scripts/
├── src/
├── tests/
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── requirements.txt
├── verify_env.py
└── README.md
```

## 15. Installation

### Prerequisites

- Python 3.14
- Node.js 22
- npm
- Git
- Docker Desktop
- PostgreSQL

### Clone Repository

```bash
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
cd Quant-CI
```

### Create Python Virtual Environment

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install Python Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
python verify_env.py
```

### Configure PostgreSQL

```powershell
.\scripts\setup_postgres.ps1
docker compose up -d --wait postgres
python -m alembic upgrade head
```

Skip the setup script if an existing `.env` already contains your database configuration.

### Migrate Historical Data

If the original SQLite history database is available and the destination tables are empty:

```powershell
python -m backend.app.history.migrate_sqlite --expected-rows 706691
```

### Verify Historical Migration

```powershell
python -m backend.app.history.migrate_sqlite --expected-rows 706691 --verify-only
```

Expected dataset counts:

```json
{
  "ci_executions": 706691,
  "import_sources": 2,
  "projects": {
    "activemq": 159402,
    "hbase": 547289
  }
}
```

See [PostgreSQL documentation](docs/POSTGRESQL.md) for detailed configuration.

## 16. Running the Application

### Backend

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Frontend Development

Open a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

### Application URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend | http://127.0.0.1:8000 |
| API Documentation | http://127.0.0.1:8000/docs |
| Health Check | http://127.0.0.1:8000/api/v1/health |
| Readiness | http://127.0.0.1:8000/api/v1/readiness |

## 17. Production Build

QuantCI supports serving the React production frontend directly through FastAPI.

```powershell
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

### Latest Local Frontend Build

| Metric | Result |
|---|---:|
| Vite Version | 6.4.6 |
| Modules Transformed | 1,618 |
| Build Duration | 2.56 seconds |
| Main JavaScript Bundle | 293.40 KB |
| Main Bundle Gzip Size | 92.05 KB |
| Workspace JavaScript Bundle | 39.68 KB |
| Workspace Bundle Gzip Size | 11.99 KB |
| Build Status | Successful |

## 18. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/health | Service health |
| GET | /api/v1/readiness | Application readiness |
| POST | /api/optimization/select | Runtime-budget test selection |
| GET | /api/optimization/historical-tests | Historical test candidates |
| POST | /api/optimization/select-from-history | Historical risk-based selection |

The health and readiness endpoints do not independently establish database availability.

## 19. Testing and Validation

QuantCI includes backend regression testing, frontend unit testing, browser testing, accessibility testing, and automated code-quality checks.

### Recorded Testing Results

| Test Category | Passed Tests |
|---|---:|
| Python Tests Including PostgreSQL | 701 |
| Frontend Unit Tests | 20 |
| Browser Tests | 11 |
| Total Across Recorded Test Suites | 732 |

The Python and browser counts are from previously documented local validation. The latest local frontend run independently confirmed all 20 frontend tests passing.

### Backend Tests

```powershell
python -m pytest backend/tests tests -q
```

### PostgreSQL Integration Tests

```powershell
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "2"
python -m pytest backend/tests tests -q --postgres
```

### Python Code Quality

```powershell
python -m ruff check backend src tests scripts/validation
python -m ruff format --check backend src tests scripts/validation
```

### Frontend Validation

```powershell
cd frontend
npm run format
npm run format:check
npm run lint
npm test
npm run build
```

### Browser Testing

With the application and required database configured:

```powershell
cd frontend
npx playwright install chromium
npm run test:e2e
```

## 20. Continuous Integration

GitHub Actions automatically validates the project on pushes and pull requests.

### Backend Pipeline

```mermaid
flowchart LR
    A[Checkout] --> B[Python Setup]
    B --> C[Install Dependencies]
    C --> D[Dependency Validation]
    D --> E[Syntax Validation]
    E --> F[Ruff Lint]
    F --> G[Formatting Check]
    G --> H[Regression Tests]
    H --> I[Test Report]
```

### Frontend Pipeline

```mermaid
flowchart LR
    A[Checkout] --> B[Node Setup]
    B --> C[npm ci]
    C --> D[ESLint]
    D --> E[Vitest]
    E --> F[Prettier]
    F --> G[Production Build]
```

Current workflow status is available at:

[GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

## 21. Deployment Architecture

The proposed cloud deployment uses a single application service for both the frontend and backend.

```mermaid
flowchart TD
    A[User Browser] --> B[Render Web Service]
    B --> C[React Production Frontend]
    C --> D[FastAPI Backend]
    D --> E[(Neon PostgreSQL)]
    F[GitHub Repository] --> G[GitHub Actions]
    G --> H[Validated Deployment Build]
    H --> B
```

### Proposed Hosting Stack

| Component | Platform |
|---|---|
| Source Repository | GitHub |
| Frontend Hosting | Render |
| Backend Hosting | Render |
| Cloud Database | Neon PostgreSQL |
| Container Runtime | Docker |
| CI/CD | GitHub Actions |

Cloud deployment is planned and has not yet been verified.

## 22. Production Environment Variables

```dotenv
QUANTCI_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE?sslmode=require
QUANTCI_MAX_UPLOAD_BYTES=20000000
QUANTCI_MAX_CONCURRENT_JOBS=1
OMP_NUM_THREADS=1
MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1
```

Never commit actual database credentials or production secrets.

### Proposed Production Start Command

```bash
python -m alembic upgrade head && python -m uvicorn backend.app.main:app --host 0.0.0.0 --port "$PORT" --workers 1
```

Linux dependency compatibility and cloud resource requirements must be validated before deployment.

## 23. Security Considerations

- Environment-based credential management
- Configurable upload limits
- Restricted concurrent processing
- Request identification
- Sanitized error responses
- Configurable CORS origins
- Parameterized database queries
- Database connection timeouts
- Temporary upload cleanup
- Production API documentation restrictions

Uploaded source inspection does not execute submitted models or establish their accuracy or safety.

Public deployment requires additional abuse protection, authentication review, resource monitoring, and security validation.

## 24. Evaluation Artifacts

Research results and reproducibility artifacts are available in the `results/` directory.

Important evaluation files include:

```text
results/evaluation/heldout_comparison_v1.csv
results/evaluation/heldout_comparison_v2.csv
results/evaluation/random_multiseed_v1.csv
results/evaluation/random_multiseed_v2.csv
results/evaluation/method_comparison_v2.json
results/evaluation/duration_estimator_validation_v1.json
```

## 25. Limitations

- Estimated runtime savings are not measured CI wall-clock savings.
- ActiveMQ validation contains only six failed executions.
- Automatic ML inference is not integrated into the frontend optimization workflow.
- Quantum optimization remains experimental.
- Quantum advantage has not been established.
- CSV history previews are session-scoped.
- Persistent project registration and project-linked imports remain unfinished.
- Completion-aware duration estimation is experimental.
- Cloud deployment has not yet been verified.

## 26. Future Enhancements

- Live machine learning inference
- Automated GitHub pull request analysis
- GitHub Actions integration for live test selection
- Persistent project management
- Multi-repository learning
- Real-time CI execution monitoring
- Distributed optimization
- Advanced duration prediction
- Model explainability
- Production authentication and authorization
- Cloud resource monitoring
- Expanded quantum benchmarking

## 27. Documentation

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System architecture |
| [Dataset](docs/DATASET.md) | Dataset information |
| [Methodology](docs/METHODOLOGY.md) | Research methodology |
| [Experiments](docs/EXPERIMENTS.md) | Experimental evaluation |
| [PostgreSQL](docs/POSTGRESQL.md) | Database setup |
| [ML Project Review](docs/ML_PROJECT_REVIEW.md) | Project analysis features |
| [Application Validation](docs/APP_VALIDATION.md) | Application testing |
| [Quality Review](docs/QUALITY_REVIEW.md) | Quality and result verification |
| [Security](docs/SECURITY.md) | Security considerations |
| [Reproducibility](docs/REPRODUCIBILITY.md) | Experiment reproduction |
| [Limitations](docs/LIMITATIONS.md) | Research limitations |
| [User Guide](docs/USER_GUIDE.md) | Application usage |

## 28. Project Status

| Component | Status |
|---|---|
| Historical Data Processing | Implemented |
| Repository Intelligence | Implemented |
| Static Analysis | Implemented |
| Test Discovery | Implemented |
| Historical Risk Estimation | Implemented |
| Greedy Optimization | Implemented |
| Machine Learning Research | Evaluated |
| Classical Optimization Research | Evaluated |
| Quantum Optimization Research | Experimental |
| FastAPI Backend | Implemented |
| React Frontend | Implemented |
| PostgreSQL Integration | Implemented |
| Automated Testing | Implemented |
| GitHub Actions | Configured |
| Cloud Deployment | Planned |

## 29. Author

**Karthik K B**

B.Tech - Artificial Intelligence and Machine Learning

Interests:

- Artificial Intelligence
- Machine Learning
- Software Engineering
- Quantum Computing
- Optimization Algorithms
- MLOps
- Developer Intelligence Systems

GitHub: [karthikkb0580-cmd](https://github.com/karthikkb0580-cmd)

## 30. License

No license has been specified.

---

**QuantCI — Intelligent Test Selection for Efficient Continuous Integration.**
