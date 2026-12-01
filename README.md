# QuantCI

### AI-Assisted CI Test Prioritization and Runtime-Budget Optimization

[![Live Website](https://img.shields.io/badge/Live_Website-Coming_Soon-2563EB?style=for-the-badge&logo=vercel)](https://your-quantci-site.vercel.app)
[![GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Qiskit](https://img.shields.io/badge/Qiskit-Research-6929C4?logo=qiskit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerization-2496ED?logo=docker&logoColor=white)
![Machine Learning](https://img.shields.io/badge/Machine_Learning-scikit--learn-F7931E)
![Dataset](https://img.shields.io/badge/Dataset-706%2C691_Records-success)
![Frontend Tests](https://img.shields.io/badge/Frontend_Tests-20%2F20-brightgreen)

**Live Website:** [https://your-quantci-site.vercel.app](https://your-quantci-site.vercel.app)

*The website URL is a placeholder and will be updated after successful deployment.*

**GitHub Repository:** [Quant-CI](https://github.com/karthikkb0580-cmd/Quant-CI)

> Intelligent test selection for efficient continuous integration through historical intelligence, repository analysis, machine learning and optimization.

---

## Table of Contents

- [Overview](#1-overview)
- [Key Results](#2-key-results)
- [Problem Statement](#3-problem-statement)
- [Project Objectives](#4-project-objectives)
- [Features](#5-features)
- [Complete System Architecture](#6-complete-system-architecture)
- [Technology Stack](#7-technology-stack)
- [Dataset Information](#8-dataset-information)
- [Machine Learning Methodology](#9-machine-learning-methodology)
- [Mathematical Formulation](#10-mathematical-formulation)
- [Research Results](#11-research-results)
- [Quantum Computing Research](#12-quantum-computing-research)
- [Duration Estimation](#13-duration-estimation)
- [Project Structure](#14-project-structure)
- [Installation](#15-installation)
- [Running the Application](#16-running-the-application)
- [API Documentation](#17-api-documentation)
- [Testing and Validation](#18-testing-and-validation)
- [Continuous Integration](#19-continuous-integration)
- [Cloud Deployment](#20-cloud-deployment)
- [Security](#21-security)
- [Evaluation Artifacts](#22-evaluation-artifacts)
- [Limitations](#23-limitations)
- [Future Enhancements](#24-future-enhancements)
- [Documentation](#25-documentation)
- [Project Status](#26-project-status)
- [Author](#27-author)
- [License](#28-license)

---

## 1. Overview

QuantCI is a research-oriented developer intelligence platform designed to improve Continuous Integration (CI) workflows through repository analysis, historical test failure estimation, runtime-constrained test selection, machine learning and experimental quantum computing.

Traditional CI systems frequently execute complete test suites after code changes, which may introduce unnecessary computational overhead and delayed developer feedback.

QuantCI analyzes historical test execution records and repository information to identify relevant and high-risk tests. It selects a subset of candidate tests within a specified runtime budget.

The project combines:

- Software engineering
- Artificial intelligence
- Machine learning
- Repository intelligence
- Classical optimization
- Quantum computing research
- Automated software testing
- Full-stack application development
- Cloud deployment

The live application implements historical intelligence and greedy test selection. Automatic ML inference and quantum optimization are evaluated separately in the offline research pipeline.

---

## 2. Key Results

| Metric | Recorded Result |
|---|---:|
| Historical execution records | 706,691 |
| Historical repositories | 2 |
| ActiveMQ execution records | 159,402 |
| HBase execution records | 547,289 |
| Held-out build groups | 141 |
| Held-out candidate executions | 138,322 |
| Held-out observed failures | 73 |
| Failures detected at 5% runtime budget | 35 / 73 |
| Failures detected at 10% runtime budget | 46 / 73 |
| Failures detected at 25% runtime budget | 58 / 73 |
| Failures detected at 50% runtime budget | 67 / 73 |
| Failure recall at 5% runtime budget | 47.95% |
| Failure recall at 10% runtime budget | 63.01% |
| Failure recall at 25% runtime budget | 79.45% |
| Failure recall at 50% runtime budget | 91.78% |
| Failure recall at 100% runtime budget | 100.00% |
| Random baseline seeds per repository and budget | 30 |
| Duration-estimator validation records | 20,000 |
| Previously recorded Python tests passed | 701 |
| Latest local frontend tests passed | 20 / 20 |
| Previously recorded browser tests passed | 11 |
| Latest local frontend build time | 2.56 seconds |
| Frontend modules transformed | 1,618 |

These results represent retrospective evaluation under estimated execution-time budgets.

They do not establish equivalent reductions in measured CI wall-clock execution time.

---

## 3. Problem Statement

Modern software repositories contain extensive test suites that can require significant execution time and computational resources.

Traditional CI approaches introduce several challenges:

- Long test execution times
- Delayed developer feedback
- Increased computational costs
- Redundant test execution
- Inefficient resource utilization
- Delayed detection of software failures
- Limited prioritization of high-risk tests
- Difficulty analyzing large software repositories

QuantCI addresses these challenges through historical failure intelligence, repository analysis and runtime-constrained test optimization.

---

## 4. Project Objectives

1. Analyze software repositories and source files.
2. Identify relevant software tests.
3. Analyze dependencies and test impact.
4. Estimate historical test failure risk.
5. Estimate test execution duration.
6. Select tests under predefined runtime constraints.
7. Compare machine learning and historical baselines.
8. Evaluate classical optimization techniques.
9. Explore quantum optimization approaches.
10. Provide measurable and reproducible research results.
11. Develop an interactive developer intelligence platform.

---

## 5. Features

### Repository Intelligence

- Public GitHub repository analysis
- Project ZIP analysis
- Python source file inspection
- Jupyter Notebook inspection
- Static source code analysis
- Test discovery
- Dependency analysis
- Test impact analysis
- Source-level risk identification
- Ordered validation recommendations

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

- Configurable runtime budgets
- Manual risk scoring
- Historical risk scoring
- Greedy optimization
- Risk-per-second selection
- Classical optimization research
- OR-Tools benchmarking
- Estimated runtime reduction

### Quantum Computing Research

- Quadratic Unconstrained Binary Optimization
- Ising model formulation
- Quantum Approximate Optimization Algorithm
- Qiskit simulation
- Hybrid classical-quantum experiments
- Classical versus quantum benchmarking

### Historical Data Management

- PostgreSQL-based application history
- SQLite-based offline research compatibility
- Historical data migration
- Database schema management
- Training-only historical scoring
- CSV history previews

### Interactive Dashboard

- Responsive React interface
- Professional landing page
- Developer workspace
- Project review workspace
- Test optimization workspace
- Historical evaluation visualization
- Interactive results

---

## 6. Complete System Architecture

The architecture integrates the live application, repository intelligence, historical data, machine learning research, classical optimization, quantum experiments, automated testing and proposed cloud deployment.

Dashed deployment links represent proposed infrastructure that has not yet been verified.

## System Architecture

```mermaid
flowchart TD

    USER["User / Developer"] --> FRONTEND

    subgraph CLIENT["Frontend — React + Vite"]
        FRONTEND["Web Application"]
        DASHBOARD["Dashboard"]
        PROJECT["Project Review"]
        OPTIMIZER["Test Optimizer"]
        RESULTS["Results and Analytics"]

        FRONTEND --> DASHBOARD
        FRONTEND --> PROJECT
        FRONTEND --> OPTIMIZER
        FRONTEND --> RESULTS
    end

    FRONTEND <-->|REST API / JSON| API

    subgraph SERVER["Backend — FastAPI"]
        API["API Gateway"]
        VALIDATION["Request Validation and Security"]

        API --> VALIDATION

        subgraph ANALYSIS["Repository Intelligence"]
            INPUT["GitHub / ZIP / Python / Notebook"]
            STATIC["Static Code Analysis"]
            DISCOVERY["Test Discovery"]
            IMPACT["Dependency and Impact Analysis"]
            REPORT["Project Review Report"]

            INPUT --> STATIC
            STATIC --> DISCOVERY
            DISCOVERY --> IMPACT
            IMPACT --> REPORT
        end

        subgraph ENGINE["Test Optimization Engine"]
            CANDIDATES["Candidate Tests"]
            RISK["Failure Risk Estimation"]
            DURATION["Test Duration Estimation"]
            BUDGET["User Runtime Budget"]
            GREEDY["Greedy Optimization"]
            SELECTED["Optimized Test Subset"]

            CANDIDATES --> RISK
            CANDIDATES --> DURATION
            RISK --> GREEDY
            DURATION --> GREEDY
            BUDGET --> GREEDY
            GREEDY --> SELECTED
        end

        VALIDATION --> INPUT
        VALIDATION --> CANDIDATES
        VALIDATION --> BUDGET

        REPORT --> API
        SELECTED --> API
    end

    subgraph DATABASE["Data Layer"]
        DB[("PostgreSQL")]
        HISTORY["Historical Test Executions"]
        RECORDS["706,691 Execution Records"]

        RECORDS --> HISTORY
        HISTORY --> DB
    end

    DB --> RISK
    DB --> DURATION

    subgraph RESEARCH["Offline ML and Quantum Research"]
        DATASET["ActiveMQ + HBase Dataset"]
        PROCESS["Data Preprocessing"]
        FEATURES["Feature Engineering"]
        SPLIT["Chronological Train / Validation / Test Split"]

        ML["Machine Learning<br/>Logistic Regression"]
        CLASSICAL["Classical Optimization<br/>Greedy + OR-Tools"]
        QUANTUM["Quantum Optimization<br/>QUBO + Ising + QAOA"]

        EVALUATION["Benchmarking and Evaluation"]
        METRICS["Recall / Precision / ROC-AUC / Runtime"]
        ARTIFACTS["Research Results"]

        DATASET --> PROCESS
        PROCESS --> SPLIT
        SPLIT --> FEATURES

        FEATURES --> ML
        FEATURES --> CLASSICAL
        FEATURES --> QUANTUM

        ML --> EVALUATION
        CLASSICAL --> EVALUATION
        QUANTUM --> EVALUATION

        EVALUATION --> METRICS
        METRICS --> ARTIFACTS
    end

    DATASET --> RECORDS
    ARTIFACTS -.-> RESULTS

    subgraph CLOUD["Proposed Cloud Deployment"]
        GITHUB["GitHub Repository"]
        CI["GitHub Actions<br/>Testing and Validation"]
        VERCEL["Vercel<br/>Frontend Hosting"]
        RENDER["Render<br/>FastAPI Hosting"]
        NEON[("Neon PostgreSQL")]

        GITHUB --> CI
        CI --> VERCEL
        CI --> RENDER
        VERCEL <-->|HTTPS API| RENDER
        RENDER --> NEON
    end

    VERCEL -.-> FRONTEND
    RENDER -.-> API
    NEON -.-> DB

    classDef frontend fill:#2563eb,stroke:#1d4ed8,color:#ffffff
    classDef backend fill:#059669,stroke:#047857,color:#ffffff
    classDef database fill:#7c3aed,stroke:#6d28d9,color:#ffffff
    classDef research fill:#d97706,stroke:#b45309,color:#ffffff
    classDef quantum fill:#9333ea,stroke:#7e22ce,color:#ffffff
    classDef cloud fill:#334155,stroke:#1e293b,color:#ffffff
    classDef optimizer fill:#0891b2,stroke:#0e7490,color:#ffffff

    class FRONTEND,DASHBOARD,PROJECT,OPTIMIZER,RESULTS frontend
    class API,VALIDATION,INPUT,STATIC,DISCOVERY,IMPACT,REPORT backend
    class DB,HISTORY,RECORDS,NEON database
    class DATASET,PROCESS,FEATURES,SPLIT,ML,CLASSICAL,EVALUATION,METRICS,ARTIFACTS research
    class QUANTUM quantum
    class GITHUB,CI,VERCEL,RENDER cloud
    class CANDIDATES,RISK,DURATION,BUDGET,GREEDY,SELECTED optimizer
```

### Architecture Overview

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React, Vite | User interface, project review and optimization dashboard |
| Backend | FastAPI | REST APIs, request validation and application logic |
| Repository Intelligence | Python | Static analysis, test discovery and dependency analysis |
| Optimization Engine | Greedy Algorithm | Runtime-constrained test selection |
| Database | PostgreSQL | Historical test execution records |
| Machine Learning | scikit-learn | Experimental failure-risk prediction |
| Classical Research | OR-Tools | Classical optimization benchmarking |
| Quantum Research | Qiskit | QUBO, Ising and QAOA experiments |
| CI/CD | GitHub Actions | Automated testing and code validation |
| Frontend Hosting | Vercel | Public website hosting |
| Backend Hosting | Render | Cloud API execution |
| Cloud Database | Neon | Managed PostgreSQL storage |

### Application Workflow

1. The user submits a repository, project ZIP, Python file or notebook.
2. FastAPI validates the request and processes the submitted input.
3. The repository intelligence module performs static analysis, test discovery and dependency analysis.
4. The application generates a project review report.
5. The user provides candidate tests and a runtime budget for optimization.
6. The optimization engine estimates failure risk and execution duration using available historical data or user-provided values.
7. The greedy algorithm selects tests within the specified runtime budget.
8. The frontend displays the analysis and optimization results.

### Research Pipeline

The offline research pipeline processes 706,691 historical execution records from Apache ActiveMQ and Apache HBase.

It evaluates historical baselines, machine learning, classical optimization and quantum optimization techniques independently of the live application.

### Architecture Principles

- Modular and maintainable application design.
- Separation of frontend, backend and database responsibilities.
- Separation of live application logic and experimental research.
- REST-based communication between application layers.
- Automated regression testing and code-quality validation.
- Cloud-independent access from the developer's local computer.

### Implementation Status

The live application uses historical risk estimation and greedy optimization.

Machine learning inference and quantum optimization remain offline research components.

The cloud deployment architecture is proposed and has not yet been verified.  

The live application and offline research pipeline are intentionally separated. The architecture does not imply that automatic machine learning inference or quantum optimization is currently integrated into the live application.

---

## 7. Technology Stack

| Category | Technologies |
|---|---|
| Programming Languages | Python, JavaScript |
| Python Version | 3.14 |
| Frontend | React, Vite |
| UI and Animation | GSAP, Lucide, CSS |
| Backend | FastAPI, Uvicorn |
| Database | PostgreSQL, SQLite |
| ORM | SQLAlchemy |
| Database Driver | psycopg |
| Database Migration | Alembic |
| Machine Learning | scikit-learn |
| Data Processing | NumPy, pandas |
| Classical Optimization | OR-Tools, Greedy Algorithms |
| Quantum Computing | Qiskit, Qiskit Aer |
| Quantum Algorithms | QAOA |
| Visualization | Matplotlib, Plotly |
| Backend Testing | pytest |
| Frontend Testing | Vitest |
| Browser Testing | Playwright |
| Accessibility Testing | axe-core |
| Python Code Quality | Ruff |
| JavaScript Code Quality | ESLint |
| Code Formatting | Prettier |
| Containerization | Docker, Docker Compose |
| Continuous Integration | GitHub Actions |
| Proposed Frontend Hosting | Vercel |
| Proposed Backend Hosting | Render |
| Proposed Cloud Database | Neon PostgreSQL |
| Version Control | Git, GitHub |

---

## 8. Dataset Information

QuantCI uses historical Continuous Integration execution records from real-world Apache software repositories.

### Dataset Distribution

| Repository | Historical Records | Dataset Contribution |
|---|---:|---:|
| Apache ActiveMQ | 159,402 | 22.56% |
| Apache HBase | 547,289 | 77.44% |
| Total | 706,691 | 100.00% |

### Held-Out Dataset

| Repository | Build Groups | Candidate Executions | Observed Failures |
|---|---:|---:|---:|
| ActiveMQ | 59 | 49,557 | 48 |
| HBase | 82 | 88,765 | 25 |
| Total | 141 | 138,322 | 73 |

### Dataset Processing Pipeline

1. Historical data extraction
2. Data normalization
3. Duplicate handling
4. Commit grouping
5. Chronological partitioning
6. Feature engineering
7. Historical failure estimation
8. Machine learning evaluation
9. Runtime-budget optimization
10. Held-out evaluation

### Data Leakage Prevention

The research pipeline uses chronological and commit-disjoint partitions to reduce temporal data leakage.

Historical API scoring uses training-partition commits only.

Validation and held-out test partitions are excluded from online historical scoring.

---

## 9. Machine Learning Methodology

QuantCI evaluates historical failure prediction and supervised machine learning ranking approaches.

### Historical Failure Baseline

The historical baseline estimates test failure risk using previously observed test execution outcomes.

### Logistic Regression

Logistic regression is evaluated as a supervised machine learning approach for ranking tests according to estimated failure probability.

### Feature Engineering

The research pipeline evaluates historical information and derived features relevant to test failure estimation.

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

### Machine Learning Findings

Logistic regression improved ranking metrics in the reported validation experiments.

However, historical baseline scores performed better in the evaluated greedy runtime-budget selection experiments.

Automatic machine learning inference is not currently connected to the live frontend optimization workflow.

---

## 10. Mathematical Formulation

QuantCI formulates test selection as a budget-constrained optimization problem.

### Objective Function

$$
\max \sum_{i=1}^{n} p_i x_i
$$

### Runtime Constraint

$$
\sum_{i=1}^{n} t_i x_i \leq B
$$

### Binary Decision Variable

$$
x_i \in \{0,1\}
$$

### Mathematical Symbols

| Symbol | Description |
|---|---|
| $p_i$ | Estimated failure risk of test i |
| $t_i$ | Estimated execution duration |
| $x_i$ | Binary test-selection variable |
| $B$ | Available runtime budget |
| $n$ | Number of candidate tests |

### Greedy Ranking Function

$$
Score_i = \frac{p_i}{t_i}
$$

Tests are prioritized according to estimated failure risk per unit of execution time.

Candidates are selected while satisfying the available runtime budget.

The greedy approach is computationally efficient but is not guaranteed to find the exact global optimum.

---

## 11. Research Results

### Held-Out Failure Detection Recall

| Estimated Runtime Budget | QuantCI | Shortest-First | Random (Single Seed) | Random (30-Seed Mean) |
|---|---:|---:|---:|---:|
| 5% | 47.95% | 28.77% | 5.48% | 7.81% |
| 10% | 63.01% | 30.14% | 8.22% | 13.56% |
| 25% | 79.45% | 57.53% | 26.03% | 28.77% |
| 50% | 91.78% | 75.34% | 46.58% | 53.20% |
| 100% | 100.00% | 100.00% | 100.00% | 100.00% |

### Failures Detected

| Runtime Budget | QuantCI | Shortest-First | Random (Single Seed) |
|---|---:|---:|---:|
| 5% | 35 / 73 | 21 / 73 | 4 / 73 |
| 10% | 46 / 73 | 22 / 73 | 6 / 73 |
| 25% | 58 / 73 | 42 / 73 | 19 / 73 |
| 50% | 67 / 73 | 55 / 73 | 34 / 73 |
| 100% | 73 / 73 | 73 / 73 | 73 / 73 |

### Recall Improvement

| Runtime Budget | Improvement Over Shortest-First | Improvement Over Random (30-Seed Mean) |
|---|---:|---:|
| 5% | +19.18 pp | +40.14 pp |
| 10% | +32.88 pp | +49.45 pp |
| 25% | +21.92 pp | +50.68 pp |
| 50% | +16.44 pp | +38.58 pp |
| 100% | 0.00 pp | 0.00 pp |

The improvement values are expressed in percentage points and calculated using unrounded source results.

### Repository-Level Evaluation

| Runtime Budget | ActiveMQ Recall | HBase Recall |
|---|---:|---:|
| 5% | 56.25% (27/48) | 32.00% (8/25) |
| 10% | 75.00% (36/48) | 40.00% (10/25) |
| 25% | 91.67% (44/48) | 56.00% (14/25) |
| 50% | 95.83% (46/48) | 84.00% (21/25) |
| 100% | 100.00% (48/48) | 100.00% (25/25) |

### Major Research Findings

- QuantCI detected 35 of 73 observed failures within a 5% estimated runtime budget.
- QuantCI detected 46 of 73 observed failures within a 10% estimated runtime budget.
- QuantCI detected 58 of 73 observed failures within a 25% estimated runtime budget.
- QuantCI detected 67 of 73 observed failures within a 50% estimated runtime budget.
- QuantCI achieved 63.01% recall at a 10% estimated runtime budget.
- QuantCI achieved 91.78% recall at a 50% estimated runtime budget.
- QuantCI outperformed shortest-first selection at every evaluated budget below 100%.
- QuantCI outperformed the 30-seed random baseline mean at every evaluated budget below 100%.

### Research Interpretation

The results demonstrate the potential of historical intelligence for runtime-constrained test selection.

The results do not establish guaranteed performance on future repositories or equivalent reductions in actual CI wall-clock execution time.

ActiveMQ's validation partition contains only six observed failures, which limits statistical confidence.

### Research Sources

- [Held-Out Comparison](results/evaluation/heldout_comparison_v2.csv)
- [Method Comparison](results/evaluation/method_comparison_v2.json)
- [Random Multiseed Evaluation](results/evaluation/random_multiseed_v2.csv)

---

## 12. Quantum Computing Research

QuantCI explores experimental quantum optimization approaches for software test selection.

### Quantum Research Pipeline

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

### Experimental Random Seeds

| Seed |
|---:|
| 42 |
| 123 |
| 2026 |

### Quantum Technologies

- Qiskit
- Qiskit Aer
- Qiskit Algorithms
- QAOA
- QUBO
- Ising Hamiltonians
- Hybrid classical-quantum optimization

Quantum optimization remains an offline research component.

No quantum advantage, quantum hardware speedup or production quantum optimization capability is claimed.

---

## 13. Duration Estimation

QuantCI supports historical test duration estimation using:

- Test-specific historical median duration
- Global historical median for previously unseen tests
- Explicit cold-start handling
- Timestamp-based historical processing
- Experimental completion-aware estimation

### Recorded Validation Results

| Metric | Result |
|---|---:|
| Duration-estimator validation records | 20,000 |
| Historical median estimation | Implemented |
| Global median fallback | Implemented |
| Cold-start handling | Implemented |
| Completion-aware adapter | Experimental |

The completion-aware adapter is not integrated into the existing production feature-generation pipeline.

The SQLite research database does not separately retain completion timestamps.

---

## 14. Project Structure

```text
Quant-CI/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── history/
│   │   ├── schemas/
│   │   ├── uploads/
│   │   ├── database.py
│   │   └── main.py
│   ├── migrations/
│   └── tests/
│
├── frontend/
│   ├── e2e/
│   ├── src/
│   │   ├── components/
│   │   ├── data/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── pages/
│   │   ├── test/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── data/
├── docs/
├── models/
│
├── results/
│   ├── benchmark/
│   ├── evaluation/
│   ├── history/
│   ├── optimization/
│   ├── quantum/
│   └── quantum_experiments/
│
├── scripts/
├── src/
├── tests/
│
├── .editorconfig
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── requirements.txt
├── ruff.toml
├── verify_env.py
└── README.md
```

---

## 15. Installation

### Prerequisites

- Python 3.14
- Node.js 22
- npm
- Git
- Docker Desktop or an existing PostgreSQL server
- PostgreSQL

### Clone the Repository

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git
cd Quant-CI
```

### Create a Virtual Environment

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

Skip the PostgreSQL setup script if an existing `.env` file already contains the correct credentials.

### Migrate Historical Data

If the original local SQLite history database is available and the destination tables are empty:

```powershell
python -m backend.app.history.migrate_sqlite --expected-rows 706691
```

### Verify Historical Data

```powershell
python -m backend.app.history.migrate_sqlite --expected-rows 706691 --verify-only
```

### Expected Dataset Counts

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

The original local historical database is excluded from GitHub.

A fresh clone requires preparing the dataset separately before using historical optimization.

See [PostgreSQL Setup](docs/POSTGRESQL.md) and [Dataset Documentation](docs/DATASET.md).

---

## 16. Running the Application

### Start the Backend

From the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Start the Frontend

Open another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

### Local Application URLs

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| Backend | http://127.0.0.1:8000 |
| API Documentation | http://127.0.0.1:8000/docs |
| Health Check | http://127.0.0.1:8000/api/v1/health |
| Readiness | http://127.0.0.1:8000/api/v1/readiness |

### Combined Production Build

QuantCI supports serving the React production build directly through FastAPI.

```powershell
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open:

http://127.0.0.1:8000

### Recorded Frontend Build Performance

| Metric | Result |
|---|---:|
| Vite Version | 6.4.6 |
| Modules Transformed | 1,618 |
| Build Duration | 2.56 seconds |
| Main JavaScript Bundle | 293.40 kB |
| Main Bundle Gzip Size | 92.05 kB |
| Workspace JavaScript Bundle | 39.68 kB |
| Workspace Bundle Gzip Size | 11.99 kB |
| Build Status | Successful |

---

## 17. API Documentation

### Application Routes

| Route | Description |
|---|---|
| `/` | Landing page |
| `/app` | Workspace dashboard |
| `/app/projects` | Project review |
| `/app/optimize` | Test optimization |

### REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/health` | Service health |
| GET | `/api/v1/readiness` | Application readiness configuration |
| POST | `/api/optimization/select` | Manual runtime-budget optimization |
| GET | `/api/optimization/historical-tests` | Historical test candidates |
| POST | `/api/optimization/select-from-history` | Historical risk-based optimization |

### Example Optimization Request

```json
{
  "budget_seconds": 60,
  "candidates": [
    {
      "test_id": "test_authentication",
      "risk_score": 0.92,
      "estimated_duration": 20
    },
    {
      "test_id": "test_database",
      "risk_score": 0.85,
      "estimated_duration": 15
    },
    {
      "test_id": "test_api",
      "risk_score": 0.74,
      "estimated_duration": 25
    }
  ]
}
```

### Health Check Response

```json
{
  "status": "ok",
  "service": "QuantCI Live Analysis API",
  "version": "2.0.0"
}
```

Health and readiness endpoints do not independently verify database connectivity.

Interactive Swagger documentation is available in development mode and disabled in production.

---

## 18. Testing and Validation

QuantCI includes automated backend testing, frontend unit testing, browser testing, accessibility testing and code-quality validation.

### Recorded Test Results

| Test Category | Tests Passed |
|---|---:|
| Python Tests Including PostgreSQL | 701 |
| Frontend Unit Tests | 20 |
| Browser Tests | 11 |
| Combined Recorded Test Counts | 732 |

The Python and browser counts are from previously documented local validation.

The latest supplied local frontend run independently confirmed all 20 frontend tests passing.

These counts do not represent a newly verified single execution of every test suite.

### Run Backend Regression Tests

```powershell
python -m pytest backend/tests tests -q
```

### Run PostgreSQL Integration Tests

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
npm ci
npm run format
npm run format:check
npm run lint
npm test
npm run build
```

### Browser Testing

```powershell
cd frontend
npx playwright install chromium
npm run test:e2e
```

The application and required database must be configured before running browser integration tests.

---

## 19. Continuous Integration

QuantCI uses GitHub Actions for automated regression testing and code-quality validation.

### Backend CI Pipeline

1. Repository checkout
2. Python environment setup
3. Dependency installation
4. Dependency validation
5. Environment verification
6. Python syntax validation
7. Ruff linting
8. Python formatting validation
9. Regression testing
10. Test report generation

### Frontend CI Pipeline

1. Repository checkout
2. Node.js environment setup
3. Dependency installation
4. ESLint validation
5. Vitest unit testing
6. Prettier formatting validation
7. Vite production build

### GitHub Actions Status

[![QuantCI CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

View the latest workflow results:

[GitHub Actions Dashboard](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

---

## 20. Cloud Deployment

### Live Application

[https://your-quantci-site.vercel.app](https://your-quantci-site.vercel.app)

The URL above is a placeholder until successful deployment.

### Proposed Hosting Configuration

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | Neon PostgreSQL |
| Containerization | Docker |
| Continuous Integration | GitHub Actions |
| Repository | GitHub |

### Deployment Options

| Architecture | Status |
|---|---|
| Vercel Frontend + Render Backend + Neon Database | Recommended |
| Render Combined Frontend and Backend + Neon | Supported by existing application design |
| Vercel Frontend and FastAPI Functions | Requires backend modifications |

Vercel-only application hosting requires adapting local upload sessions, shared temporary storage, background cleanup, function execution limits and heavy research dependencies.

### Vercel Frontend Configuration

Create the following file:

`frontend/vercel.json`

```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://your-quantci-api.onrender.com/api/:path*"
    },
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

Replace the placeholder backend URL with the actual deployed API URL.

### Vercel Build Settings

| Configuration | Value |
|---|---|
| Framework | Vite |
| Root Directory | frontend |
| Install Command | npm ci |
| Build Command | npm run build |
| Output Directory | dist |
| Node.js Version | 22.x |

### Backend Hosting Configuration

| Configuration | Value |
|---|---|
| Platform | Render |
| Runtime | Docker |
| Root Directory | Repository root |
| Branch | main |
| Health Check | /api/v1/health |
| Workers | 1 |

### Production Environment Variables

```dotenv
QUANTCI_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE?sslmode=require
QUANTCI_MAX_UPLOAD_BYTES=20000000
QUANTCI_MAX_CONCURRENT_JOBS=1
QUANTCI_DB_POOL_SIZE=2
QUANTCI_DB_MAX_OVERFLOW=1
OMP_NUM_THREADS=1
MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1
```

Production secrets must be configured through the hosting provider's environment settings.

Never commit database passwords or production credentials.

### Production Start Command

```bash
python -m alembic upgrade head && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port "${PORT:-10000}" --workers 1
```

### Deployment Steps

1. Pass GitHub Actions validation.
2. Prepare and verify the Docker build.
3. Create a Neon PostgreSQL database.
4. Configure production environment variables.
5. Apply Alembic database migrations.
6. Deploy the FastAPI backend on Render.
7. Update the Vercel API rewrite configuration.
8. Deploy the React frontend on Vercel.
9. Verify frontend and backend connectivity.
10. Import historical data when database capacity permits.
11. Validate historical test optimization.
12. Update the live website URL in this README.

### Continuous Availability

Cloud hosting allows QuantCI to remain accessible when the developer's computer is switched off.

Vercel frontend hosting is independent of the local computer.

Free backend hosting may suspend inactive instances and introduce cold starts.

A suitably sized non-sleeping backend hosting plan is required for continuous server availability.

Cloud deployment has not yet been verified.

---

## 21. Security

QuantCI includes several application-level security mechanisms:

- Environment-based credential management
- Configurable upload-size limits
- Restricted concurrent processing
- Request identification
- Sanitized error responses
- Configurable CORS origins
- Parameterized database queries
- Database connection timeouts
- Temporary upload expiration
- Upload-session tokens
- Production API documentation restrictions

### Production Security Requirements

Before opening the application to unrestricted public traffic:

- Review authentication and authorization.
- Introduce appropriate rate limiting.
- Validate uploaded files.
- Review decompression and resource limits.
- Monitor database usage.
- Protect production environment variables.
- Review API abuse prevention.
- Implement appropriate logging and monitoring.
- Review multi-instance upload-session storage.
- Coordinate concurrency limits across instances.

Static source inspection does not execute submitted models or establish model accuracy, security or safety.

---

## 22. Evaluation Artifacts

Research results and reproducibility artifacts are available in the `results/` directory.

```text
results/
├── benchmark/
├── evaluation/
│   ├── heldout_comparison_v1.csv
│   ├── heldout_comparison_v2.csv
│   ├── random_multiseed_v1.csv
│   ├── random_multiseed_v2.csv
│   ├── method_comparison_v2.json
│   └── duration_estimator_validation_v1.json
├── history/
├── optimization/
├── quantum/
└── quantum_experiments/
```

### Research References

- [Held-Out Evaluation](results/evaluation/heldout_comparison_v2.csv)
- [Method Comparison](results/evaluation/method_comparison_v2.json)
- [Random Multiseed Benchmark](results/evaluation/random_multiseed_v2.csv)
- [Duration Estimator Validation](results/evaluation/duration_estimator_validation_v1.json)

---

## 23. Limitations

- Estimated runtime reductions are not measured CI wall-clock reductions.
- ActiveMQ validation contains only six observed failures.
- Research findings may not generalize to every software repository.
- Automatic ML inference is not connected to the live frontend.
- Quantum optimization remains experimental.
- No quantum advantage has been established.
- CSV history previews are session-scoped.
- Persistent project registration remains unfinished.
- Project-linked persistent imports require further development.
- Completion-aware duration estimation remains experimental.
- Source inspection does not establish model accuracy or safety.
- Cloud deployment and production security require validation.

---

## 24. Future Enhancements

- Live machine learning inference
- Automated GitHub pull request analysis
- GitHub Actions integration for live test selection
- Persistent project management
- User authentication and authorization
- Multi-repository learning
- Real-time CI execution monitoring
- Distributed test optimization
- Advanced execution-duration prediction
- Model explainability
- Scalable object-storage uploads
- Cloud observability
- Resource monitoring
- Expanded quantum benchmarking
- Enterprise developer intelligence dashboards
- More rigorous cross-repository evaluation

---

## 25. Documentation

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System architecture |
| [Dataset](docs/DATASET.md) | Dataset information |
| [Methodology](docs/METHODOLOGY.md) | Research methodology |
| [Experiments](docs/EXPERIMENTS.md) | Experimental evaluation |
| [PostgreSQL](docs/POSTGRESQL.md) | Database setup |
| [ML Project Review](docs/ML_PROJECT_REVIEW.md) | Project review functionality |
| [Application Validation](docs/APP_VALIDATION.md) | Application testing |
| [Quality Review](docs/QUALITY_REVIEW.md) | Code quality and result verification |
| [Security](docs/SECURITY.md) | Security considerations |
| [Reproducibility](docs/REPRODUCIBILITY.md) | Research reproduction |
| [Limitations](docs/LIMITATIONS.md) | Research limitations |
| [User Guide](docs/USER_GUIDE.md) | Application usage |

---

## 26. Project Status

| Component | Status |
|---|---|
| Historical Data Processing | Implemented |
| Dataset Normalization | Implemented |
| Repository Intelligence | Implemented |
| Static Source Analysis | Implemented |
| Test Discovery | Implemented |
| Dependency Analysis | Implemented |
| Test Impact Analysis | Implemented |
| Historical Failure Estimation | Implemented |
| Historical Duration Estimation | Implemented |
| Greedy Test Optimization | Implemented |
| Machine Learning Research | Evaluated |
| Classical Optimization Research | Evaluated |
| Quantum Optimization Research | Experimental |
| FastAPI Backend | Implemented |
| React Frontend | Implemented |
| PostgreSQL Integration | Implemented |
| Automated Testing | Implemented |
| GitHub Actions | Configured |
| Live ML Inference | Planned |
| Persistent Project Management | Planned |
| Cloud Deployment | Planned |
| Continuous Production Availability | Planned |

---

## 27. Author

### Karthik K B

**B.Tech — Artificial Intelligence and Machine Learning**

Research and Development Interests:

- Artificial Intelligence
- Machine Learning
- Deep Learning
- Software Engineering
- Quantum Computing
- Optimization Algorithms
- MLOps
- DevOps
- Full-Stack Development
- Developer Intelligence Systems

**GitHub:** [karthikkb0580-cmd](https://github.com/karthikkb0580-cmd)

**Project Repository:** [Quant-CI](https://github.com/karthikkb0580-cmd/Quant-CI)

**Live Application:** [QuantCI Website](https://your-quantci-site.vercel.app)

---

## 28. License

No license has been specified.

A public repository without an explicit license does not automatically grant permission to reuse or redistribute its contents.

---

<div align="center">

# QuantCI

### Intelligent Test Selection for Efficient Continuous Integration

**Artificial Intelligence | Software Engineering | Classical Optimization | Quantum Computing**

**706,691 Historical Records | 73 Held-Out Failures | 91.78% Recall at 50% Estimated Runtime Budget**

[Live Website](https://your-quantci-site.vercel.app) · [Repository](https://github.com/karthikkb0580-cmd/Quant-CI) · [GitHub Actions](https://github.com/karthikkb0580-cmd/Quant-CI/actions)

Developed by **Karthik K B**

</div>
