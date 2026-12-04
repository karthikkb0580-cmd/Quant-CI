# QuantCI frontend delivery

Updated 4 December 2026. This frontend phase follows the completed live-repository implementation. The final layout incorporates the subsequent request for a real 3D centerpiece and a simpler landing page.

## Experience

The landing page now contains three compact sections: the 3D hero, a three-step workflow, and a repository connection action. The hero uses one short supporting sentence. Navigation and footer are reduced to essential links. Repeated headings, section labels, explanatory blocks, the public code sample, feature grids, research commentary, and the separate closing section were removed at the user's request for minimalism. Setup and research documentation remain linked; all operational functionality remains in the workspace.

The processor is actual Three.js geometry: three circuit-board layers, physical pins, a raised processor, an illuminated Q mark, orbital rings, and a small number of particles. Scroll position drives rotation, layer separation, circuit brightness, and a scan effect. It is an illustration, never operational repository data.

The workspace uses a restrained monochrome interface with a collapsible sidebar, mobile dialog navigation, repository selection, breadcrumbs, dark/light themes, status feedback, and confirmation dialogs. Supported views include repositories, overview, historical collection, observed history, recommendations, readiness, shadow evaluation, integration, execution settings, source review, and the manual optimizer. Existing source-upload, notebook, ZIP, GitHub inspection, CSV import, and optimization flows remain connected to their original endpoints.

There are no seeded operational metrics or research-result tables in the application. Unavailable measurements remain explicitly unavailable. The CSV download is a blank schema template. Credentials stay in memory; only the theme preference is persisted locally.

## Motion and accessibility

- The 3D engine is dynamically imported only by the landing page. The workspace does not fetch Three.js, GSAP, or landing visual bundles on direct entry.
- One WebGL scene runs at a time. Pixel ratio is capped at 1 on small screens and 1.5 on larger screens. Rendering pauses offscreen and when the document is hidden.
- Reduced-motion mode renders a static 3D frame. Devices without WebGL receive an SVG fallback. Geometry, materials, renderer, animation frames, observers, and listeners are disposed on navigation.
- GSAP provides short hero text reveals and restrained section/product transitions. Scrolling is native, without a pinned section.
- Themes follow the system until explicitly changed. Forms have labels, error/status announcements, keyboard controls, visible focus, and accessible dialogs.

The renderer lifecycle follows the official [Three.js cleanup](https://threejs.org/manual/pages/cleanup.html) and [rendering-on-demand](https://threejs.org/manual/pages/rendering-on-demand.html) guidance.

## Dependencies

New dependencies are `three` 0.187.0 for the real 3D object, `@fontsource-variable/inter` 5.3.0 for interface text, and `@fontsource-variable/jetbrains-mono` 5.3.0 for technical text. Existing React, Vite, GSAP, Space Grotesk, and Lucide dependencies are retained. Fonts are served locally.

## Run locally

From the repository root, start the backend with its existing configured PostgreSQL environment:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd E:\QuantCI\frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. The existing development proxy forwards `/api` to the backend on port 8000. Configure/provision the backend as documented in the repository README; frontend changes do not introduce a new authentication system.

## Build and verify

```powershell
cd E:\QuantCI\frontend
npm run build
npm run lint
npm run format:check
npm test
node validation/check-protected.mjs
```

For a production frontend preview, run `npm run preview`. For full browser integration verification, start the existing isolated browser-preview helper with a test PostgreSQL database, then run:

```powershell
$env:QUANTCI_TEST_URL='http://127.0.0.1:8010'
$env:QUANTCI_BROWSER_SESSION='E:\QuantCI\.validation\browser-session.json'
npm run test:e2e
```

The production output remains `frontend/dist`; no deployment or backend configuration changes are required by this redesign.

## Scope verification and limitations

`validation/protected-files.json` records hashes taken after the live-repository phase and before frontend work. `validation/check-protected.mjs` verifies all 630 non-frontend files and checks for newly introduced files outside the frontend. This covers backend source, database migrations, CI workflows, research assets, and documentation. All remain unchanged during the frontend phase.

The deferred 3D engine bundle is approximately 536 kB minified / 134 kB gzip. Vite reports its advisory 500 kB chunk warning. It is excluded from direct workspace loads. No Lighthouse score, hardware frame-rate guarantee, production deployment, or quantum advantage is claimed.

Live GitHub artifact availability and authentication still depend on the connected repository. The earlier public smoke collection found workflow runs and artifacts but no usable JUnit observations. Browser repository tests explicitly mock GitHub discovery and the collection trigger; they exercise real local persistence, recommendations, policy, and credential endpoints afterward. They do not establish a successful authenticated public artifact backfill.

See `validation/changed-files.txt` for the frontend file inventory and `validation/results.md` for the final measured checks. First-phase backend validation is recorded separately in `../docs/LIVE_VALIDATION.md`.
