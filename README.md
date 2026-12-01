# QuantCI

### Intelligent CI/CD Test Selection and Quantum Optimization Research

[![Live Demo](https://img.shields.io/badge/Live_Demo-QuantCI-00C853?style=for-the-badge&logo=vercel)](https://quant-ci-tawny.vercel.app)
[![Backend](https://img.shields.io/badge/Backend-Render-46E3B7?style=for-the-badge&logo=render)](https://quantci-api.onrender.com)
[![Python](https://img.shields.io/badge/Python-3.14.10-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge&logo=react)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Qiskit](https://img.shields.io/badge/Qiskit-Quantum_Computing-6929C4?style=for-the-badge&logo=qiskit)](https://www.ibm.com/quantum/qiskit)
[![CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

---

## 1. Live Deployment

QuantCI is deployed using a distributed cloud architecture with independently hosted frontend, backend and database services.

| Component | Platform | URL |
|---|---|---|
| Live Application | Vercel | [Launch QuantCI](https://quant-ci-tawny.vercel.app) |
| Backend API | Render | [QuantCI API](https://quantci-api.onrender.com) |
| Health Check | FastAPI | [API Health](https://quant-ci-tawny.vercel.app/api/v1/health) |
| Readiness Check | FastAPI | [API Readiness](https://quant-ci-tawny.vercel.app/api/v1/readiness) |
| Database | Neon PostgreSQL | Managed Cloud Database |
| Source Code | GitHub | [Quant-CI Repository](https://github.com/karthikkb0580-cmd/Quant-CI) |
| CI/CD | GitHub Actions | [Workflow Runs](https://github.com/karthikkb0580-cmd/Quant-CI/actions) |

### Deployment Status

| Service | Status |
|---|---|
| Vercel Frontend | Deployed |
| Render Backend | Deployed |
| Neon PostgreSQL | Provisioned |
| Database Schema Migration | Completed |
| Frontend-Backend Connectivity | Verified |
| Public API Health Check | Passed |
| Public API Readiness Check | Passed |
| Historical Dataset Cloud Migration | Pending |
| Complete Production Functional Testing | Pending |

The public API reports version `2.0.0`.

The production deployment operates independently of the developer's local machine.

---

## 2. Project Overview

QuantCI is an intelligent continuous integration test selection and optimization platform designed to improve software testing efficiency under limited execution budgets.

Traditional CI/CD pipelines frequently execute large regression test suites for every code change, resulting in:

- Increased testing time
- Higher computational costs
- Delayed developer feedback
- Repeated execution of low-risk tests
- Inefficient utilization of CI resources

QuantCI addresses these challenges by combining:

- Repository intelligence
- Static code analysis
- Test discovery
- Dependency analysis
- Historical failure probability estimation
- Machine learning experimentation
- Budget-constrained test selection
- Classical optimization
- Quantum optimization research

Instead of executing every available test, QuantCI prioritizes tests according to their estimated failure risk and execution duration.

The system selects a subset of tests that maximizes estimated failure detection potential while respecting a user-defined execution budget.

---

## 3. Project Objectives

The primary objectives of QuantCI are:

1. Analyze software repositories and identify relevant tests.
2. Estimate test failure risk using historical CI execution information.
3. Select high-value tests under constrained execution budgets.
4. Reduce unnecessary regression test execution.
5. Compare risk-aware selection against conventional baselines.
6. Investigate machine learning for test failure prediction.
7. Explore quantum optimization for combinatorial test selection.
8. Evaluate classical and quantum approaches using reproducible experiments.
9. Provide an interactive interface for repository analysis and optimization.
10. Deploy a functional cloud-based software engineering research platform.

---

## 4. Key Research Results

| Metric | Result |
|---|---:|
| Total Historical CI Execution Records | 706,691 |
| Apache ActiveMQ Records | 159,402 |
| Apache HBase Records | 547,289 |
| Held-Out Evaluation Groups | 141 |
| Held-Out Test Candidates | 138,322 |
| Held-Out Test Failures | 73 |
| Failure Recall at 5% Budget | 47.95% |
| Failure Recall at 10% Budget | 63.01% |
| Failure Recall at 25% Budget | 79.45% |
| Failure Recall at 50% Budget | 91.78% |
| Failure Recall at 100% Budget | 100.00% |
| Frontend Unit Tests Passed | 20/20 |
| Random Baseline Evaluation Seeds | 30 |
| Production API Version | 2.0.0 |
| Production Upload Limit | 20 MB |
| Maximum Concurrent Analysis Jobs | 1 |

These research results were obtained from offline historical evaluation.

They do not represent guaranteed performance on arbitrary repositories or measured production CI/CD time savings.

---

## 5. System Architecture

QuantCI follows a modular architecture that separates the production application, historical data infrastructure, offline machine learning experiments and quantum optimization research.

```mermaid
flowchart TB

    USER["Developer / Researcher"]

    subgraph CLOUD["Cloud Deployment and CI/CD"]
        GH["GitHub Repository"]
        CI["GitHub Actions"]
        VERCEL["Vercel Frontend Hosting"]
        RENDER["Render Backend Hosting"]
        NEON[("Neon PostgreSQL")]
        GH --> CI
        GH --> VERCEL
        GH --> RENDER
        CI -.-> VERCEL
        CI -.-> RENDER
    end

    subgraph FRONTEND["Presentation Layer - React and Vite"]
        HOME["Landing Page"]
        DASH["Interactive Workspace"]
        REVIEW["Repository Review"]
        OPTUI["Test Optimization Interface"]
        RESEARCH["Research Results Dashboard"]

        HOME --> DASH
        DASH --> REVIEW
        DASH --> OPTUI
        DASH --> RESEARCH
    end

    subgraph BACKEND["Application Layer - FastAPI"]
        API["REST API"]
        VALID["Request Validation"]
        UPLOAD["Upload Session Management"]
        HEALTH["Health and Readiness Endpoints"]

        API --> VALID
        API --> HEALTH
        VALID --> UPLOAD

        subgraph ANALYSIS["Repository Intelligence Engine"]
            INPUT["GitHub Repository / ZIP / Python / Notebook"]
            PARSER["Static Code Analysis"]
            DISCOVERY["Test Discovery"]
            DEPENDENCY["Dependency Analysis"]
            IMPACT["Change Impact Analysis"]
            REPORT["Repository Analysis Report"]

            INPUT --> PARSER
            PARSER --> DISCOVERY
            PARSER --> DEPENDENCY
            DISCOVERY --> IMPACT
            DEPENDENCY --> IMPACT
            IMPACT --> REPORT
        end

        subgraph OPTIMIZATION["Live Test Selection Engine"]
            CANDIDATES["Candidate Tests"]
            MANUAL["User Supplied Risk Scores"]
            HISTORICAL["Historical Failure Probability"]
            DURATION["Estimated Test Duration"]
            BUDGET["Execution Budget"]
            GREEDY["Greedy Budget-Constrained Selection"]
            SELECTED["Selected Test Subset"]
            METRICS["Risk and Budget Metrics"]

            CANDIDATES --> MANUAL
            CANDIDATES --> HISTORICAL
            CANDIDATES --> DURATION
            MANUAL --> GREEDY
            HISTORICAL --> GREEDY
            DURATION --> GREEDY
            BUDGET --> GREEDY
            GREEDY --> SELECTED
            SELECTED --> METRICS
        end

        VALID --> INPUT
        UPLOAD --> INPUT
        VALID --> CANDIDATES
        VALID --> BUDGET
    end

    subgraph DATA["Historical Data Layer"]
        HISTORY[("CI Execution History")]
        SOURCES[("Import Sources")]
        SCHEMA["SQLAlchemy and Alembic"]
        MANIFEST["Chronological Training Manifest"]

        SCHEMA --> HISTORY
        SCHEMA --> SOURCES
        HISTORY --> HISTORICAL
        MANIFEST --> HISTORICAL
    end

    subgraph OFFLINE["Offline Research and Experimentation"]
        AMQ["Apache ActiveMQ - 159402 Records"]
        HBASE["Apache HBase - 547289 Records"]
        PREPROCESS["Data Cleaning and Normalization"]
        SPLIT["Chronological Build-Grouped Split"]
        FEATURES["Feature Engineering"]

        subgraph ML["Machine Learning Research"]
            BASELINE["Historical Probability Baselines"]
            LR["Logistic Regression"]
            PREDICT["Failure Risk Evaluation"]

            BASELINE --> PREDICT
            LR --> PREDICT
        end

        subgraph CLASSICAL["Classical Optimization Research"]
            RANDOM["Random Selection"]
            SHORTEST["Shortest-Test-First"]
            RISK["Risk-Aware Greedy"]
            ORTOOLS["OR-Tools Optimization"]
        end

        subgraph QUANTUM["Quantum Optimization Research"]
            QUBO["QUBO Formulation"]
            ISING["Ising Hamiltonian"]
            QAOA["QAOA"]
            AER["Qiskit Aer Simulator"]
            QRESULT["Experimental Quantum Results"]

            QUBO --> ISING
            ISING --> QAOA
            QAOA --> AER
            AER --> QRESULT
        end

        EVAL["Held-Out Evaluation"]
        ARTIFACTS["Research Artifacts and Metrics"]

        AMQ --> PREPROCESS
        HBASE --> PREPROCESS
        PREPROCESS --> SPLIT
        SPLIT --> FEATURES
        SPLIT --> MANIFEST
        FEATURES --> BASELINE
        FEATURES --> LR
        PREDICT --> RISK
        PREDICT --> ORTOOLS
        PREDICT --> QUBO

        RANDOM --> EVAL
        SHORTEST --> EVAL
        RISK --> EVAL
        ORTOOLS --> EVAL
        QRESULT --> EVAL
        EVAL --> ARTIFACTS
    end

    USER --> VERCEL
    VERCEL --> HOME
    REVIEW --> API
    OPTUI --> API
    API --> REPORT
    REPORT --> REVIEW
    METRICS --> OPTUI
    VERCEL -->|"API Proxy"| RENDER
    RENDER --> API
    RENDER --> NEON
    NEON --> SCHEMA
    ARTIFACTS -.-> RESEARCH
    PREPROCESS -.->|"Historical Import"| HISTORY

    classDef frontend fill:#0f766e,color:#ffffff,stroke:#14b8a6
    classDef backend fill:#1d4ed8,color:#ffffff,stroke:#60a5fa
    classDef database fill:#166534,color:#ffffff,stroke:#4ade80
    classDef quantum fill:#6d28d9,color:#ffffff,stroke:#a78bfa
    classDef research fill:#92400e,color:#ffffff,stroke:#f59e0b
    classDef cloud fill:#334155,color:#ffffff,stroke:#94a3b8

    class HOME,DASH,REVIEW,OPTUI,RESEARCH frontend
    class API,VALID,UPLOAD,HEALTH,PARSER,DISCOVERY,DEPENDENCY,IMPACT,GREEDY,SELECTED,METRICS backend
    class HISTORY,SOURCES,NEON,SCHEMA database
    class QUBO,ISING,QAOA,AER,QRESULT quantum
    class AMQ,HBASE,PREPROCESS,SPLIT,FEATURES,BASELINE,LR,EVAL,ARTIFACTS research
    class GH,CI,VERCEL,RENDER cloud
```

### Architecture Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation Layer | User interface, visualization and interaction |
| API Layer | Request handling, validation and response generation |
| Repository Intelligence | Static analysis, test discovery and dependency analysis |
| Optimization Engine | Budget-constrained test selection |
| Historical Data Layer | Historical execution records and failure information |
| Machine Learning Research | Failure prediction and model evaluation |
| Classical Optimization | Greedy and mathematical optimization experiments |
| Quantum Research | QUBO, Ising and QAOA experimentation |
| Cloud Infrastructure | Hosting, database management and deployment |
| CI/CD | Automated code validation and build verification |

### Architectural Separation

The production application and offline research experiments are intentionally separated.

The live application supports repository analysis, manual risk-based optimization and historical probability-based optimization when historical data is available.

Machine learning model comparison and quantum optimization experiments are primarily offline research components.

The deployed application does not require access to quantum hardware.

---

## 6. Application Workflow

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant API as FastAPI Backend
    participant DB as PostgreSQL
    participant OPT as Optimization Engine

    User->>UI: Open QuantCI
    User->>UI: Provide repository or candidate tests
    UI->>API: Submit analysis request
    API->>API: Validate input
    API->>API: Analyze repository or test candidates
    API-->>UI: Return analysis results
    User->>UI: Configure execution budget
    UI->>API: Request test selection

    opt Historical selection
        API->>DB: Retrieve training-period failure history
        DB-->>API: Return historical execution information
    end

    API->>OPT: Pass risks, durations and budget
    OPT->>OPT: Select tests within budget
    OPT-->>API: Return selected tests and metrics
    API-->>UI: Return optimization results
    UI-->>User: Display prioritized test subset
```

---

## 7. Features

### Repository Intelligence

- GitHub repository analysis
- ZIP archive analysis
- Python source file analysis
- Notebook analysis
- Static source code inspection
- Test discovery
- Dependency identification
- Change impact analysis
- Structured analysis reports

### Intelligent Test Selection

- Manual failure risk configuration
- Historical failure probability estimation
- User-defined execution budgets
- Estimated test duration configuration
- Risk-aware greedy optimization
- Prioritized test selection
- Budget utilization reporting
- Estimated failure detection objective

### Research and Analytics

- Historical CI execution analysis
- Chronological data splitting
- Machine learning experiments
- Failure recall evaluation
- Classical baseline comparison
- Budget sensitivity analysis
- Quantum optimization experiments
- Research result visualization

### Engineering Features

- REST API architecture
- Modular backend
- React-based frontend
- PostgreSQL integration
- Database schema migrations
- Docker containerization
- Automated testing
- GitHub Actions integration
- Cloud deployment
- Environment-based configuration

---

## 8. Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | Component-based user interface |
| Vite | Frontend development and production build |
| JavaScript | Application logic |
| CSS | Interface styling |
| GSAP | Interface animations |
| Vitest | Frontend unit testing |
| Playwright | Browser testing |
| ESLint | Static JavaScript analysis |
| Prettier | Code formatting |

### Backend

| Technology | Purpose |
|---|---|
| Python 3.14.10 | Backend and research programming |
| FastAPI | REST API framework |
| Uvicorn | ASGI application server |
| Pydantic | Request and response validation |
| SQLAlchemy | Database access |
| Alembic | Database migrations |
| Psycopg | PostgreSQL connectivity |
| Pytest | Backend testing |
| Ruff | Python code validation |

### Machine Learning and Optimization

| Technology | Purpose |
|---|---|
| NumPy | Numerical computation |
| Pandas | Data preprocessing |
| Scikit-learn | Machine learning |
| SciPy | Scientific computation |
| OR-Tools | Classical optimization |
| Qiskit | Quantum computing research |
| Qiskit Aer | Quantum circuit simulation |
| Matplotlib | Research visualization |
| Plotly | Interactive visualization |

### Infrastructure

| Technology | Purpose |
|---|---|
| PostgreSQL | Historical execution storage |
| SQLite | Local historical data source |
| Docker | Application containerization |
| Docker Compose | Local infrastructure |
| GitHub | Version control |
| GitHub Actions | Continuous integration |
| Vercel | Frontend hosting |
| Render | Backend hosting |
| Neon | Managed PostgreSQL |

---

## 9. Dataset

QuantCI uses historical continuous integration execution records from two Apache software projects.

### Dataset Distribution

| Project | Historical Records | Percentage |
|---|---:|---:|
| Apache ActiveMQ | 159,402 | 22.56% |
| Apache HBase | 547,289 | 77.44% |
| Total | 706,691 | 100.00% |

### Dataset Sources

- [Apache ActiveMQ](https://github.com/apache/activemq)
- [Apache HBase](https://github.com/apache/hbase)

The links above identify the software projects represented in the dataset.

The historical execution records are maintained separately from the source repositories.

### Dataset Characteristics

Historical records contain information used to associate tests with CI executions, repositories, commits, execution outcomes and observation times.

### Data Processing

```mermaid
flowchart LR
    A["Raw CI Records"] --> B["Data Extraction"]
    B --> C["Data Cleaning"]
    C --> D["Normalization"]
    D --> E["Build Grouping"]
    E --> F["Chronological Split"]
    F --> G["Training Data"]
    F --> H["Validation Data"]
    F --> I["Held-Out Test Data"]
    G --> J["Historical Risk Estimation"]
    G --> K["Machine Learning"]
    H --> L["Model Validation"]
    I --> M["Final Evaluation"]
```

### Data Splitting

QuantCI uses chronological build-grouped splitting to reduce temporal leakage between training and evaluation data.

The initial splitting configuration uses:

| Split | Ratio |
|---|---:|
| Training | 70% |
| Validation | 15% |
| Testing | 15% |

Historical failure estimates used during held-out evaluation must be derived from permitted training-period records.

Raw datasets and large database files are excluded from version control.

---

## 10. Machine Learning Methodology

QuantCI investigates failure risk prediction using historical test execution information.

### Problem Formulation

Test failure prediction is treated as a binary classification problem.

- Class 0: Test passed
- Class 1: Test failed

The objective is to estimate the probability that a candidate test will fail.

### Historical Failure Rate

The simplest historical baseline estimates failure probability using the number of historical failures divided by the number of historical executions.

$$
P_i = \frac{F_i}{N_i}
$$

Where:

- $P_i$ is the estimated failure probability.
- $F_i$ is the number of historical failures.
- $N_i$ is the number of historical executions.

### Smoothed Historical Probability

A smoothed estimator can reduce instability for tests with limited execution history.

$$
P_i = \frac{F_i + \alpha}{N_i + \alpha + \beta}
$$

Where:

- $\alpha$ and $\beta$ represent smoothing parameters.

### Logistic Regression

Logistic regression is investigated as a machine learning approach for estimating test failure probability.

$$
P(y=1|x) = \frac{1}{1+e^{-(w^Tx+b)}}
$$

### Evaluation Metrics

- Accuracy
- Precision
- Recall
- ROC-AUC
- Average Precision
- Recall at selection thresholds
- Failure detection under execution budgets

Because test failures are rare relative to successful executions, accuracy alone is insufficient for evaluating the usefulness of a test selection model.

Failure recall and average precision are particularly important.

---

## 11. Classical Test Optimization

QuantCI formulates test selection as a budget-constrained combinatorial optimization problem.

For each candidate test:

- $p_i$ represents estimated failure risk.
- $t_i$ represents estimated execution duration.
- $x_i$ indicates whether the test is selected.
- $B$ represents the execution budget.

### Objective Function

$$
\max \sum_{i=1}^{n} p_i x_i
$$

### Budget Constraint

$$
\sum_{i=1}^{n} t_i x_i \leq B
$$

### Binary Selection Constraint

$$
x_i \in \{0,1\}
$$

The optimization objective maximizes aggregate estimated failure risk within the execution budget.

It is not a guarantee of the number of actual failures detected.

### Greedy Optimization

The live optimization engine uses risk-aware greedy selection.

A representative priority score is:

$$
S_i = \frac{p_i}{t_i}
$$

Tests with higher estimated risk relative to execution duration receive higher priority.

### Compared Approaches

| Method | Description |
|---|---|
| Random Selection | Selects tests without risk-based prioritization |
| Shortest-Test-First | Prioritizes tests with shorter estimated durations |
| Risk-Aware Greedy | Prioritizes tests using risk and duration |
| OR-Tools | Classical mathematical optimization research |
| QAOA | Experimental quantum optimization |

---

## 12. Quantum Optimization Research

QuantCI investigates whether quantum optimization techniques can be applied to budget-constrained CI test selection.

### Quantum Research Pipeline

```mermaid
flowchart TD
    A["Candidate Test Subset"] --> B["Binary Decision Variables"]
    B --> C["Optimization Objective"]
    C --> D["Budget Constraint Encoding"]
    D --> E["QUBO Formulation"]
    E --> F["Ising Hamiltonian"]
    F --> G["QAOA Circuit"]
    G --> H["Qiskit Aer Simulator"]
    H --> I["Measured Candidate Solutions"]
    I --> J["Feasibility Evaluation"]
    J --> K["Classical Comparison"]
```

### QUBO

Quadratic Unconstrained Binary Optimization represents optimization problems using binary variables and quadratic objective terms.

A general QUBO formulation is:

$$
\min_{x \in \{0,1\}^{n}} x^TQx
$$

Budget constraints can be represented using penalty terms and appropriate auxiliary variables.

### Ising Model

QUBO variables can be transformed into spin variables for quantum optimization.

$$
x_i = \frac{1-z_i}{2}
$$

Where:

$$
z_i \in \{-1,+1\}
$$

### QAOA

The Quantum Approximate Optimization Algorithm combines parameterized quantum circuits with classical parameter optimization.

QuantCI investigates QAOA using:

- Qiskit
- Qiskit Algorithms
- Qiskit Aer
- Small candidate test subsets
- Classical feasibility checks
- Objective value comparison

### Research Limitations

Quantum optimization is an experimental component.

QuantCI does not claim:

- Quantum supremacy
- Quantum advantage
- Guaranteed improvement over classical optimization
- Production-scale quantum test selection
- Execution on physical quantum hardware

The deployed application uses classical optimization for practical test selection.

---

## 13. Experimental Results

### Held-Out Evaluation Dataset

| Project | Evaluation Groups | Test Candidates | Actual Failures |
|---|---:|---:|---:|
| Apache ActiveMQ | 59 | 49,557 | 48 |
| Apache HBase | 82 | 88,765 | 25 |
| Combined | 141 | 138,322 | 73 |

### Failure Recall Comparison

| Execution Budget | Random Mean | Shortest-Test-First | QuantCI Risk-Aware |
|---:|---:|---:|---:|
| 5% | 7.81% | 28.77% | **47.95%** |
| 10% | 13.56% | 30.14% | **63.01%** |
| 25% | 28.77% | 57.53% | **79.45%** |
| 50% | 53.20% | 75.34% | **91.78%** |
| 100% | 100.00% | 100.00% | **100.00%** |

The random baseline represents the mean across 30 evaluation seeds.

### Failure Detection Visualization

```mermaid
xychart-beta
    title "Failure Recall Across Execution Budgets"
    x-axis ["5%", "10%", "25%", "50%", "100%"]
    y-axis "Failure Recall (%)" 0 --> 100
    bar [47.95, 63.01, 79.45, 91.78, 100]
    line [28.77, 30.14, 57.53, 75.34, 100]
    line [7.81, 13.56, 28.77, 53.20, 100]
```

Chart series:

- Bars: QuantCI risk-aware selection
- First line: Shortest-test-first
- Second line: Random selection mean

### Actual Failures Detected

| Budget | ActiveMQ | HBase | Combined | Recall |
|---:|---:|---:|---:|---:|
| 5% | 27/48 | 8/25 | 35/73 | 47.95% |
| 10% | 36/48 | 10/25 | 46/73 | 63.01% |
| 25% | 44/48 | 14/25 | 58/73 | 79.45% |
| 50% | 46/48 | 21/25 | 67/73 | 91.78% |
| 100% | 48/48 | 25/25 | 73/73 | 100.00% |

### Improvement Over Baselines

Improvements are expressed in percentage points.

| Budget | Over Shortest-Test-First | Over Random Mean |
|---:|---:|---:|
| 5% | +19.18 | +40.14 |
| 10% | +32.88 | +49.45 |
| 25% | +21.92 | +50.68 |
| 50% | +16.44 | +38.58 |
| 100% | 0.00 | 0.00 |

### Key Findings

- At a 5% execution budget, QuantCI detected 35 of 73 historical failures.
- At a 10% execution budget, QuantCI detected 46 of 73 historical failures.
- At a 25% execution budget, QuantCI detected 58 of 73 historical failures.
- At a 50% execution budget, QuantCI detected 67 of 73 historical failures.
- At a 100% execution budget, all 73 failures were detected.
- Risk-aware selection outperformed the compared baselines at constrained budgets.

### Interpretation

The results demonstrate the potential usefulness of risk-aware test prioritization under constrained execution budgets.

A 10% execution budget does not necessarily imply a measured 90% reduction in actual CI wall-clock time.

Real CI execution time depends on:

- Parallel execution
- Build preparation
- Test dependencies
- Infrastructure overhead
- Duration estimation accuracy
- Test environment behavior

The reported results should therefore be interpreted as historical budget-based evaluation rather than measured production infrastructure savings.

---

## 14. Repository Structure

The following tree highlights the main application and research components.

```text
QuantCI/
│
├── .github/
│   └── workflows/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── optimization.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── history/
│   │   │   ├── import_csv.py
│   │   │   └── migrate_sqlite.py
│   │   ├── uploads/
│   │   │   └── storage.py
│   │   ├── database.py
│   │   └── main.py
│   └── migrations/
│
├── frontend/
│   ├── src/
│   │   ├── data/
│   │   └── lib/
│   ├── e2e/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── vercel.json
│
├── src/
│   └── data/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── results/
│   ├── evaluation/
│   ├── history/
│   └── optimization/
│
├── tests/
├── scripts/
├── docs/
│
├── alembic.ini
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── render.yaml
├── .gitattributes
├── .gitignore
└── README.md
```

Large local datasets and generated database files are not included in the Git repository.

---

## 15. Local Installation

### Prerequisites

Install the following tools:

- Python 3.14.10
- Node.js 22
- npm
- Git
- Docker Desktop
- PostgreSQL or a compatible PostgreSQL service

### Clone the Repository

```bash
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
cd Quant-CI
```

### Create Python Virtual Environment

For Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

For Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Backend Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### Install Frontend Dependencies

```bash
cd frontend
npm ci
```

### Start the Backend

From the repository root:

```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### Start the Frontend

Open another terminal:

```bash
cd frontend
npm run dev
```

### Local Application URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| Health Check | http://localhost:8000/api/v1/health |
| Readiness Check | http://localhost:8000/api/v1/readiness |

Interactive API documentation is intended for development and may be disabled in production.

---

## 16. Database Configuration

QuantCI supports PostgreSQL for production historical data storage.

### Database Tables

| Table | Purpose |
|---|---|
| ci_executions | Historical CI test execution records |
| import_sources | Historical data import tracking |
| alembic_version | Database migration revision |

### Environment Configuration

Configure the database connection using an environment variable.

```env
DATABASE_URL=postgresql+psycopg://USERNAME:PASSWORD@HOST:5432/quantci
QUANTCI_ENV=development
```

For cloud PostgreSQL, use the connection parameters supplied by the database provider.

### Database Migration

```bash
python -m alembic upgrade head
```

### Verify Migration

```bash
python -m alembic current
```

Expected migration revision:

```text
0001_history (head)
```

### Historical Dataset Migration

After preparing the local historical SQLite database and configuring the target PostgreSQL connection:

```bash
python -m backend.app.history.migrate_sqlite --expected-rows 706691
```

The migration requires the expected local historical data source and an appropriate target database.

Verify database capacity before importing the full dataset.

The cloud database schema has been initialized successfully, but the complete historical dataset has not yet been migrated to Neon.

---

## 17. API Documentation

### Production Base URL

```text
https://quantci-api.onrender.com
```

### Frontend API Proxy

```text
https://quant-ci-tawny.vercel.app/api
```

### Available Core Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/health | Application health |
| GET | /api/v1/readiness | Application readiness |
| POST | /api/optimization/select | Manual risk-based selection |
| POST | /api/optimization/select-from-history | Historical risk-based selection |
| GET | /api/optimization/historical-tests | Historical candidate test discovery |

Historical endpoints require the appropriate historical data and training manifest.

### Health Check

```bash
curl https://quantci-api.onrender.com/api/v1/health
```

Verified response:

```json
{
  "status": "ok",
  "service": "QuantCI Live Analysis API",
  "version": "2.0.0"
}
```

### Readiness Check

```bash
curl https://quantci-api.onrender.com/api/v1/readiness
```

Verified response:

```json
{
  "status": "ready",
  "upload_limit_bytes": 20000000,
  "max_concurrent_jobs": 1
}
```

These endpoints verify application availability and configuration.

They do not independently establish historical database availability or complete functional correctness.

### Manual Test Optimization Request

Endpoint:

```text
POST /api/optimization/select
```

Request body:

```json
{
  "candidates": [
    {
      "test_id": "test_login",
      "risk_score": 0.95,
      "estimated_duration": 10
    },
    {
      "test_id": "test_payment",
      "risk_score": 0.85,
      "estimated_duration": 20
    },
    {
      "test_id": "test_dashboard",
      "risk_score": 0.30,
      "estimated_duration": 15
    }
  ],
  "budget_seconds": 30
}
```

### PowerShell API Example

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
    -Uri "https://quant-ci-tawny.vercel.app/api/optimization/select" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body
```

This example provides three candidate tests with different failure risks and execution durations.

The optimizer attempts to maximize estimated failure risk while respecting the 30-second budget.

---

## 18. Docker Deployment

QuantCI includes a multi-stage Docker build.

The frontend is compiled using Node.js, and the generated production assets are copied into the Python application container.

### Docker Architecture

```mermaid
flowchart LR
    A["React Source"] --> B["Node.js 22 Build Stage"]
    C["Research JSON Artifacts"] --> B
    B --> D["Vite Production Assets"]
    E["Python 3.14.10"] --> F["Backend Runtime Stage"]
    G["Python Dependencies"] --> F
    H["FastAPI Source"] --> F
    D --> F
    F --> I["QuantCI Docker Image"]
    I --> J["Uvicorn Server"]
```

### Build Docker Image

```bash
docker build -t quantci:latest .
```

### Verify Docker Image

```bash
docker images quantci
```

### Verify Backend Import

```bash
docker run --rm quantci:latest python -c "from backend.app.main import app; print(app.title)"
```

Expected output:

```text
QuantCI Live Analysis API
```

### Local Docker Smoke Test

```bash
docker run --rm --name quantci-test -p 8000:10000 quantci:latest python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 10000
```

Open:

```text
http://localhost:8000
```

This command is intended for a local application smoke test.

Production startup additionally requires a valid PostgreSQL connection and database migrations.

### Observed Docker Build Results

| Metric | Result |
|---|---:|
| Local Image Disk Usage | 2.82 GB |
| Reported Image Content Size | 556 MB |
| Python Dependency Check | Passed |
| Backend Application Import | Passed |
| Local Container Startup | Passed |
| Frontend Asset Delivery | HTTP 200 |

The current image includes research dependencies and can be further optimized for production deployment.

---

## 19. Cloud Deployment

QuantCI uses Vercel, Render and Neon PostgreSQL.

### Cloud Infrastructure

```mermaid
flowchart TB
    DEV["Developer"]
    GITHUB["GitHub Repository"]
    ACTIONS["GitHub Actions"]
    USER["Public User"]

    subgraph VERCEL["Vercel"]
        CDN["Frontend CDN"]
        REACT["React Production Build"]
        PROXY["API Rewrite Rules"]
        CDN --> REACT
        REACT --> PROXY
    end

    subgraph RENDER["Render"]
        DOCKER["Docker Container"]
        FASTAPI["FastAPI Application"]
        UVICORN["Uvicorn ASGI Server"]
        OPT["Optimization Engine"]
        DOCKER --> UVICORN
        UVICORN --> FASTAPI
        FASTAPI --> OPT
    end

    subgraph NEON["Neon PostgreSQL"]
        PG[("PostgreSQL Database")]
        HISTORY[("Historical CI Records")]
        MIGRATION["Alembic Schema"]
        MIGRATION --> PG
        PG --> HISTORY
    end

    DEV --> GITHUB
    GITHUB --> ACTIONS
    GITHUB --> VERCEL
    GITHUB --> RENDER
    USER --> CDN
    PROXY -->|"HTTPS API Requests"| FASTAPI
    FASTAPI -->|"TLS Database Connection"| PG
```

### Frontend Deployment - Vercel

Production URL:

https://quant-ci-tawny.vercel.app

| Setting | Value |
|---|---|
| Framework | Vite |
| Root Directory | frontend |
| Install Command | npm ci |
| Build Command | npm run build |
| Output Directory | dist |
| Node.js Version | 22.x |
| Source Files Outside Root Directory | Enabled |

The frontend imports research artifacts from the repository-level results directory.

Access to source files outside the frontend root is therefore required.

### Vercel Configuration

File: `frontend/vercel.json`

```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://quantci-api.onrender.com/api/:path*"
    },
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

The API rewrite forwards frontend requests to the Render backend.

The application rewrite supports client-side navigation.

### Backend Deployment - Render

Production URL:

https://quantci-api.onrender.com

| Setting | Value |
|---|---|
| Runtime | Docker |
| Branch | main |
| Dockerfile | ./Dockerfile |
| Health Check | /api/v1/health |
| Application Port | 10000 |
| Environment | Production |
| Worker Count | 1 |

### Render Environment Variables

```env
QUANTCI_ENV=production
DATABASE_URL=YOUR_NEON_POSTGRESQL_CONNECTION_STRING
QUANTCI_MAX_UPLOAD_BYTES=20000000
QUANTCI_MAX_CONCURRENT_JOBS=1
OMP_NUM_THREADS=1
MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1
PYTHONUNBUFFERED=1
```

The database connection string must use the SQLAlchemy Psycopg driver.

```text
postgresql+psycopg://USERNAME:PASSWORD@HOST/DATABASE?sslmode=require
```

Use the direct Neon connection rather than the pooled endpoint for the current migration configuration.

Never commit the actual connection string or database credentials.

### Database Deployment - Neon

Neon provides managed PostgreSQL infrastructure.

Database name:

```text
quantci
```

The database schema is managed using SQLAlchemy and Alembic.

Current cloud database status:

- Database provisioned
- Connection verified
- Schema migration completed
- Historical data migration pending

### Cloud Availability

The deployed application does not depend on the developer's laptop remaining powered on.

However:

- Render's free service may suspend after inactivity.
- Initial backend requests may experience cold-start delays.
- Neon compute may suspend when inactive.
- Free hosting plans have resource and usage limits.
- Vercel can serve the static frontend independently of backend sleep.
- Continuous backend availability requires suitable non-suspending infrastructure.

---

## 20. Testing

QuantCI uses automated backend, frontend and browser testing.

### Backend Tests

```bash
python -m pytest -q
```

### Python Code Validation

```bash
python -m ruff check .
```

### Frontend Tests

```bash
cd frontend
npm test
```

### Frontend Linting

```bash
npm run lint
```

### Frontend Formatting

```bash
npm run format:check
```

### Frontend Production Build

```bash
npm run build
```

### Browser Tests

```bash
npx playwright test
```

### Verified Test and Build Results

| Validation | Result |
|---|---|
| Backend Regression Tests | Passed in recorded local and CI runs |
| Frontend Unit Tests | 20/20 Passed |
| Frontend ESLint | Passed |
| Frontend Formatting | Passed locally after correction |
| Vite Production Build | Passed |
| Docker Build | Passed |
| Python Dependency Validation | Passed |
| PostgreSQL Connection | Passed |
| Alembic Migration | Passed |
| Public Health Endpoint | Passed |
| Public Readiness Endpoint | Passed |
| Full Production Functional Tests | Pending |

A successful health check is not a substitute for end-to-end application testing.

---

## 21. Continuous Integration and Deployment

QuantCI uses GitHub Actions to automate code validation.

```mermaid
flowchart TD
    A["Developer Commit"] --> B["GitHub Push"]
    B --> C["GitHub Actions"]
    C --> D["Backend Validation"]
    C --> E["Frontend Validation"]
    D --> F["Python Dependency Installation"]
    F --> G["Ruff and Pytest"]
    E --> H["npm ci"]
    H --> I["Lint and Formatting"]
    I --> J["Frontend Unit Tests"]
    J --> K["Production Build"]
    G --> L{"Validation Results"}
    K --> L
    L -->|Passed| M["Validated Revision"]
    L -->|Failed| N["Developer Fix"]
    N --> A
    M -.-> O["Vercel Deployment"]
    M -.-> P["Render Deployment"]
```

Deployment behavior depends on the configured hosting-provider integration and automatic deployment settings.

Workflow results are available at:

https://github.com/karthikkb0580-cmd/Quant-CI/actions

### Line Ending Consistency

The repository includes `.gitattributes` to reduce formatting differences between Windows and Linux environments.

This helps prevent CI formatting failures caused by inconsistent line endings.

---

## 22. Performance and Resource Management

QuantCI is designed to operate under limited infrastructure resources.

### Production Configuration

| Resource | Configuration |
|---|---|
| Maximum Upload Size | 20,000,000 Bytes |
| Maximum Concurrent Analysis Jobs | 1 |
| Uvicorn Workers | 1 |
| OpenMP Threads | 1 |
| MKL Threads | 1 |
| OpenBLAS Threads | 1 |
| Database | Managed PostgreSQL |

### Frontend Build Results

| Metric | Observed Result |
|---|---:|
| Vite Version | 6.4.6 |
| Transformed Modules | 1,618 |
| Observed Local Build Time | Approximately 2.15-2.66 Seconds |
| Frontend Unit Tests | 20 Passed |

These values represent observed development build results rather than production latency benchmarks.

### Optimization Opportunities

- Separate production and research dependencies.
- Reduce Docker image size.
- Introduce persistent object storage for uploaded files.
- Introduce asynchronous background processing.
- Improve database query efficiency.
- Add application performance monitoring.
- Benchmark production API latency.
- Improve handling of large repository analysis requests.

---

## 23. Security and Configuration

QuantCI includes engineering controls intended to reduce common application risks.

### Implemented Controls

- Environment-based configuration
- Request validation
- Upload size restrictions
- Concurrent job restrictions
- Temporary upload sessions
- Upload session token validation
- Database credentials excluded from version control
- Non-root Docker application user
- TLS-enabled cloud database connections
- Production API documentation restrictions

### Security Considerations

The application should not be considered fully security-audited.

Additional work is recommended before unrestricted production usage:

- Authentication and authorization
- Comprehensive rate limiting
- Abuse prevention
- Dependency vulnerability scanning
- Repository input isolation
- Upload content security validation
- Persistent audit logging
- Resource exhaustion protection
- Security testing of external repository analysis

### Sensitive Information

Never commit:

```text
.env
.env.*
Database passwords
API credentials
Private keys
Access tokens
Local database files
```

Production secrets should be stored using the hosting provider's environment variable management system.

---

## 24. Research Artifacts

QuantCI maintains evaluation results and experiment outputs separately from the application logic.

### Evaluation Artifacts

```text
results/evaluation/heldout_summary_v2.json
results/evaluation/heldout_comparison_v2.csv
results/evaluation/method_comparison_v2.json
```

### Historical Evaluation Manifest

```text
results/history/chronological_split_v2.json
```

### Optimization Artifacts

```text
results/optimization/greedy_summary.csv
results/optimization/greedy_selected_tests.csv
results/optimization/greedy_trace.csv
```

### Research Reproducibility

Research artifacts support:

- Historical dataset analysis
- Chronological split verification
- Baseline comparison
- Budget sensitivity evaluation
- Failure recall analysis
- Experiment result inspection

The raw dataset and large generated database files must be prepared separately.

---

## 25. Limitations

QuantCI is a software engineering research project and working application prototype.

### Dataset Limitations

- Historical evaluation currently focuses on two Apache projects.
- Test failure behavior may differ across other repositories.
- Historical execution patterns may change over time.
- Rare failure events create significant class imbalance.
- The full historical dataset is not yet available in the cloud database.

### Optimization Limitations

- Failure probabilities are estimates.
- Execution durations may differ from estimated durations.
- Greedy optimization does not guarantee a globally optimal solution.
- Test dependencies and parallel execution can affect real CI performance.
- Historical failure recall does not guarantee future failure detection.

### Quantum Research Limitations

- QAOA experiments use restricted candidate problem sizes.
- Quantum simulation becomes computationally expensive as problem size increases.
- No verified quantum advantage is claimed.
- Quantum optimization is not required by the live production application.

### Deployment Limitations

- Free backend hosting may experience cold starts.
- Production concurrency is restricted to one analysis job.
- Temporary upload sessions depend on local runtime storage.
- Cloud database storage limits must be considered before importing historical data.
- Complete production functional and security testing remains pending.

---

## 26. Future Roadmap

### Machine Learning

- Advanced failure prediction models
- Gradient boosting models
- Repository-specific feature engineering
- Model calibration
- Cross-project generalization
- Concept drift detection
- Automated model retraining

### Optimization

- Dependency-aware test selection
- Multi-objective optimization
- Parallel execution scheduling
- Adaptive execution budgets
- Improved duration estimation
- Larger classical optimization experiments

### Quantum Computing

- Improved QUBO constraint encoding
- Alternative quantum optimization approaches
- Circuit depth analysis
- Noise-aware simulation
- Classical and quantum scalability comparison
- Optional physical quantum hardware experiments

### Platform Engineering

- GitHub App integration
- Automated pull request analysis
- CI/CD pipeline integration
- Persistent analysis history
- User authentication
- Multi-user workspaces
- Background task queues
- Production observability
- Improved cloud scalability

---

## 27. Project Status

| Component | Status |
|---|---|
| Historical Data Processing | Implemented |
| Historical Evaluation | Completed |
| Classical Baseline Comparison | Completed |
| Machine Learning Research | Implemented |
| Quantum Optimization Research | Experimental |
| Repository Analysis | Implemented |
| Live Greedy Optimization | Implemented |
| React Frontend | Implemented |
| FastAPI Backend | Implemented |
| PostgreSQL Integration | Implemented |
| Docker Containerization | Verified |
| GitHub Actions | Configured |
| Vercel Deployment | Live |
| Render Deployment | Live |
| Neon Database Schema | Initialized |
| Public API Connectivity | Verified |
| Historical Cloud Data Import | Pending |
| Full Production Validation | Pending |

---

## 28. Contributing

Contributions and technical feedback are welcome.

### Contribution Workflow

```bash
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
cd Quant-CI
git checkout -b feature/your-feature
```

After implementing changes:

```bash
git add .
git commit -m "feat: describe your changes"
git push origin feature/your-feature
```

Open a pull request against the main branch.

Contributions should maintain:

- Code quality
- Automated test coverage
- Reproducible research results
- Clear documentation
- Separation between production and experimental components
- Secure handling of configuration and credentials

---

## 29. Author

### Karthik K B

B.Tech - Artificial Intelligence and Machine Learning

Interests:

- Artificial Intelligence
- Machine Learning
- Software Engineering
- Quantum Computing
- Backend Development
- Cloud Infrastructure
- Intelligent Developer Tools

GitHub:

https://github.com/karthikkb0580-cmd

Project Repository:

https://github.com/karthikkb0580-cmd/Quant-CI

---

## 30. Acknowledgements

QuantCI is built using open-source software and research tools.

Special acknowledgement to:

- Apache Software Foundation
- Apache ActiveMQ
- Apache HBase
- Python Software Foundation
- React
- FastAPI
- PostgreSQL
- Scikit-learn
- Google OR-Tools
- IBM Qiskit
- Docker
- GitHub
- Vercel
- Render
- Neon

---

## 31. Disclaimer

QuantCI is an academic and experimental software engineering project.

Reported research results are based on historical evaluation and should not be interpreted as guaranteed production performance.

Quantum optimization experiments are exploratory and do not establish quantum advantage.

The deployed platform is intended for demonstration, research and further development.

---

## 32. Project Links

| Resource | Link |
|---|---|
| Live Website | https://quant-ci-tawny.vercel.app |
| Backend API | https://quantci-api.onrender.com |
| API Health | https://quant-ci-tawny.vercel.app/api/v1/health |
| API Readiness | https://quant-ci-tawny.vercel.app/api/v1/readiness |
| GitHub Repository | https://github.com/karthikkb0580-cmd/Quant-CI |
| GitHub Actions | https://github.com/karthikkb0580-cmd/Quant-CI/actions |
| Developer Profile | https://github.com/karthikkb0580-cmd |

---

<div align="center">

### QuantCI

**Intelligent Test Selection. Efficient Continuous Integration. Experimental Quantum Optimization.**

Built with Python, React, FastAPI, PostgreSQL and Qiskit.

[Launch Application](https://quant-ci-tawny.vercel.app) ·
[Explore Source Code](https://github.com/karthikkb0580-cmd/Quant-CI) ·
[Check API Health](https://quantci-api.onrender.com/api/v1/health)

Developed by **Karthik K B**

</div>
