# Application, accuracy, and code review

Fresh local verification completed December 1, 2026. Changes remain uncommitted.

## App tests

| Check | Result |
| --- | --- |
| Python backend and research suite, including PostgreSQL | 701 passed, zero skips; 21.69 seconds |
| Frontend unit suite | 20 passed across three files |
| Browser workflows | 11 passed; 30.9 seconds |
| Python lint | Passed |
| Python formatting | 189 files passed |
| Frontend lint and formatting | Passed, zero lint warnings |
| Production frontend build | Passed |
| Alembic schema comparison | No pending changes |
| Python dependency consistency | No broken requirements |
| Git whitespace check | Passed |

Browser coverage includes accessibility audits, 320/768/1024/1440-pixel layouts, reduced motion, landing-page interaction, manual and historical optimization, CSV project separation, invalid GitHub URLs, direct page reloads, and JSON 404s. The landing workflow checks browser console warnings and errors. This is automated accessibility coverage, not a complete manual assistive-technology audit.

## Independent accuracy verification

`scripts/validation/verify_results.py` reads the SQLite source in read-only mode and calculates scores and durations independently. Its reference selector uses rational arithmetic and does not call the production optimizer. It compares exact selected IDs, counts, returned duration, budget use, and feasibility for 200 deterministic generated manual API requests and six historical API requests.

Historical risk scores and execution counts matched independently aggregated training records for 50 discovered tests from each repository. Duration means matched to relative tolerance `1e-12`, allowing normal differences in database floating-point aggregation. Discovery ties may have different alphabetical order under PostgreSQL and SQLite collations; the verifier checks execution-count order, candidate membership, and each candidate's values.

All training, validation, and test commit sets were disjoint. The checksum migration verifier separately compared every stored row and both import-provenance records between PostgreSQL and SQLite:

| Repository | Verified execution records |
| --- | ---: |
| ActiveMQ | 159,402 |
| HBase | 547,289 |
| Total | 706,691 |

The published held-out failure counts were independently reproduced from 59 ActiveMQ and 82 HBase execution groups:

| Estimated time budget | ActiveMQ | HBase | Combined | Failure recall |
| --- | ---: | ---: | ---: | ---: |
| 10% | 36/48 | 10/25 | 46/73 | 63.0% |
| 25% | 44/48 | 14/25 | 58/73 | 79.5% |
| 100% | 48/48 | 25/25 | 73/73 | 100.0% |

The report's duration-source metadata was incorrect: it said `10s_fallback`. Both the evaluation code and report now correctly say `training_only_mean_or_training_median_fallback`. The published failure counts were already correct and were not changed.

For the current 50-test lists, the API returned these independently verified selections:

| Repository | Budget | Available seconds | Selected tests | Estimated selected seconds |
| --- | ---: | ---: | ---: | ---: |
| ActiveMQ | 10% | 18.783729 | 28 | 18.061771 |
| ActiveMQ | 25% | 46.959323 | 42 | 42.538896 |
| ActiveMQ | 100% | 187.837290 | 50 | 187.837290 |
| HBase | 10% | 8.088537 | 27 | 7.302094 |
| HBase | 25% | 20.221342 | 34 | 19.427998 |
| HBase | 100% | 80.885369 | 50 | 80.885369 |

Numbers in this table are rounded for reading; checks use the full API values. These are current candidate-list selections, distinct from the held-out evaluation above.

The new browser accuracy test uses risks `0.9, 0.8, 0.5` and durations `2, 3, 5` seconds. At a 50% budget, the expected selection is the first two tests: 5 seconds from a 10-second suite, 100% budget use, and 50% estimated savings. Both API values and displayed UI values matched.

## Code and organization

- Moved the project route from `components/MyProjects.jsx` to `pages/Projects.jsx`, with its stylesheet alongside it. Reusable components remain under `components`.
- Renamed the production selection module from `history/test_optimizer.py` to `history/optimizer.py` and updated all code references.
- Extracted CSV parsing and aggregation into `history/preview.py`. The API module now handles transport limits, status codes, and errors.
- Removed a shadowed variable name in CSV candidate construction.
- Applied Ruff formatting consistently across backend and research code and tests, and Prettier across frontend code and browser tests.
- Added `.editorconfig`, a frontend formatting command, and CI formatting checks.
- Updated the architecture guide and added `CONTRIBUTING.md` with file responsibilities and repeatable commands.
- Moved the obsolete root-level `main_for_review.txt` into ignored `.validation`, preserving its contents. Archived backend backups remain explicitly excluded from runtime checks.

Most Python changes in this pass are formatting. The module moves preserve behavior. Review functional moves separately from the broad formatting diff.

## Limits of the conclusion

The tested calculations and recorded evidence are consistent. Greedy selection is a heuristic; it does not guarantee the globally optimal subset. Risk scores are smoothed historical estimates, not verified probabilities for future failures. Estimated runtimes are not measured CI wall-clock performance.

The research evaluation includes observed held-out candidate groups and applies a prior and training-median duration to unseen tests. The live historical API restricts candidates to known training-history IDs. The historical recall figures therefore describe that research protocol, not a promise for arbitrary new projects.

Persistent project registration, listing, deletion, and database-linked imports remain unfinished. CSV previews last only for the current session. GitHub success behavior is covered by backend fixtures; this pass did not clone a live external repository. CI configuration was updated but not pushed or executed remotely.

## Evidence and reproduction

- `.validation/recheck-tests.xml`: final Python test report.
- `.validation/accuracy-report.json`: independent numeric checks.
- `frontend/playwright-report/index.html`: browser results and artifacts.
- `.validation/landing-desktop.png`, `.validation/landing-mobile.png`: browser captures.
- [App validation](APP_VALIDATION.md): PowerShell commands.
- [Contribution guide](../CONTRIBUTING.md): layout and formatting conventions.

Local reports under `.validation` and the Playwright output directory are ignored by Git.
