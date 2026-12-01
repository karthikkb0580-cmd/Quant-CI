# QuantCI System Architecture

## Architecture Overview

QuantCI follows a modular, local-first research architecture.

## Application layout

The React/FastAPI application is separate from the research pipeline. FastAPI serves the built frontend at `/` and `/app`; Vite provides the frontend development server. PostgreSQL stores the application's historical dataset.

| Directory | Responsibility |
| --- | --- |
| `frontend/src/pages` | Route-level landing, dashboard, projects, and optimizer views, with page styles |
| `frontend/src/components` | Reusable brand and evaluation components |
| `frontend/src/hooks` | Request lifecycle, optimizer state, and scroll motion |
| `frontend/src/lib` | HTTP handling, number formatting, and candidate validation |
| `frontend/src/data` | Published historical evidence consumed by the UI |
| `backend/app/api` | HTTP validation, status codes, and response handling |
| `backend/app/history` | CSV processing, history scoring, selection, and migration utilities |
| `backend/app/intelligence` | Repository inspection, test discovery, and impact analysis |
| `backend/app/uploads` | Archive validation and temporary upload storage |
| `backend/app/database.py` | Database connections and pooling |
| `backend/migrations` | Versioned Alembic schema migrations |
| `backend/tests`, `tests` | Backend and research regression suites |
| `frontend/e2e` | Browser workflows and accessibility assertions |
| `scripts/validation` | Independent verification of API results and published evidence |
| `src` | Research, model training, optimization experiments, and legacy Streamlit demo |
| `results` | Versioned research outputs; no credentials or database files |

The historical API accepts only candidates in the selected repository's training history. The published held-out evaluation is a research protocol: it includes observed held-out test groups, with a smoothed prior and training-median duration for unseen tests. Its failure counts describe that historical experiment, not predictions for a new repository.

CSV previews are currently session-only. Persistent project CRUD and project-linked imports are not implemented. `backend/backups` is an archived snapshot, excluded from runtime and formatting checks.

## Research pipeline

```mermaid
flowchart TB
    subgraph Data Layer
        A[LRTS Dataset]
        B[Test Execution Records]
        C[Commit Metadata]
    end

    subgraph Processing Layer
        D[Dataset Validation]
        E[Normalization]
        F[Temporal Splitting]
        G[Feature Engineering]
    end

    subgraph Intelligence Layer
        H[Logistic Regression]
        I[Random Forest]
        J[Risk Prediction]
    end

    subgraph Optimization Layer
        K[Candidate Selection]
        L[Greedy Solver]
        M[CP-SAT Solver]
        N[QUBO Formulation]
        O[Ising Conversion]
        P[QAOA Simulator]
        Q[Slack Repair]
    end

    subgraph Presentation Layer
        R[Evaluation Engine]
        S[Streamlit Dashboard]
        T[Research Reports]
    end

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    G --> I
    H --> J
    I --> J
    J --> K
    K --> L
    K --> M
    K --> N
    N --> O
    O --> P
    P --> Q
    L --> R
    M --> R
    Q --> R
    R --> S
    R --> T
```

## Design Principles

- Modular implementation
- Local-first execution
- Reproducible experimentation
- Temporal data separation
- Conservative execution constraints
- Independent solution verification
- Transparent research limitations

## Data Storage

Raw data, processed datasets, trained models and experiment artifacts are stored locally.

The API uses PostgreSQL configured through `.env`. SQLite remains available to research tools and is retained as the migration source. No paid cloud service is required.

## Deployment

The main application runs locally through FastAPI and React. Build with `npm run build` in `frontend`, then start `backend.app.main:app` with Uvicorn. See `APP_VALIDATION.md` for PowerShell commands.

The legacy Streamlit research dashboard and research pipeline use the Python environment separately from the React workspace.
