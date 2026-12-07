<div align="center">

# QuantCI

### Intelligent Testing. Safer Releases. Optimized Computing.

**A risk-aware CI/CD intelligence and DevSecOps platform combining source-code analysis, historical test intelligence, budget-constrained optimization, and quantum computing research.**

[![CI](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml/badge.svg)](https://github.com/karthikkb0580-cmd/Quant-CI/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.14.10-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Frontend-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Qiskit](https://img.shields.io/badge/Qiskit-Quantum_Research-6929C4?style=for-the-badge&logo=qiskit&logoColor=white)](https://www.ibm.com/quantum/qiskit)

[![Stars](https://img.shields.io/github/stars/karthikkb0580-cmd/Quant-CI?style=flat-square)](https://github.com/karthikkb0580-cmd/Quant-CI/stargazers)
[![Forks](https://img.shields.io/github/forks/karthikkb0580-cmd/Quant-CI?style=flat-square)](https://github.com/karthikkb0580-cmd/Quant-CI/network/members)
[![Issues](https://img.shields.io/github/issues/karthikkb0580-cmd/Quant-CI?style=flat-square)](https://github.com/karthikkb0580-cmd/Quant-CI/issues)
[![Last Commit](https://img.shields.io/github/last-commit/karthikkb0580-cmd/Quant-CI?style=flat-square)](https://github.com/karthikkb0580-cmd/Quant-CI/commits/main/)
![Repository Size](https://img.shields.io/github/repo-size/karthikkb0580-cmd/Quant-CI?style=flat-square)

[**Live Website**](https://quant-ci-tawny.vercel.app) ·
[**Repository Workspace**](https://quant-ci-tawny.vercel.app/app/repositories) ·
[**API Health**](https://quantci-api.onrender.com/api/v1/health) ·
[**Documentation**](docs/) ·
[**Report an Issue**](https://github.com/karthikkb0580-cmd/Quant-CI/issues)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Proposed Solution](#proposed-solution)
- [Core Features](#core-features)
- [System Architecture](#system-architecture)
- [Code Intelligence Engine](#code-intelligence-engine)
- [End-to-End Workflow](#end-to-end-workflow)
- [Historical Data Intelligence](#historical-data-intelligence)
- [Statistical Risk Estimation](#statistical-risk-estimation)
- [Optimization Engine](#optimization-engine)
- [Execution Modes](#execution-modes)
- [Safety and Decision Engine](#safety-and-decision-engine)
- [Quantum Computing Research](#quantum-computing-research)
- [Dataset and Evaluation](#dataset-and-evaluation)
- [Database Architecture](#database-architecture)
- [Technology Stack](#technology-stack)
- [Repository Structure](#repository-structure)
- [Installation](#installation)
- [GitHub Actions Integration](#github-actions-integration)
- [API Reference](#api-reference)
- [Testing and Validation](#testing-and-validation)
- [Security and Privacy](#security-and-privacy)
- [Deployment Architecture](#deployment-architecture)
- [Real-World Applications](#real-world-applications)
- [Limitations](#limitations)
- [Development Roadmap](#development-roadmap)
- [Contributing](#contributing)
- [Author](#author)

---

## Overview

**QuantCI** is an intelligent continuous integration and software testing optimization platform designed to improve testing efficiency while preserving configurable software reliability and security policies.

Traditional CI/CD pipelines frequently execute complete automated test suites after every code change. For repositories containing thousands of tests, this can increase infrastructure costs, developer waiting time, and resource consumption.

QuantCI addresses this challenge by combining:

- Repository-specific historical test intelligence.
- Statistical failure probability estimation.
- Budget-constrained test selection.
- AST-based source-code security scanning.
- Heuristic business-criticality classification.
- Mandatory test protection.
- Shadow-mode validation.
- Conservative full-suite fallback.
- Classical and quantum optimization research.

QuantCI continuously collects real execution outcomes from configured repositories and uses them to generate explainable testing recommendations.

The production platform uses classical optimization. Quantum computing remains a separate experimental research component.

> QuantCI is an engineering and research prototype. It does not claim guaranteed failure detection, comprehensive vulnerability coverage, enterprise certification, or demonstrated quantum advantage.

---

## Problem Statement

Modern software applications contain increasingly large and complex test suites.

Executing every test after every commit introduces several challenges:

| Problem | Impact |
|---|---|
| Repeated regression testing | Increased execution time |
| Large test suites | Higher computational workload |
| Expensive CI runners | Increased infrastructure costs |
| Slow developer feedback | Reduced development productivity |
| Missing historical intelligence | Uninformed testing decisions |
| Unsafe test skipping | Undetected software regressions |
| Security-sensitive code changes | Increased operational risk |
| Limited explainability | Difficulty trusting automated decisions |
| Incomplete execution history | Unreliable failure predictions |

Traditional testing systems execute configured tests but do not necessarily determine which tests provide the greatest expected value within a constrained execution budget.

---

## Proposed Solution

QuantCI introduces an intelligence layer between repository analysis and automated test execution.

Instead of blindly skipping tests, QuantCI:

1. Discovers available source files and test candidates.
2. Scans Python source code for potentially unsafe patterns.
3. Identifies possible business-critical components.
4. Retrieves historical test execution statistics.
5. Estimates test failure probabilities and execution durations.
6. Protects mandatory and critical tests.
7. Generates budget-aware test recommendations.
8. Evaluates recommendations against safety policies.
9. Executes the selected subset or configured full suite.
10. Stores actual execution outcomes for future recommendations.

The objective is to maximize expected failure detection while minimizing unnecessary computational work.

---

## Core Features

### Repository Intelligence

- GitHub repository registration.
- Repository-specific execution history.
- Repository ownership and authorization.
- Historical workflow artifact collection.
- Source-file and uploaded project inspection.
- Repository lifecycle management.
- Data-quality monitoring.

### Code Intelligence

- Python Abstract Syntax Tree analysis.
- Potential security issue detection.
- File-level business-criticality signals.
- Severity and confidence classification.
- File and line-level findings.
- Remediation recommendations.
- Machine-readable JSON reports.
- Conservative execution fallback.

### Test Intelligence

- Historical test failure estimation.
- Execution duration estimation.
- Test discovery through pytest.
- JUnit XML report ingestion.
- Repository-local test statistics.
- Mandatory test configuration.
- Protection for new, stale and under-observed tests.

### Optimization

- Risk-per-second greedy selection.
- Execution budget configuration.
- Mandatory-aware optimization.
- Feasibility validation.
- Explainable test recommendations.
- Manual candidate optimization.
- Classical solver benchmarking.

### Safety

- Full-suite fallback.
- Shadow-mode evaluation.
- Explicit selective-execution opt-in.
- Periodic full-suite execution.
- Historical readiness validation.
- Security-based execution restrictions.
- Repository-scoped integration credentials.

### Quantum Research

- QUBO problem formulation.
- Ising Hamiltonian conversion.
- QAOA simulation.
- Classical-versus-quantum benchmarking.
- Approximation ratio analysis.
- Solver runtime comparison.

---

## System Architecture

QuantCI follows a modular architecture separating the frontend, backend, persistent data, CI execution environment and optional research modules.

```mermaid
flowchart TB

    USER["Developer / DevOps Engineer / QA Engineer"]

    subgraph CLIENT["Presentation Layer"]
        WEB["React + Vite"]
        DASH["Repository Workspace"]
        REVIEW["Source Review Interface"]
        ANALYTICS["Execution Analytics"]
        WEB --> DASH
        WEB --> REVIEW
        WEB --> ANALYTICS
    end

    subgraph BACKEND["FastAPI Application"]
        API["REST API"]
        AUTH["Authentication and Authorization"]
        REPO["Repository Management"]
        COLLECT["Historical Data Collector"]
        INGEST["JUnit Ingestion Service"]
        STATS["Temporal Statistics Engine"]
        READY["Readiness and Shadow Analytics"]
        OPT["Mandatory-Aware Optimizer"]
        SOURCE["Static Source Review"]

        API --> AUTH
        AUTH --> REPO
        AUTH --> COLLECT
        AUTH --> INGEST
        AUTH --> STATS
        AUTH --> READY
        API --> SOURCE
        STATS --> OPT
        READY --> OPT
    end

    subgraph RUNNER["Trusted CI Execution Environment"]
        GHCI["GitHub Actions"]
        SCAN["QuantCI Code Scanner"]
        POLICY["Client Safety Gate"]
        DISCOVER["pytest Discovery"]
        EXEC["Test Execution"]
        XML["Sanitized JUnit XML"]
        JSON["Code Findings JSON"]

        GHCI --> SCAN
        SCAN --> JSON
        SCAN --> POLICY
        POLICY --> DISCOVER
        DISCOVER --> EXEC
        EXEC --> XML
    end

    subgraph STORAGE["Persistence Layer"]
        PG[("PostgreSQL")]
        ART["GitHub Workflow Artifacts"]
    end

    subgraph EXTERNAL["External Services"]
        GH["GitHub REST API"]
    end

    subgraph RESEARCH["Optional Offline Research"]
        DATA["Historical Research Datasets"]
        ML["Statistical and ML Baselines"]
        CLASSICAL["Classical Solvers"]
        QUANTUM["QUBO and QAOA Simulator"]
        EVAL["Benchmark Evaluation"]

        DATA --> ML
        ML --> CLASSICAL
        ML --> QUANTUM
        CLASSICAL --> EVAL
        QUANTUM --> EVAL
    end

    USER --> WEB
    WEB --> API

    COLLECT <--> GH
    COLLECT --> INGEST

    REPO --> PG
    INGEST --> PG
    PG --> STATS
    PG --> READY
    OPT --> PG

    DISCOVER -->|"Recommendation Request"| API
    API -->|"Execution Recommendation"| EXEC
    XML -->|"Authorized Report Upload"| API
    XML --> ART
    JSON --> ART

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef backend fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef security fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef storage fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef research fill:#fef3c7,stroke:#d97706,color:#78350f

    class WEB,DASH,REVIEW,ANALYTICS frontend
    class API,AUTH,REPO,COLLECT,INGEST,STATS,READY,OPT,SOURCE backend
    class SCAN,POLICY security
    class PG,ART storage
    class DATA,ML,CLASSICAL,QUANTUM,EVAL research
```

### Architecture Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation | Repository management, analytics, configuration and recommendations |
| API | Validation, authorization and service orchestration |
| Code Intelligence | Local static analysis and security findings |
| Historical Intelligence | Collection and statistical analysis of test outcomes |
| Optimization | Budget-aware selection and mandatory test protection |
| Safety Engine | Readiness validation and conservative execution decisions |
| Persistence | Repository policies, test history and recommendations |
| CI Runner | Source scanning, test discovery, execution and reporting |
| Research | Offline classical and quantum experimentation |

The backend does not execute third-party repository tests. Test execution occurs within the configured CI environment.

---

## Code Intelligence Engine

QuantCI includes a lightweight Python source-code scanner implemented using the built-in `ast` module.

The scanner analyzes source code without importing or executing the analyzed Python files.

### Code Scanner Architecture

```mermaid
flowchart TD

    A["Git Repository"] --> B["Git File Discovery"]
    B --> C["Python Source Files"]
    C --> D["File and Size Validation"]
    D --> E["Abstract Syntax Tree Parser"]

    E --> F["Security Pattern Analyzer"]
    E --> G["Import and Alias Analyzer"]
    E --> H["Business Criticality Classifier"]

    F --> I["Finding Classification"]
    G --> I
    H --> J["Potentially Critical Files"]

    I --> K["Severity and Confidence"]
    K --> L["File and Line Information"]
    L --> M["Remediation Recommendations"]

    M --> N["Code Findings JSON"]
    J --> N

    N --> O{"High-Severity Findings or Incomplete Scan?"}

    O -->|Yes| P["Disable Selective Execution"]
    O -->|No| Q["Preserve Existing CI Policies"]

    P --> R["Full-Suite Testing"]
    Q --> S["Existing QuantCI Optimizer"]

    classDef danger fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef engine fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef report fill:#ede9fe,stroke:#7c3aed,color:#4c1d95

    class F,G,H engine
    class P,R danger
    class N report
```

### Implemented Security Rules

| Rule ID | Detection | Assigned Severity |
|---|---|---|
| QC001 | Dynamic Python code execution | High |
| QC002 | Operating-system shell execution | High |
| QC003 | Subprocess with shell execution enabled | High |
| QC004 | Potentially unsafe pickle deserialization | High |
| QC005 | Dynamically constructed execution arguments | High |
| QC006 | Possible hardcoded credentials | High |
| QC007 | Potential dynamic SQL construction | High |
| QC008 | Bare exception handling | Medium |

Findings represent potentially unsafe patterns requiring contextual review. Detection of a pattern does not establish that the application contains an exploitable vulnerability.

### Business Criticality Classification

The scanner uses file-path tokens and imported modules to identify potential business-critical categories.

| Category | Example Signals |
|---|---|
| Payment | Stripe, Razorpay, payment, billing, checkout |
| Authentication | JWT, OAuth, auth, login |
| Authorization | Permissions, RBAC, authorization |
| Database | SQLAlchemy, database, migrations |
| Privacy | Encryption, personal data, privacy |

Business criticality and vulnerability severity are separate concepts.

A payment-related file may be business-critical without containing a detected security issue.

The current classifier is heuristic and does not understand complete business logic, indirect dependencies or every naming convention.

### Severity Classification

| Severity | Current Interpretation |
|---|---|
| Critical | Reserved for future context-aware critical findings |
| High | Potentially dangerous code pattern requiring review |
| Medium | Code pattern requiring contextual investigation |
| Low | Reserved for additional lower-severity rules |

The current eight rules emit high or medium severity. Critical and low categories are supported in reports but are not currently assigned by these rules.

### Example Finding

```json
{
  "rule_id": "QC007",
  "file": "services/database.py",
  "line": 24,
  "severity": "HIGH",
  "confidence": "MEDIUM",
  "category": "sql_injection",
  "message": "Potential dynamic SQL construction.",
  "recommendation": "Use parameterized SQL instead of string interpolation."
}
```

The example above illustrates the report format and is not an actual repository finding.

### Run the Scanner

```powershell
python -m integrations.quantci_ci.code_scan
```

The generated report is stored at:

```text
.quantci/code_findings.json
```

To inspect findings in PowerShell:

```powershell
$report = Get-Content ".quantci/code_findings.json" -Raw | ConvertFrom-Json

$report.findings | Format-Table rule_id, file, line, severity, confidence, message -Wrap
```

### Scanner Safety Limits

| Parameter | Limit |
|---|---:|
| Maximum discovered files processed | 5,000 |
| Maximum individual file size | 500 KB |
| Maximum aggregate source bytes | 30 MB |
| Git command timeout | 30 seconds |
| Supported source language | Python |

The scanner checks discovered Python files. A complete scan does not imply that JavaScript, TypeScript, configuration files or the entire multi-language repository have been analyzed.

### CI Security Integration

When the scanner detects a high-severity finding or reports incomplete analysis, the CI client disables selective execution.

The scanner currently reports findings and influences execution policy. It does not automatically block merges, repair source code, map findings to individual tests or persist security findings through dedicated backend database tables.

---

## End-to-End Workflow

```mermaid
sequenceDiagram

    autonumber

    actor DEV as Developer
    participant GH as GitHub
    participant CI as GitHub Actions
    participant SCAN as Code Intelligence
    participant API as QuantCI FastAPI
    participant DB as PostgreSQL
    participant PY as pytest
    participant UI as React Workspace

    DEV->>GH: Push source-code changes
    GH->>CI: Trigger CI workflow

    CI->>SCAN: Analyze discovered Python files
    SCAN-->>CI: Findings and safety decision

    CI->>PY: Discover available tests
    PY-->>CI: Candidate test manifest

    opt Authorized trusted CI integration
        CI->>API: Submit candidates and execution budget
        API->>DB: Retrieve eligible historical observations
        DB-->>API: Failure and duration statistics
        API->>API: Apply readiness and mandatory policies
        API-->>CI: Return execution recommendation
    end

    alt High-risk finding or incomplete analysis
        CI->>PY: Execute configured full suite
    else Selective mode explicitly permitted and validated
        CI->>PY: Execute approved subset
    else Full or shadow mode
        CI->>PY: Execute configured full suite
    end

    PY-->>CI: Return test execution outcomes

    CI->>CI: Sanitize JUnit report

    opt Authorized report ingestion
        CI->>API: Submit sanitized JUnit report
        API->>DB: Validate and persist observations
        DB-->>API: Ingestion receipt
    end

    CI->>GH: Retain configured report artifacts

    UI->>API: Request repository analytics
    API->>DB: Retrieve observed history
    DB-->>API: Repository-specific statistics
    API-->>UI: Return analytics and recommendations
```

---

## Historical Data Intelligence

QuantCI does not require users to manually prepare a research dataset for every repository.

The platform supports historical artifact collection and continuous ingestion of test execution reports.

### Data Collection Pipeline

```mermaid
flowchart LR

    A["GitHub Repository"] --> B["Workflow Runs"]
    B --> C["Artifact Discovery"]

    C --> D{"Valid Accessible JUnit?"}

    D -->|Yes| E["Bounded Download"]
    E --> F["ZIP and XML Validation"]
    F --> G["Test Identity Extraction"]
    G --> H["Outcome and Duration Parsing"]
    H --> I["Duplicate Detection"]
    I --> J[("PostgreSQL")]

    D -->|No| K["Record Missing Evidence"]

    J --> L["Historical Statistics"]
    L --> M["Risk Estimation"]
    M --> N["Future Test Recommendations"]

    classDef database fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    class J database
```

### Collected Data

| Attribute | Description |
|---|---|
| Repository ID | Internal repository identity |
| Commit SHA | Associated source revision |
| Workflow run ID | CI execution identifier |
| Test identity | Canonical test identifier |
| Execution status | Passed, failed, error, skipped or unknown |
| Duration | Observed test execution time |
| Observed timestamp | Time associated with execution |
| Availability timestamp | Time the observation became available |
| Execution mode | Full, shadow or selective |
| Recommendation ID | Associated optimization snapshot |

### Historical Collection Capabilities

- GitHub workflow artifact discovery.
- Bounded artifact downloads.
- JUnit XML parsing.
- Collection checkpoints.
- Cancellation and resume.
- Duplicate ingestion prevention.
- Repository-specific history.
- Scheduled collection when explicitly configured.

Historical artifacts may be expired, unavailable or incomplete. Missing reports are not replaced with synthetic execution outcomes.

Exact pytest test identities require appropriate node ID metadata.

---

## Statistical Risk Estimation

The current production estimator uses a beta-binomial statistical approach.

It estimates a test's probability of failure using its historical passed and failed observations.

### Failure Probability

$$
P_i = \frac{F_i + \alpha}{F_i + S_i + \alpha + \beta}
$$

Where:

| Symbol | Description |
|---|---|
| $P_i$ | Estimated failure probability |
| $F_i$ | Historical failed executions |
| $S_i$ | Historical successful executions |
| $\alpha$ | Prior failure parameter |
| $\beta$ | Prior success parameter |

The default prior uses:

$$
\alpha = 1,\qquad \beta = 1
$$

For example, a test with five historical failures and ninety-five successful executions receives:

$$
P_i = \frac{5+1}{5+95+1+1}
$$

$$
P_i \approx 0.0588
$$

The estimated failure probability is approximately 5.88%.

This is a historical statistical estimate rather than a guarantee of future failure.

### Duration Estimation

The current duration estimator uses the larger of the historical mean and median positive execution duration.

$$
\widehat{t_i} = \max(\operatorname{mean}(t_i),\operatorname{median}(t_i))
$$

Unknown or unusable timing information triggers conservative execution policies.

### Temporal Integrity

Only observations available before the recommendation cutoff are eligible for risk estimation.

This reduces the risk of future-data leakage.

---

## Optimization Engine

QuantCI formulates test selection as a budget-constrained combinatorial optimization problem.

### Mathematical Formulation

Let:

- $n$ represent the number of candidate tests.
- $p_i$ represent estimated failure probability.
- $t_i$ represent estimated execution duration.
- $x_i$ represent binary test selection.
- $B$ represent the available execution budget.
- $M$ represent the mandatory test set.

The objective is:

$$
\max \sum_{i=1}^{n}p_i x_i
$$

Subject to:

$$
\sum_{i=1}^{n}t_i x_i \leq B
$$

$$
x_i \in \{0,1\}
$$

$$
x_i = 1 \quad \forall i \in M
$$

The objective maximizes the expected number of failing tests selected within the available estimated execution budget.

### Greedy Risk-per-Second Selection

The production optimizer prioritizes optional tests using:

$$
Priority_i = \frac{p_i}{t_i}
$$

Mandatory tests are reserved before optional tests are selected.

```mermaid
flowchart TD

    A["Candidate Tests"] --> B["Retrieve Risk and Duration"]
    B --> C["Identify Mandatory Tests"]
    C --> D{"Mandatory Tests Available?"}

    D -->|No| FAIL["Full-Suite Fallback"]

    D -->|Yes| E{"All Durations Known?"}

    E -->|No| FAIL

    E -->|Yes| F["Reserve Mandatory Test Budget"]

    F --> G{"Budget Feasible?"}

    G -->|No| FAIL

    G -->|Yes| H["Calculate Optional Risk per Second"]

    H --> I["Sort Optional Tests"]
    I --> J["Select Tests Within Remaining Budget"]
    J --> K["Validate Recommendation"]
    K --> L["Return Selection and Explanation"]

    classDef danger fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d

    class FAIL danger
    class L success
```

Greedy selection is computationally efficient but does not guarantee the globally optimal solution for every knapsack instance.

The current production budget represents estimated sequential test execution time rather than end-to-end CI wall-clock time.

---

## Execution Modes

QuantCI supports three execution modes.

| Mode | Behavior |
|---|---|
| Full | Execute the configured complete test suite |
| Shadow | Generate a recommendation while executing the configured full suite |
| Selective | Execute an approved subset after readiness and safety validation |

### Full Mode

Full mode collects execution observations without intentionally excluding tests through QuantCI.

### Shadow Mode

Shadow mode evaluates recommendations without relying on them to exclude tests.

The recommended subset is compared against observed full-suite outcomes.

This allows teams to estimate potential failure recall before enabling selective execution.

### Selective Mode

Selective execution requires:

- Explicit repository configuration.
- Sufficient historical evidence.
- Validated candidate discovery.
- Feasible mandatory-test selection.
- Explicit CI client opt-in.
- No applicable full-suite fallback condition.

```mermaid
stateDiagram-v2

    [*] --> CollectingHistory

    CollectingHistory --> FullExecution
    FullExecution --> CollectingHistory
    FullExecution --> ShadowEvaluation : Sufficient history

    ShadowEvaluation --> ShadowEvaluation : Collect matched evidence

    ShadowEvaluation --> SelectiveReady : Readiness thresholds satisfied

    SelectiveReady --> SelectiveExecution : Explicit operator opt-in

    SelectiveExecution --> FullExecution : High-risk scanner finding
    SelectiveExecution --> FullExecution : Incomplete scan
    SelectiveExecution --> FullExecution : Periodic full run due
    SelectiveExecution --> FullExecution : Invalid selection
    SelectiveExecution --> FullExecution : Stale history

    FullExecution --> ShadowEvaluation : Re-evaluate readiness

    SelectiveExecution --> SelectiveExecution : Safety conditions satisfied
```

This diagram represents the logical execution lifecycle rather than literal database state names.

---

## Safety and Decision Engine

QuantCI adopts a conservative approach to automated test selection.

### Default Readiness Policies

| Policy | Default |
|---|---:|
| Minimum complete full-suite runs | 5 |
| Minimum eligible observations | 20 |
| Minimum matched shadow runs | 5 |
| Minimum observed shadow failures | 20 |
| Minimum shadow failure recall | 95% |
| Minimum observations per test | 3 |
| Stale history threshold | 14 days |
| Periodic full-suite interval | 10 recommendations |
| Maximum full-suite interval | 7 days |

These thresholds are configurable operator policies, not statistically guaranteed safety levels.

### Execution Decision Flow

```mermaid
flowchart TD

    A["CI Pipeline Started"] --> B["Source-Code Scan"]

    B --> C{"High-Risk Finding or Incomplete Scan?"}

    C -->|Yes| FULL["Execute Configured Full Suite"]
    C -->|No| D["Discover Test Candidates"]

    D --> E{"Valid Candidate Discovery?"}

    E -->|No| FULL
    E -->|Yes| F["Request Test Recommendation"]

    F --> G{"API and Repository Ready?"}

    G -->|No| FULL
    G -->|Yes| H{"Mandatory Tests and Budget Feasible?"}

    H -->|No| FULL
    H -->|Yes| I{"Selective Execution Explicitly Enabled?"}

    I -->|No| SHADOW["Full or Shadow Execution"]
    I -->|Yes| J{"Periodic Full Suite Required?"}

    J -->|Yes| FULL
    J -->|No| K{"Client Selection Validation Passed?"}

    K -->|No| FULL
    K -->|Yes| SELECT["Execute Approved Test Subset"]

    FULL --> R["Generate JUnit Report"]
    SHADOW --> R
    SELECT --> R

    R --> S["Authorized Historical Ingestion"]

    classDef danger fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef warning fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d

    class FULL danger
    class SHADOW warning
    class SELECT success
```

### Mandatory Test Protection

Tests may become mandatory through:

- Explicit test identifiers.
- Developer-configured critical flags.
- Mandatory markers.
- Mandatory categories.
- New-test protection.
- Supplied changed-test metadata.
- Under-observed or stale-test exploration.

Automatic source-to-test dependency mapping from code scanner findings remains planned.

---

## Quantum Computing Research

QuantCI originated from investigating quantum optimization techniques for continuous integration test selection.

The project retains an optional research environment for evaluating classical and quantum optimization approaches.

### Research Architecture

```mermaid
flowchart TB

    DATA["Historical Research Data"]

    DATA --> PRE["Data Preprocessing"]
    PRE --> SPLIT["Chronological Data Split"]
    SPLIT --> RISK["Training-Only Risk Estimation"]

    RISK --> PROBLEM["Budget-Constrained Optimization Problem"]

    subgraph CLASSICAL["Classical Optimization"]
        GREEDY["Greedy Algorithm"]
        CP["OR-Tools CP-SAT"]
        EXACT["Exact Enumeration"]
        RANDOM["Random Baseline"]
    end

    subgraph QUANTUM["Quantum Optimization"]
        QUBO["QUBO Formulation"]
        ISING["Ising Hamiltonian"]
        CIRCUIT["Parameterized Quantum Circuit"]
        QAOA["QAOA Simulation"]
        MEASURE["Measurement and Feasibility Evaluation"]

        QUBO --> ISING
        ISING --> CIRCUIT
        CIRCUIT --> QAOA
        QAOA --> MEASURE
    end

    PROBLEM --> GREEDY
    PROBLEM --> CP
    PROBLEM --> EXACT
    PROBLEM --> RANDOM
    PROBLEM --> QUBO

    GREEDY --> EVAL["Benchmark Evaluation"]
    CP --> EVAL
    EXACT --> EVAL
    RANDOM --> EVAL
    MEASURE --> EVAL

    EVAL --> METRICS["Objective / Feasibility / Runtime / Approximation"]

    classDef quantum fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef classical fill:#dbeafe,stroke:#2563eb,color:#1e3a8a

    class QUBO,ISING,CIRCUIT,QAOA,MEASURE quantum
    class GREEDY,CP,EXACT,RANDOM classical
```

### QUBO Formulation

Quadratic Unconstrained Binary Optimization represents optimization using binary decision variables.

A conceptual penalty formulation for budget-constrained selection is:

$$
\min_{x,y}
\left[
-\sum_{i=1}^{n}p_i x_i
+
\lambda
\left(
\sum_{i=1}^{n}t_i x_i+s(y)-B
\right)^2
\right]
$$

Here, $s(y)$ represents a non-negative binary-encoded slack variable and $\lambda$ is a penalty coefficient.

A complete implementation must appropriately scale durations, encode constraints and validate solution feasibility.

### QAOA

Quantum Approximate Optimization Algorithm is a hybrid quantum-classical approach for investigating combinatorial optimization.

QuantCI evaluates QAOA through simulation using Qiskit and Qiskit Aer.

### Recorded Optimization Benchmark

The repository contains the following benchmark results across 12 runs per algorithm.

| Algorithm | Optimal Runs | Mean Approximation Ratio | Mean Runtime |
|---|---:|---:|---:|
| Exact Enumeration | 12/12 | 100% | 0.282 ms |
| Greedy | 12/12 | 100% | 0.523 ms |
| OR-Tools CP-SAT | 12/12 | 100% | 7.982 ms |
| Random Sampling | 3/12 | 89.56% | 0.405 s |
| Hybrid Random | 12/12 | 100% | 0.914 s |
| Raw QAOA | 6/12 | 93.90% | 3.353 s |
| Hybrid QAOA | 12/12 | 100% | 3.963 s |

Source: [Unified Benchmark Results](results/benchmark/unified_benchmark_summary.csv)

### Research Conclusion

Classical algorithms outperform the evaluated QAOA approaches in runtime on the recorded benchmark instances.

QuantCI does not claim quantum speedup.

Quantum experimentation is preserved for research, comparative evaluation and future investigation rather than being required for production execution.

---

## Dataset and Evaluation

QuantCI separates historical research datasets from operational repository history.

### Research Dataset

The historical research environment contains 706,691 recorded CI execution observations from Apache ActiveMQ and Apache HBase.

| Project | Historical Observations | Held-Out Observations | Held-Out Failures |
|---|---:|---:|---:|
| Apache ActiveMQ | 159,402 | 49,557 | 48 |
| Apache HBase | 547,289 | 88,765 | 25 |
| Combined | 706,691 | 138,322 | 73 |

These records are used for offline research and are not automatically transferred into newly connected repositories.

### Held-Out Failure Detection

| Estimated Duration Budget | Detected Failures | Failure Recall |
|---|---:|---:|
| 5% | 35 / 73 | 47.95% |
| 10% | 46 / 73 | 63.01% |
| 25% | 58 / 73 | 79.45% |
| 50% | 67 / 73 | 91.78% |
| 100% | 73 / 73 | 100.00% |

Source: [Held-Out Evaluation](results/evaluation/heldout_summary_v2.json)

### Failure Recall

$$
Recall = \frac{TP}{TP+FN}
$$

### Selection Precision

$$
Precision = \frac{TP}{TP+FP}
$$

### Estimated Runtime Reduction

$$
Reduction =
1-\frac{\text{Selected Estimated Duration}}
{\text{Total Candidate Estimated Duration}}
$$

### Budget Utilization

$$
Utilization =
\frac{\text{Selected Estimated Duration}}
{\text{Available Budget}}
$$

Research results are dataset-specific. They do not establish equivalent performance on newly connected Python repositories or measured production infrastructure savings.

---

## Database Architecture

QuantCI uses PostgreSQL to maintain repository ownership, execution evidence, historical statistics and optimization recommendations.

```mermaid
erDiagram

    OWNER ||--o{ REPOSITORY : owns
    OWNER ||--o{ CREDENTIAL : issues

    REPOSITORY o|--o{ CREDENTIAL : scopes
    REPOSITORY ||--o{ COLLECTION : collects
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

    SELECTION {
        string canonical_id
        float risk
        boolean selected
        boolean mandatory
    }

    COLLECTION {
        uuid id PK
        string status
        json checkpoint
    }
```

This is a conceptual entity-relationship diagram. The SQLAlchemy table definitions and Alembic migrations are the authoritative database schema.

### Database Responsibilities

- Repository ownership isolation.
- Scoped integration credentials.
- Historical execution persistence.
- Test identity management.
- Transactional report ingestion.
- Collection checkpoint persistence.
- Recommendation snapshots.
- Shadow-mode evaluation evidence.
- Critical test configuration.

Code scanner findings currently reside in generated JSON reports rather than dedicated PostgreSQL findings tables.

---

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.14.10 |
| Frontend | React, Vite, JavaScript |
| UI and Visualization | CSS, Three.js, GSAP, Lucide |
| Backend | FastAPI, Uvicorn |
| Validation | Pydantic |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migration | Alembic |
| Source-Code Analysis | Python AST |
| Statistical Estimation | Beta-binomial model |
| Machine Learning Research | Scikit-learn |
| Classical Optimization | Greedy, OR-Tools CP-SAT |
| Quantum Computing | Qiskit, Qiskit Aer |
| Data Processing | Pandas, NumPy |
| Testing | pytest, Vitest, Playwright |
| Code Quality | Ruff, ESLint, Prettier |
| CI/CD | GitHub Actions |
| Containerization | Docker, Docker Compose |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |

---

## Repository Structure

```text
Quant-CI/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       ├── collect-history.yml
│       └── verify-deployment.yml
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── continuous/
│   │   │   ├── analytics.py
│   │   │   ├── auth.py
│   │   │   ├── ingestion.py
│   │   │   ├── junit.py
│   │   │   ├── quality.py
│   │   │   ├── schemas.py
│   │   │   ├── selection.py
│   │   │   ├── statistics.py
│   │   │   └── tables.py
│   │   ├── core/
│   │   ├── history/
│   │   ├── intelligence/
│   │   ├── uploads/
│   │   ├── database.py
│   │   ├── deployment.py
│   │   ├── main.py
│   │   └── start.py
│   └── tests/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   └── App.jsx
│   ├── e2e/
│   ├── validation/
│   ├── package.json
│   └── vercel.json
│
├── integrations/
│   ├── github-actions/
│   │   └── quantci.yml
│   ├── python_collector/
│   │   ├── artifact_reader.py
│   │   ├── cli.py
│   │   ├── collector.py
│   │   └── github_client.py
│   └── quantci_ci/
│       ├── client.py
│       ├── code_scan.py
│       └── pytest_plugin.py
│
├── src/
├── data/
├── models/
├── experiments/
├── research/
├── results/
├── scripts/
├── tests/
│   └── test_code_scan.py
├── docs/
│
├── .env.example
├── .gitignore
├── compose.yaml
├── Dockerfile
├── render.yaml
├── requirements-runtime.txt
├── requirements.txt
└── README.md
```

The structure shows selected modules and is not an exhaustive repository tree.

---

## Installation

### Prerequisites

- Git.
- Python 3.14.10.
- Node.js 22.
- npm.
- PostgreSQL or Docker Desktop.
- PowerShell for the Windows commands below.

### 1. Clone the Repository

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git

cd Quant-CI
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

For the lightweight production environment:

```powershell
python -m pip install --upgrade pip

python -m pip install -r requirements-runtime.txt
```

For complete testing and quantum research:

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

For a fresh local database setup:

```powershell
.\scripts\setup_postgres.ps1
```

Skip credential initialization if an existing local database is already configured.

Start PostgreSQL:

```powershell
docker compose up -d --wait postgres
```

Alternatively, configure an existing PostgreSQL instance using `.env`.

```dotenv
QUANTCI_ENV=development
DATABASE_URL=postgresql+psycopg://quantci:YOUR_PASSWORD@127.0.0.1:55432/quantci
```

Replace the placeholder credentials with your actual local configuration.

Never commit `.env` or real credentials.

### 5. Apply Database Migrations

```powershell
python -m alembic upgrade head
```

### 6. Provision a Workspace Owner

```powershell
python -m backend.app.continuous.provision --name "My Workspace"
```

Store the generated owner credential securely.

### 7. Start the Backend

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Backend:

```text
http://127.0.0.1:8000
```

Development API documentation:

```text
http://127.0.0.1:8000/docs
```

### 8. Start the Frontend

Open another terminal from the repository root.

```powershell
cd frontend

npm ci

npm run dev
```

Frontend:

```text
http://127.0.0.1:5173
```

Repository workspace:

```text
http://127.0.0.1:5173/app/repositories
```

### 9. Run Code Intelligence

From the repository root:

```powershell
python -m integrations.quantci_ci.code_scan
```

The scanner generates:

```text
.quantci/code_findings.json
```

---

## GitHub Actions Integration

QuantCI provides a reusable GitHub Actions workflow template for Python repositories.

Workflow template:

```text
integrations/github-actions/quantci.yml
```

Copy the template into the target repository:

```text
.github/workflows/quantci.yml
```

Copy the `integrations/quantci_ci` package while preserving its import structure.

Adapt dependency installation, Python version, test paths and default branch configuration for the target repository.

### CI Architecture

```mermaid
flowchart LR

    A["Git Push or Pull Request"] --> B["GitHub Actions"]

    B --> C["Repository Checkout"]
    C --> D["Python Environment"]
    D --> E["Install Dependencies"]

    E --> F["Validate Scanner Tests"]
    F --> G["Source-Code Scan"]
    G --> H["QuantCI Safety Policy"]

    H --> I["pytest Discovery"]
    I --> J["Execution Decision"]
    J --> K["Test Execution"]

    K --> L["Sanitized JUnit XML"]
    G --> M["Code Findings JSON"]

    L --> N["Authorized Historical Ingestion"]
    L --> O["Workflow Artifacts"]
    M --> O

    O --> P["GitHub Actions Summary"]
```

### GitHub Secrets

Navigate to:

```text
Repository Settings
  -> Secrets and variables
  -> Actions
```

Configure:

| Secret | Description |
|---|---|
| QUANTCI_API_URL | Reachable QuantCI backend HTTPS origin |
| QUANTCI_API_TOKEN | Repository-scoped integration credential |
| QUANTCI_REPOSITORY_ID | Registered repository UUID |
| QUANTCI_GITHUB_TOKEN | Optional authorized historical collection token |

Owner credentials must not be used as CI integration secrets.

### Standard CI Execution

```powershell
python -m integrations.quantci_ci.client --require-ingestion -- tests backend/tests -q
```

### Local CI Execution

```powershell
$commit = git rev-parse HEAD

python -m integrations.quantci_ci.client --commit $commit -- tests backend/tests -q
```

### Selective Execution

After sufficient shadow-mode evidence and explicit repository configuration:

```powershell
python -m integrations.quantci_ci.client --require-ingestion --allow-selective -- tests backend/tests -q
```

The code scanner and existing readiness policies can still disable selective execution.

### Generated Reports

```text
.quantci/
├── report.xml
└── code_findings.json
```

Configure the workflow to retain only the intended report files.

Artifact upload must explicitly allow these files because `.quantci` is a hidden directory.

### Pull Request Security

Untrusted pull requests execute without QuantCI integration credentials.

The provided integration design avoids using `pull_request_target` to execute untrusted repository code with privileged credentials.

---

## API Reference

The primary authenticated repository API is rooted at:

```text
/api/v1/repositories
```

### Health and Readiness

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/health` | Application health |
| GET | `/api/v1/readiness` | Database and migration readiness |

### Repository Management

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/repositories` | List repositories |
| POST | `/api/v1/repositories` | Register repository |
| POST | `/api/v1/repositories/connect` | Connect repository metadata |
| GET | `/api/v1/repositories/{id}` | Repository details |
| PATCH | `/api/v1/repositories/{id}` | Update repository configuration |

### Historical Intelligence

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/repositories/{id}/reports` | Ingest JUnit report |
| GET | `/api/v1/repositories/{id}/tests` | Test inventory |
| GET | `/api/v1/repositories/{id}/runs` | Execution history |
| GET | `/api/v1/repositories/{id}/statistics` | Historical statistics |
| GET | `/api/v1/repositories/{id}/data-quality` | Data-quality analysis |
| GET | `/api/v1/repositories/{id}/analytics` | Shadow analytics |
| GET | `/api/v1/repositories/{id}/readiness` | Selection readiness |

### Historical Collection

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/repositories/{id}/collections` | Start historical collection |
| GET | `/api/v1/repositories/{id}/collections` | List collection jobs |
| GET | `/api/v1/repositories/{id}/collections/{job}` | Collection details |
| POST | `/api/v1/repositories/{id}/collections/{job}/cancel` | Cancel collection |
| POST | `/api/v1/repositories/{id}/collections/{job}/resume` | Resume collection |

### Optimization and Integration

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/repositories/{id}/optimize` | Generate recommendation |
| GET | `/api/v1/repositories/{id}/optimizations` | Recommendation history |
| PATCH | `/api/v1/repositories/{id}/tests/critical` | Configure critical tests |
| GET | `/api/v1/repositories/{id}/integrations` | List integration credentials |
| POST | `/api/v1/repositories/{id}/integrations` | Create integration credential |
| DELETE | `/api/v1/repositories/{id}/integrations/{credential_id}` | Revoke credential |
| GET | `/api/v1/repositories/{id}/workflow` | Download workflow template |

### Source Review

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/intelligence/github` | Review GitHub source |
| POST | `/api/v1/intelligence/source-file` | Review source input |
| POST | `/api/v1/intelligence/uploads/{upload_id}/review` | Review uploaded project |

### Manual Optimization

```text
POST /api/optimization/select
```

Example request:

```json
{
  "candidates": [
    {
      "test_id": "test_authentication",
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

This is illustrative input using manually supplied risk scores and durations.

The manual optimizer is separate from authenticated repository-specific selection.

---

## Testing and Validation

QuantCI includes automated tests for:

- Source-code scanning.
- Statistical estimation.
- Historical data ingestion.
- Repository ownership.
- Authentication and authorization.
- Database operations.
- Mandatory test protection.
- Execution budget feasibility.
- Shadow-mode evaluation.
- Real HTTP CI integration.
- API input validation.
- Quantum research.
- Frontend components.
- Browser workflows.
- Production startup.

### Recorded Scanner Validation

A local scanner validation session reported:

| Metric | Recorded Result |
|---|---:|
| Python files scanned | 254 |
| Scanner unit tests | 15 passed |
| High-severity pattern findings | 11 |
| Critical-severity findings | 0 |
| Scan completed | Yes |
| Full-suite fallback | Required |

These findings are heuristic detections, not confirmed vulnerabilities.

### Recorded Local Regression

| Metric | Recorded Result |
|---|---:|
| Passed tests | 786 |
| Skipped tests | 44 |
| Python version | 3.14.10 |

The recorded local run excluded some integration tests. Passing these tests does not independently establish that the latest PostgreSQL and GitHub-hosted workflows pass.

The dynamic CI badge at the top of this README reflects the workflow status reported by GitHub.

### Historical Verification Reports

- [Continuous Intelligence Verification](results/validation/continuous_verification.json)
- [Live Validation](docs/LIVE_VALIDATION.md)
- [Application Validation](docs/APP_VALIDATION.md)
- [Frontend Validation](frontend/validation/results.md)

### Run Scanner Tests

```powershell
python -m pytest tests/test_code_scan.py -v
```

### Run Python Regression Tests

```powershell
python -m pytest backend/tests tests -q
```

### Run PostgreSQL Integration Tests

```powershell
docker compose up -d --wait postgres

python -m pytest backend/tests tests --postgres -q
```

Use a dedicated development or test database. Never execute integration tests against a production database.

### Lint and Formatting

```powershell
python -m ruff check backend src tests scripts/validation integrations

python -m ruff format --check backend src tests scripts/validation integrations
```

### Frontend Validation

```powershell
cd frontend

npm ci

npm run lint

npm test

npm run format:check

npm run build
```

### Research and Test Metrics

Committed research results and verification reports describe their respective experimental runs rather than guaranteed behavior of every later revision.

---

## Security and Privacy

QuantCI incorporates several defensive engineering practices.

| Security Area | Implementation |
|---|---|
| Authentication | Bearer credentials |
| Credential storage | Hashed credential storage |
| Authorization | Repository-scoped access |
| Credential lifecycle | Expiration and revocation |
| Repository isolation | Ownership validation |
| Database operations | Parameterized ORM operations |
| Input validation | Pydantic schemas |
| XML parsing | Bounded and defensive parsing |
| Artifact processing | File-size and archive limits |
| Test reporting | Sanitized JUnit XML |
| Code scanning | AST-based source inspection |
| CI protection | Trusted-branch credential restrictions |
| Execution safety | Conservative full-suite fallback |

### Security Principles

- Never execute untrusted repository tests on the API server.
- Never commit owner credentials, API tokens or database passwords.
- Use HTTPS for remote integration requests.
- Restrict credentials to the minimum necessary permissions.
- Do not expose privileged integration credentials to untrusted pull requests.
- Review security findings before treating them as confirmed vulnerabilities.
- Do not place secrets in test identifiers or generated report metadata.
- Do not interpret a clean static scan as proof that source code is secure.

QuantCI currently requires further independent security testing, operational monitoring, rate limiting, backup automation and deployment hardening before enterprise-scale use.

---

## Deployment Architecture

QuantCI supports a Vercel frontend, Render backend and persistent PostgreSQL database.

```mermaid
flowchart TB

    DEV["Developer"]

    DEV -->|"Git Push"| GH["GitHub Repository"]

    GH --> ACTIONS["GitHub Actions CI"]
    GH --> VERCEL["Vercel Frontend Build"]

    ACTIONS --> CHECK{"Required Checks Passed?"}

    CHECK -->|No| STOP["Deployment Requires Correction"]
    CHECK -->|Yes| RENDER["Render Docker Deployment"]

    VERCEL --> WEB["React Web Application"]

    RENDER --> MIGRATION["Database Migration Validation"]
    MIGRATION --> API["FastAPI Application"]

    USER["User Browser"] --> WEB
    WEB -->|"HTTPS API Proxy"| API

    API --> DB[("Persistent PostgreSQL")]
    API <--> GITHUBAPI["GitHub REST API"]

    RUNNER["Authorized Repository CI Runner"] -->|"Recommendations and Reports"| API

    classDef cloud fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef storage fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
    classDef failure fill:#fee2e2,stroke:#dc2626,color:#7f1d1d

    class VERCEL,RENDER,WEB,API cloud
    class DB storage
    class STOP failure
```

The Render deployment gate depends on the hosting service being configured to deploy after successful CI checks.

### Configured Deployment Targets

| Component | URL |
|---|---|
| Frontend | https://quant-ci-tawny.vercel.app |
| Repository Workspace | https://quant-ci-tawny.vercel.app/app/repositories |
| Backend Health | https://quantci-api.onrender.com/api/v1/health |
| Backend Readiness | https://quantci-api.onrender.com/api/v1/readiness |

Deployment availability and revision freshness must be independently verified.

### Environment Configuration

| Variable | Purpose |
|---|---|
| QUANTCI_ENV | Application environment |
| DATABASE_URL | PostgreSQL connection |
| PORT | Backend server port |
| QUANTCI_CORS_ORIGINS | Allowed frontend origins |
| QUANTCI_MAX_UPLOAD_BYTES | General upload size limit |
| QUANTCI_MAX_CONCURRENT_JOBS | Analysis concurrency |
| QUANTCI_DB_POOL_SIZE | Database connection pool size |
| QUANTCI_DB_MAX_OVERFLOW | Additional database connections |
| QUANTCI_BUILD_REVISION | Deployment revision metadata |

### Production Verification

```powershell
$revision = git rev-parse HEAD

python -m scripts.validation.smoke_deployment --frontend-url https://quant-ci-tawny.vercel.app --api-url https://quantci-api.onrender.com --expected-revision $revision
```

For detailed deployment instructions:

[Deployment Documentation](docs/DEPLOYMENT.md)

---

## Real-World Applications

QuantCI is designed for organizations that operate automated software testing pipelines.

### Software Development

- Regression test selection.
- Faster developer feedback.
- Historical test monitoring.
- Explainable testing recommendations.

### DevOps and DevSecOps

- Intelligent CI/CD execution.
- Source-code security pattern detection.
- Conservative execution policies.
- Continuous testing analytics.

### Cloud Infrastructure

- Potential reduction in unnecessary runner consumption.
- Budget-aware test execution.
- Infrastructure efficiency evaluation.

### Banking and Fintech

- Developer-defined payment test protection.
- Authentication and transaction test prioritization.
- Security-sensitive source-code review.

### E-Commerce

- Checkout regression testing.
- Inventory and order workflow validation.
- Frequent software release optimization.

### AI and Machine Learning

- Data pipeline regression testing.
- Model-serving API validation.
- Expensive automated integration testing.

### Quantum Computing Research

- Combinatorial optimization.
- QUBO formulation.
- Quantum-classical hybrid algorithms.
- Classical and quantum benchmark evaluation.

Applications involving safety-critical or regulated software require independent validation and appropriate organizational controls.

---

## Limitations

QuantCI currently has the following limitations:

| Area | Limitation |
|---|---|
| Security scanning | Limited heuristic AST rules |
| Critical severity | Current scanner rules emit high or medium severity |
| Business logic | Cannot reliably determine business correctness |
| Data-flow analysis | No comprehensive interprocedural taint analysis |
| Language support | CI execution and new scanner primarily target Python |
| Test impact analysis | Automatic source-to-test mapping not fully integrated |
| Critical findings | Do not automatically identify affected mandatory tests |
| Cold start | Requires sufficient repository-specific history |
| Prediction | Historical estimator is not commit-conditioned ML |
| False positives | Some safe operations may be flagged |
| False negatives | Vulnerabilities may remain undetected |
| Scanner scope | Non-Python source files are not analyzed by the new scanner |
| CI integration | Untrusted pull requests lack privileged ingestion credentials |
| Runtime | Estimated sequential test time differs from actual CI wall-clock time |
| Quantum research | No demonstrated quantum advantage |
| Enterprise deployment | Requires further security and scalability validation |

High-severity findings currently trigger conservative full-suite execution, which may reduce the optimization benefit until findings are reviewed and the scanner is improved.

---

## Development Roadmap

```mermaid
flowchart LR

    A["Phase 1: Historical Intelligence"]
    B["Phase 2: Classical Optimization"]
    C["Phase 3: Continuous CI Integration"]
    D["Phase 4: Code Intelligence"]
    E["Phase 5: Dependency and Coverage Mapping"]
    F["Phase 6: Commit-Aware Prediction"]
    G["Phase 7: Enterprise Validation"]

    A --> B --> C --> D --> E --> F --> G

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef ongoing fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef future fill:#dbeafe,stroke:#2563eb,color:#1e3a8a

    class A,B,C implemented
    class D ongoing
    class E,F,G future
```

### Phase 1 — Core Intelligence

- [x] Historical test execution data.
- [x] Repository management.
- [x] Statistical failure estimation.
- [x] Duration estimation.
- [x] PostgreSQL persistence.

### Phase 2 — Optimization

- [x] Greedy test selection.
- [x] Budget constraints.
- [x] Mandatory test protection.
- [x] Classical optimization benchmarking.
- [x] Quantum optimization experiments.

### Phase 3 — Continuous Integration

- [x] GitHub Actions integration template.
- [x] pytest execution client.
- [x] JUnit report ingestion.
- [x] Shadow-mode evaluation.
- [x] Selective execution policies.
- [x] Historical collection.
- [x] Full-suite fallback.

### Phase 4 — Code Intelligence

- [x] Python AST scanner.
- [x] Security rule detection.
- [x] File and line-level findings.
- [x] Basic business criticality signals.
- [x] JSON security reports.
- [x] Client security-based full-suite fallback.
- [x] Scanner unit tests.
- [ ] Expanded vulnerability detection rules.
- [ ] False-positive reduction.
- [ ] Context-aware critical severity classification.
- [ ] Incremental Git diff scanning.
- [ ] Integrated code findings dashboard.

### Phase 5 — Source-to-Test Intelligence

- [ ] Source dependency graph.
- [ ] Function-level dependency tracking.
- [ ] Dynamic per-test code coverage.
- [ ] Automatic source-to-test mapping.
- [ ] Critical finding-to-test mapping.
- [ ] Business policy configuration.
- [ ] Automatic mandatory test recommendations.

### Phase 6 — Advanced AI

- [ ] Commit-aware failure prediction.
- [ ] Recency-weighted learning.
- [ ] Flaky test detection.
- [ ] Prediction calibration.
- [ ] Concept drift monitoring.
- [ ] Confidence-aware optimization.
- [ ] Active exploration policies.

### Phase 7 — Enterprise and Research

- [ ] Multi-language scanning.
- [ ] Java and JavaScript test adapters.
- [ ] Dependency vulnerability scanning.
- [ ] Secure pull request intelligence.
- [ ] GitHub App integration.
- [ ] Parallel test scheduling.
- [ ] Real CI infrastructure cost measurements.
- [ ] Independent external repository benchmarks.
- [ ] Enterprise security audits.
- [ ] Advanced quantum optimization experiments.

---

## Documentation

| Document | Description |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | System architecture |
| [Dataset](docs/DATASET.md) | Historical data information |
| [Methodology](docs/METHODOLOGY.md) | Research methodology |
| [Experiments](docs/EXPERIMENTS.md) | Experimental evaluation |
| [Continuous Intelligence](docs/CONTINUOUS_INTELLIGENCE_DELIVERY.md) | Live intelligence implementation |
| [Live Repository Intelligence](docs/LIVE_REPOSITORY_INTELLIGENCE.md) | Repository analysis |
| [Deployment](docs/DEPLOYMENT.md) | Production deployment |
| [PostgreSQL](docs/POSTGRESQL.md) | Database configuration |
| [Reproducibility](docs/REPRODUCIBILITY.md) | Research reproduction |
| [Limitations](docs/LIMITATIONS.md) | Known limitations |
| [User Guide](docs/USER_GUIDE.md) | Application usage |
| [Research](research/README.md) | Classical and quantum research |

---

## Troubleshooting

### Python Dependency Errors

```powershell
python --version

python -m pip install -r requirements.txt

python -m pip check
```

### PostgreSQL Connection Errors

```powershell
docker compose ps

docker compose up -d --wait postgres

python -m alembic upgrade head
```

Verify that `DATABASE_URL` matches the configured local database.

### Ruff Validation Errors

```powershell
python -m ruff check backend src tests scripts/validation integrations

python -m ruff format --check backend src tests scripts/validation integrations
```

Apply formatting and review any remaining linting errors before committing.

### Scanner Report Unavailable

Verify that Git is installed and the command is executed from inside the intended Git repository.

```powershell
git rev-parse --show-toplevel

python -m integrations.quantci_ci.code_scan
```

### Selective Execution Not Enabled

Review:

- Repository execution mode.
- Historical readiness.
- Mandatory test configuration.
- Execution budget feasibility.
- High-severity code findings.
- Scanner completeness.
- Periodic full-suite requirements.
- Explicit CI client selective opt-in.

Full-suite fallback is expected behavior when safety requirements are not met.

---

## Contributing

Contributions, improvements, bug reports and research discussions are welcome.

### Contribution Workflow

```powershell
git clone https://github.com/karthikkb0580-cmd/Quant-CI.git

cd Quant-CI

git checkout -b feature/your-feature
```

Implement the changes, add relevant tests and run validation.

```powershell
python -m ruff check backend src tests scripts/validation integrations

python -m pytest -q
```

Commit and push:

```powershell
git add .

git commit -m "feat: describe your improvement"

git push origin feature/your-feature
```

Open a pull request with a clear description, relevant tests and known limitations.

### Contribution Guidelines

- Preserve existing security and authorization policies.
- Do not weaken regression assertions to hide failures.
- Avoid introducing unnecessary paid dependencies.
- Keep production and research dependencies separated.
- Add automated tests for new functionality.
- Clearly distinguish verified results from experimental claims.
- Preserve conservative full-suite fallback.
- Do not commit sensitive data or credentials.

For licensing and redistribution permissions, consult the repository owner's published licensing terms.

---

## Author

<div align="center">

<img src="https://github.com/karthikkb0580-cmd.png" width="120" alt="Karthik K B GitHub profile">

### Karthik K B

**Artificial Intelligence and Machine Learning | Software Engineering | DevOps | Applied Quantum Computing**

[![GitHub](https://img.shields.io/badge/GitHub-karthikkb0580--cmd-181717?style=for-the-badge&logo=github)](https://github.com/karthikkb0580-cmd)

</div>

---

## Project Vision

QuantCI aims to evolve into a self-learning, risk-aware and explainable CI/CD intelligence platform that combines:

- Source-code intelligence.
- Security awareness.
- Historical test intelligence.
- Context-aware failure prediction.
- Dependency-based test selection.
- Computational resource optimization.
- Classical and quantum computing research.

The objective is not simply to execute fewer tests.

The objective is to improve the reliability and value obtained from every unit of testing time and computational resources.

---

<div align="center">

## QuantCI

### Analyze Intelligently. Optimize Responsibly. Release Confidently.

**Built for the future of intelligent software engineering.**

If you find this project useful, consider giving the repository a star.

[![Star Repository](https://img.shields.io/github/stars/karthikkb0580-cmd/Quant-CI?style=social)](https://github.com/karthikkb0580-cmd/Quant-CI/stargazers)

</div>
