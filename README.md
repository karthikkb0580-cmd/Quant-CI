# QuantCI

AI-Assisted CI Test Prioritization and Runtime-Budget Optimization

## Overview

QuantCI is a research-oriented CI optimization project combining repository intelligence, historical failure prediction, and runtime-constrained test selection.

## Features

- FastAPI backend
- React and Vite frontend
- Repository static analysis
- Dependency-aware test impact analysis
- Historical CI execution ingestion
- Chronological commit-disjoint dataset splitting
- Historical failure baseline
- Logistic regression ranking model
- Greedy runtime-budget optimization
- Classical and quantum optimization research

## Technology Stack

Backend: Python, FastAPI

Frontend: React, Vite

Machine Learning: scikit-learn

Optimization: Greedy algorithm, OR-Tools

Quantum Research: Qiskit

Historical Data: PostgreSQL for the API; SQLite retained for research tools

Testing: pytest, Ruff, ESLint, Vitest, Playwright, axe-core

## Running the Backend

Open PowerShell in the QuantCI project directory.

Follow [PostgreSQL setup](docs/POSTGRESQL.md) for database configuration and migration. The full app and browser verification commands are in [app validation](docs/APP_VALIDATION.md).

Activate the virtual environment and run:

    python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

## Running the Frontend

Open another terminal.

Navigate to the frontend directory and run:

    npm install
    npm run dev

Frontend address: http://127.0.0.1:5173

Backend API documentation: http://127.0.0.1:8000/docs

## Optimization API

Endpoint: POST /api/optimization/select

The API accepts test identifiers, risk scores, estimated durations, and a runtime budget.

It selects tests using a greedy risk-per-estimated-second strategy.

The React interface supports manual scores, training-history scores for ActiveMQ and HBase, and CSV history previews scoped to one uploaded project. Historical API candidates must belong to the selected repository's training partition. Automatic ML inference is not connected to the frontend.

The Projects page also reviews public GitHub repositories, project ZIPs, Python files, and notebooks. It reports source errors and risk indicators with locations, recognized model families and possible applications, task-specific validation guidance, and an ordered test plan with a time budget. Source inspection does not execute a model or establish its accuracy or safety. See [ML project review](docs/ML_PROJECT_REVIEW.md) for supported inputs, endpoints, and limitations.

The landing page is at `/`; the workspace routes are `/app`, `/app/projects`, and `/app/optimize`. Build the frontend before starting FastAPI to serve both through port 8000.

## Research

QuantCI analyzes historical CI execution records from ActiveMQ and HBase.

The historical dataset contains 706,691 imported execution records.

Validation experiments compare a historical failure baseline with a logistic regression model.

The ML model improved ranking metrics in the reported validation experiments.

However, the historical baseline performed better in the evaluated greedy runtime-budget selection experiments.

The ActiveMQ validation partition contains only six failed executions, limiting statistical confidence.

Runtime savings are estimates based on test durations, not measured CI wall-clock savings.

## Testing

Latest local validation: 701 Python tests (including PostgreSQL), 20 frontend unit tests, and 11 browser tests passed. Ruff, ESLint, formatting checks, and the production build passed. See the [accuracy and code review](docs/QUALITY_REVIEW.md) for independent result verification, and [app validation](docs/APP_VALIDATION.md) to repeat the checks.

## Limitations

- CSV history is session-only and is not persisted to PostgreSQL. Persistent project registration, listing, deletion, and project-linked imports remain unfinished.
- ML ranking is not yet integrated into the React optimization workflow.
- Estimated savings do not represent measured CI wall-clock savings.
- Quantum optimization is an experimental research component.

## License

No license has been specified.

## Verified Historical Evaluation

QuantCI evaluates time-budgeted CI test selection using historical
ActiveMQ and HBase execution records.

The evaluation uses chronological train, validation, and held-out
test partitions with disjoint commit sets.

### Held-Out Failure Detection Recall

| Estimated Runtime Budget | QuantCI | Shortest-First | Random (Single Seed) |
| ------------------------ | ------: | -------------: | -------------------: |
| 5%                       |  47.95% |         28.77% |                5.48% |
| 10%                      |  63.01% |         30.14% |                8.22% |
| 25%                      |  79.45% |         57.53% |               26.03% |
| 50%                      |  91.78% |         75.34% |               46.58% |
| 100%                     | 100.00% |        100.00% |              100.00% |

The held-out evaluation contains 73 observed failures:
48 from ActiveMQ and 25 from HBase.

The random baseline was additionally evaluated across 30 seeds
for each repository and runtime budget.

These results represent retrospective failure-detection recall
under estimated runtime budgets, not measured CI speedups.

### Duration Estimation

QuantCI includes a historical duration estimator that supports
test-specific median durations and a global historical median
for previously unseen tests.

Cold-start estimates are explicitly marked unavailable.

A separate completion-aware adapter delays historical updates
until a build's completion timestamp precedes prediction time.

The SQLite history database stores normalized run timestamps
but does not separately retain completion timestamps.

The completion-aware adapter is experimental and is not yet
integrated into the existing production feature-generation
pipeline. Existing feature-generation defaults remain unchanged.

The duration-estimator validation processed 20,000 historical
records in timestamp batches. This does not independently prove
completion-time isolation.

### Evaluation Artifacts

Versioned evaluation files are preserved in
`results/evaluation/`.

Important files include:

- `heldout_comparison_v1.csv`
- `heldout_comparison_v2.csv`
- `random_multiseed_v1.csv`
- `random_multiseed_v2.csv`
- `method_comparison_v2.json`
- `duration_estimator_validation_v1.json`

### Verification Commands

Run backend and ML tests:

    python -m pytest tests backend/tests -q

Build the frontend:

    cd frontend
    npm run build
