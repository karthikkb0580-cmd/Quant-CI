# Frontend verification results

Verified 4 December 2026 after the simplified landing page and Three.js processor changes.

## Minimalism revision

The subsequent copy/layout revision reduces the landing page to three compact sections. Production build, lint, formatting, and protected-file verification passed. Ten of eleven targeted browser checks passed initially; the animation test assumed the previous longer page. After giving that check a shorter viewport so the scene actually leaves the screen, it passed along with a repeated 320-pixel layout check. All eleven relevant scenarios are verified. Workspace/API behavior and the 3D engine were unchanged. The full-suite results below are from the preceding revision, not a newly repeated full regression.

## Prior full regression

| Check | Actual result |
|---|---|
| `npm run build` | Passed; production assets generated |
| `npm test` | 28 tests passed across 6 files |
| `npm run lint` | Passed with zero lint warnings |
| `npm run format:check` | Passed |
| `npm run test:e2e` against isolated API/PostgreSQL preview | 23 passed in 58.4 seconds; no skips |
| `node validation/check-protected.mjs` | All 630 protected non-frontend files unchanged; no added non-frontend source files |
| `git diff --check` | Passed |
| npm dependency installation audit | 0 vulnerabilities reported |

Browser coverage includes 320, 768, 1024, and 1440-pixel layouts; horizontal overflow; axe accessibility; dark/light themes; persisted theme choice; keyboard menu/dialog controls; native clipboard behavior; workflow stage controls; actual WebGL rendering; scroll-driven 3D changes; offscreen pausing; reduced motion; WebGL-unavailable fallback; animation cleanup after navigation; and absence of landing animation bundles on direct workspace entry.

Operational regressions cover source ZIP/notebook/Python uploads, findings and budget state retention across mobile navigation, safe report export, CSV project boundaries, precise fractional optimization budgets, stale-result clearing, malformed inputs, direct-route reloads, owner authentication, repository registration, readiness, shadow empty states, recommendation generation, workflow download, scoped credential creation/revocation, and execution policy updates.

Repository registration tests explicitly mock GitHub discovery and collection triggering. The subsequent repository APIs use the isolated real PostgreSQL-backed service. This is not a claim of authenticated live GitHub artifact ingestion.

Reviewed screenshots include the dark and light 3D hero, the scrolled processor, the full mobile landing page, and workspace onboarding. Generated screenshots and Playwright traces remain under `frontend/test-results` and `frontend/playwright-report`.

After the minimalism revision, the landing JavaScript chunk is about 5.9 kB minified / 2.2 kB gzip, and landing CSS is about 7.7 kB / 2.3 kB gzip. The deferred Three.js engine is about 536 kB / 134 kB gzip and triggers Vite's advisory large-chunk warning. Workspace entry does not request that chunk. No Lighthouse score or hardware frame-rate measurement was fabricated.

Earlier browser attempts exposed low-contrast details, an inaccessible loading landmark, and outdated navigation selectors. Those issues were corrected before this final passing run. An unavailable local preview/database was restarted; failures during that outage are not counted as successful checks.

No push or deployment was performed by the agent. Earlier backend, migration, security, and Docker validation is recorded in `../../docs/LIVE_VALIDATION.md` and predates this frontend-only phase.
