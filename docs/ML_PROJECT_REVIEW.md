# ML project review

The Projects page accepts a public GitHub repository, ZIP, `.py`, or `.ipynb`. It follows import with a source review automatically. Reports remain available during workspace navigation and can be exported as JSON. Temporary uploads expire after one hour; refresh does not restore the in-memory report.

## What the report establishes

- Syntax errors detected by the server's Python parser, with file/cell and line.
- Review indicators for credential-like literals, unsafe execution/loading, `shell=True`, possible training-data evaluation, missing recognized evaluation/split/seed calls, and complex source.
- Imported constructor or checkpoint-loading patterns for supported scikit-learn, boosting, Transformers, sentence-transformer, and neural-network APIs.
- Family-level possible applications and suggested evaluation metrics. Neural-network components alone do not establish the final task.
- Discovered tests and an ordered sequence, including checks still needing implementation.
- Per-check estimates and an explicit time budget. Unknown durations remain unknown.

Credential literal values and notebook outputs are omitted. Uploaded code and model artifacts are never executed or deserialized. Model artifact files are inventoried only.

## Recommended sequence

1. Source and configuration: fix parse failures and review manifests.
2. Artifact and input safety: inspect provenance, loading, credentials, and input handling.
3. Data schema and split isolation: check shapes, labels, missing values, and group/time separation.
4. Preprocessing: verify train-only fitting and stable feature order.
5. Unit and inference smoke tests: validate small inputs and output contracts.
6. Tiny training and reproducibility: exercise a small seeded training run.
7. Held-out evaluation: choose task-appropriate metrics and compare with a baseline.
8. Integration and robustness: validate the complete interface and unusual inputs.
9. Performance: measure latency, memory, and throughput after correctness.

Each report entry includes the reason for its position, instructions, acceptance criteria, previous stage, discovery status, and duration status. Existing tests are classified by names; users must verify actual dependencies. The order aims to detect problems before expensive checks, but time savings are not measured from source.

## Budget rules

Enter available seconds and positive per-check estimates, then apply. Scheduling follows the ordered prefix and stops at the first missing or over-budget duration. Later checks are not promoted past that gap. Estimates use decimal arithmetic: `0.1 + 0.2` fits a `0.3` second budget. UI totals always describe the last applied values; unapplied edits are identified.

This budget is time, not financial cost. Hardware prices, compute usage, test outcomes, and runtime cannot be determined from source alone. For historical failure-risk-per-second selection, upload CI history and use the separate optimizer.

## API

| Endpoint                                               | Input                                                                  | Result                                   |
| ------------------------------------------------------ | ---------------------------------------------------------------------- | ---------------------------------------- |
| `POST /api/v1/intelligence/github`                     | JSON `url` for a public repository                                     | Upload ID and access token               |
| `POST /api/v1/uploads`                                 | Raw ZIP body                                                           | Upload ID and access token               |
| `POST /api/v1/intelligence/source-file`                | Raw Python/notebook body; `X-Filename` header                          | Upload ID and access token               |
| `POST /api/v1/intelligence/uploads/{upload_id}/review` | `X-Upload-Token`; JSON `budget_seconds`, `estimates` keyed by check ID | Complete source review and budgeted plan |

Single source files are limited to 2 MB. Source parsing is limited to 2 MB per file and 50 MB total; projects to 10,000 inventoried files; plans to 5,000 checks. ZIP uploads also apply the existing extraction, traversal, symlink, compression-ratio, and workspace quota limits. Review budget and individual duration estimates are bounded at 604,800 seconds; estimates must be positive and finite. Invalid identifiers, values, paths, and reserved device filenames are rejected.

## Coverage limits

ML behavior parsing covers Python and notebook code cells. Other languages receive inventory/test-file discovery, not equivalent ML analysis. Magic/shell cells, unsupported encodings, and oversized files are surfaced as skipped. Notebook imports carry between cells in document order, which may differ from actual execution order.

Detection is based on imported names and call patterns. It does not resolve every custom wrapper, alias reassignment, control-flow branch, configuration-generated model, dataset, or checkpoint. No recognized issue is not proof of safety. Dataset quality, actual accuracy, calibration, licensing, dependency vulnerabilities, deployment suitability, real outcomes, and runtimes require additional evidence.

## Design and verification

The design uses cream (`#fbf8f3`), navy (`#202641`), and violet (`#5f4f9c`), with neutral surfaces and tinted accents. It shares a palette direction with Cosmos while using a distinct source-review layout, numbered test rows, and restrained rectangular panels. DM Sans and Space Grotesk are bundled locally. Motion uses short GSAP entrances with reduced-motion support; evidence counts remain static.

UI UX Designer and Taste Skill informed hierarchy, spacing, readable product UI, and responsive checks. The requested palette takes precedence over Taste Skill's default color restrictions. Superpowers' verification-before-completion guidance informed fresh regression checks. DevMotion's motion guidance informed stagger and restraint. No native Scribe scene was generated because its editor tools were unavailable; the website motion is implemented directly in React/GSAP.

Regression coverage includes known model aliases and checkpoint calls, notebook cell imports, credential redaction, no execution, syntax failures, unsupported languages, real ZIP discovery, GitHub fixtures, token/expiry validation, invalid names/sizes/budgets, and exact fractional budget arithmetic. Browser tests exercise source/ZIP/notebook uploads, findings, recommendations, keyboard tabs, budgets, report export, session navigation, and responsive accessibility. A separate live import of `scikit-learn-contrib/project-template` reviewed 42 files and produced 14 ordered checks without executing repository code.
