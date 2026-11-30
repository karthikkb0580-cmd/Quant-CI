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

Historical Data: SQLite

Testing: pytest

## Running the Backend

Open PowerShell in the QuantCI project directory.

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

The React interface currently uses demonstration risk scores and estimated durations supplied by the user. Automatic ML inference is not yet connected to the frontend.

## Research

QuantCI analyzes historical CI execution records from ActiveMQ and HBase.

The historical dataset contains 706,691 imported execution records.

Validation experiments compare a historical failure baseline with a logistic regression model.

The ML model improved ranking metrics in the reported validation experiments.

However, the historical baseline performed better in the evaluated greedy runtime-budget selection experiments.

The ActiveMQ validation partition contains only six failed executions, limiting statistical confidence.

Runtime savings are estimates based on test durations, not measured CI wall-clock savings.

## Testing

Backend tests: 159 passed

Research tests: 466 passed

Total automated tests: 625 passed

Frontend production build: successful

## Limitations

- Frontend optimization currently uses request-supplied scores.
- ML ranking is not yet integrated into the React optimization workflow.
- Estimated savings do not represent measured CI wall-clock savings.
- Quantum optimization is an experimental research component.

## License

No license has been specified.