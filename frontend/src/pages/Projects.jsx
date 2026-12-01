import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { FileSpreadsheet, Github } from "lucide-react";
import { requestJson } from "../lib/api";
import "./projects.css";

const columns =
  "project,run_id,timestamp,commit_sha,changed_files_text,test_id,failed,duration_seconds";
const example = `${columns}\nmy-project,build-1,2026-01-01T00:00:00Z,abcdef1,src/app.py,test_login,1,0.05\nmy-project,build-1,2026-01-01T00:00:00Z,abcdef1,src/app.py,test_home,0,0.1\n`;

export default function Projects({ optimizer }) {
  const [url, setUrl] = useState("");
  const [file, setFile] = useState(null);
  const [github, setGithub] = useState(null);
  const [preview, setPreview] = useState(null);
  const [projectIndex, setProjectIndex] = useState(0);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const pending = useRef(null);
  const navigate = useNavigate();
  useEffect(
    () => () => {
      pending.current?.abort();
      pending.current = null;
    },
    [],
  );

  async function run(kind, task, apply) {
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(kind);
    setError("");
    try {
      const data = await task(controller.signal);
      if (pending.current === controller) apply(data);
    } catch (failure) {
      if (pending.current === controller && !controller.signal.aborted)
        setError(failure.message);
    } finally {
      if (pending.current === controller) {
        pending.current = null;
        setBusy("");
      }
    }
  }

  async function importGithub(event) {
    event.preventDefault();
    setGithub(null);
    await run(
      "github",
      (signal) =>
        requestJson("/api/v1/intelligence/github", {
          method: "POST",
          signal,
          timeout: 195000,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: url.trim() }),
        }),
      (data) => setGithub(data.analysis),
    );
  }

  async function previewCsv(event) {
    event.preventDefault();
    setPreview(null);
    if (!file || !file.name.toLowerCase().endsWith(".csv")) {
      setError("Choose a CSV file to continue.");
      return;
    }
    if (file.size > 10000000) {
      setError("CSV files must be 10 MB or smaller.");
      return;
    }
    await run(
      "csv",
      (signal) =>
        requestJson("/api/v1/history/preview-csv", {
          method: "POST",
          signal,
          headers: { "Content-Type": "text/csv" },
          body: file,
        }),
      (data) => {
        setPreview(data);
        setProjectIndex(0);
      },
    );
  }

  function useProject() {
    optimizer.loadCsv(preview.projects[projectIndex]);
    navigate("/app/optimize");
  }

  return (
    <div className="workspace-content">
      <header className="page-heading">
        <p className="eyebrow">MY PROJECTS</p>
        <h1>Bring your own test context.</h1>
        <p>
          Inspect a public GitHub repository or turn CI execution history into a
          candidate list for optimization.
        </p>
      </header>
      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}
      <div className="project-grid">
        <section
          className="panel import-panel"
          aria-labelledby="github-heading"
          aria-busy={busy === "github"}
        >
          <Github size={26} aria-hidden="true" />
          <h2 id="github-heading">Inspect a repository</h2>
          <p>
            Detect languages, frameworks, and test files in a public GitHub
            repository. Repository code is never executed.
          </p>
          <form onSubmit={importGithub}>
            <label htmlFor="github-url">Public GitHub URL</label>
            <input
              id="github-url"
              type="url"
              required
              maxLength={300}
              placeholder="https://github.com/owner/repository"
              value={url}
              disabled={Boolean(busy)}
              onChange={(event) => {
                setUrl(event.target.value);
                setGithub(null);
                setError("");
              }}
            />
            <button
              className="button primary"
              disabled={Boolean(busy)}
              type="submit"
            >
              {busy === "github"
                ? "Inspecting repository…"
                : "Inspect repository"}
            </button>
          </form>
          <p className="fine-print">
            Analysis can take up to three minutes. The temporary repository copy
            expires after one hour.
          </p>
          <div aria-live="polite">
            {github && (
              <div className="import-result">
                <h3>Repository analysis</h3>
                <dl className="analysis-counts">
                  <div>
                    <dt>Files</dt>
                    <dd>{github.total_files}</dd>
                  </div>
                  <div>
                    <dt>Source files</dt>
                    <dd>{github.source_files}</dd>
                  </div>
                  <div>
                    <dt>Test files</dt>
                    <dd>{github.test_files}</dd>
                  </div>
                </dl>
                <p>
                  <strong>Languages:</strong>{" "}
                  {Object.keys(github.languages || {}).join(", ") ||
                    "None detected"}
                </p>
                <p>
                  <strong>Frameworks:</strong>{" "}
                  {(github.frameworks || []).join(", ") || "None detected"}
                </p>
                <p className="fine-print">
                  Source inspection does not produce failure risk or timing
                  estimates. Upload execution history to optimize your tests.
                </p>
              </div>
            )}
          </div>
        </section>
        <section
          className="panel import-panel"
          aria-labelledby="csv-heading"
          aria-busy={busy === "csv"}
        >
          <FileSpreadsheet size={26} aria-hidden="true" />
          <h2 id="csv-heading">Use CI history</h2>
          <p>
            Upload execution records to estimate each test’s failure risk and
            duration. Choose one project from the file.
          </p>
          <form onSubmit={previewCsv}>
            <label htmlFor="history-file">History CSV</label>
            <input
              id="history-file"
              type="file"
              accept=".csv,text/csv"
              required
              disabled={Boolean(busy)}
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setPreview(null);
                setError("");
              }}
              aria-describedby="csv-help"
            />
            <p id="csv-help" className="fine-print">
              UTF-8 CSV, up to 10 MB and 50,000 rows. Used for this session; not
              saved to the database.
            </p>
            <button
              className="button primary"
              disabled={Boolean(busy) || !file}
              type="submit"
            >
              {busy === "csv" ? "Reading history…" : "Preview history"}
            </button>
          </form>
          <details className="csv-format">
            <summary>CSV format and example</summary>
            <p>Required columns:</p>
            <code>{columns}</code>
            <p>
              Use a timezone-aware timestamp, a hexadecimal commit SHA (7–64
              characters), and 0 or 1 for failed. Duration is in seconds. Each
              project, run, and test combination must be unique.
            </p>
            <a
              className="text-link"
              download="quantci-history-example.csv"
              href={`data:text/csv;charset=utf-8,${encodeURIComponent(example)}`}
            >
              Download example CSV
            </a>
          </details>
          <div aria-live="polite">
            {preview && (
              <div className="import-result">
                <h3>History ready</h3>
                <p>
                  {preview.execution_count.toLocaleString()} execution records
                  across {preview.projects.length} project
                  {preview.projects.length === 1 ? "" : "s"}.
                </p>
                <label htmlFor="csv-project">Project to optimize</label>
                <select
                  id="csv-project"
                  value={projectIndex}
                  onChange={(event) =>
                    setProjectIndex(Number(event.target.value))
                  }
                >
                  {preview.projects.map((project, index) => (
                    <option value={index} key={project.name}>
                      {project.name} ({project.candidates.length} tests)
                    </option>
                  ))}
                </select>
                <p className="fine-print">
                  Risk uses smoothed historical failure frequency. Duration uses
                  the test’s positive-duration mean, falling back to the project
                  median.
                </p>
                <button className="button secondary" onClick={useProject}>
                  Use project in optimizer
                </button>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
