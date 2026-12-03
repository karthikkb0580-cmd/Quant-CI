import { Link, useNavigate } from "react-router-dom";
import { Database, GitBranch, SlidersHorizontal } from "lucide-react";
import { evaluation, recordCount, repositories } from "../data/evaluation";

export default function Dashboard({ optimizer }) {
  const navigate = useNavigate();
  function openHistory(repository) {
    optimizer.loadHistory(repository);
    navigate("/app/optimize");
  }
  return (
    <div className="workspace-content">
      <header className="page-heading">
        <p className="eyebrow">YOUR CI, IN FOCUS</p>
        <h1>Make the next run count.</h1>
        <p>
          Review an ML project from source, then use an ordered plan or your CI
          history to decide what runs next.
        </p>
      </header>
      <section className="dashboard-intro" aria-labelledby="start-heading">
        <div>
          <SlidersHorizontal size={26} aria-hidden="true" />
          <h2 id="start-heading">
            Understand your project before the next run.
          </h2>
          <p>
            Upload a repository or file to find source errors, model indicators,
            safety concerns, and a practical test sequence.
          </p>
          <Link className="button primary" to="/app/projects">
            Analyze project
          </Link>
          <Link className="button secondary" to="/app/optimize">
            Open optimizer
          </Link>
        </div>
        <div className="dashboard-records">
          <Database size={28} aria-hidden="true" />
          <strong>{recordCount.toLocaleString("en-US")}</strong>
          <span>historical execution records</span>
          <small>ActiveMQ + HBase evaluation dataset</small>
        </div>
      </section>
      <section aria-labelledby="history-heading">
        <div className="section-heading">
          <div>
            <p className="eyebrow">EXISTING DATA</p>
            <h2 id="history-heading">Explore a historical repository.</h2>
          </div>
          <span>Training-partition scores only</span>
        </div>
        <div className="repository-grid">
          {repositories.map((repository) => (
            <article className="panel repository-card" key={repository.id}>
              <GitBranch size={22} aria-hidden="true" />
              <h3>{repository.name}</h3>
              <p>
                {repository.records.toLocaleString("en-US")} execution records
                in the full dataset.
              </p>
              <button
                className="button secondary"
                disabled={Boolean(optimizer.busy)}
                onClick={() => openHistory(repository.id)}
              >
                Use {repository.name} history
              </button>
            </article>
          ))}
        </div>
      </section>
      <section
        className="dashboard-evidence"
        aria-labelledby="evidence-heading"
      >
        <div>
          <p className="eyebrow">HISTORICAL EVALUATION</p>
          <h2 id="evidence-heading">An observed trade-off.</h2>
          <p>
            Held-out results across ActiveMQ and HBase. These are not guarantees
            for another repository.
          </p>
        </div>
        <div className="compact-evidence">
          {evaluation.map((row) => (
            <div key={row.budget}>
              <strong>
                {row.caught}
                <span>/{row.total}</span>
              </strong>
              <p>failures caught at a {row.budget}% budget</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
