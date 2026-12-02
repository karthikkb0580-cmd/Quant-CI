import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  Check,
  Database,
  GitBranch,
  SlidersHorizontal,
  Terminal,
  Timer,
  Zap,
} from "lucide-react";
import Brand from "../components/Brand";
import EvaluationDemo from "../components/EvaluationDemo";
import { evaluation, recordCount } from "../data/evaluation";
import useScrollMotion from "../hooks/useScrollMotion";
import "./landing.css";

const steps = [
  {
    title: "Start with what actually happened.",
    label: "Execution history",
    icon: Database,
    text: "Use historical test outcomes and durations. Keep training history separate from the data used to evaluate the selection.",
    code: [
      "source: historical CI outcomes",
      "repositories: ActiveMQ, HBase",
      "records: 706,691",
    ],
  },
  {
    title: "Turn history into a risk estimate.",
    label: "Failure estimates",
    icon: GitBranch,
    text: "Estimate each test’s failure probability from its previous outcomes. Smoothing gives sparse histories a conservative starting point.",
    code: [
      "failures + smoothing",
      "────────────────────",
      "executions + 2 × smoothing",
    ],
  },
  {
    title: "Give the run a time budget.",
    label: "Budget constraint",
    icon: Timer,
    text: "Choose how much estimated execution time you can spend. Quant Ci ranks tests by risk per second and selects the ones that fit.",
    code: [
      "priority = risk / estimated seconds",
      "selected duration ≤ time budget",
      "method: greedy selection",
    ],
  },
  {
    title: "Inspect the choice before you run.",
    label: "Test selection",
    icon: Check,
    text: "See the selected tests, estimated runtime, and budget use. You stay in control of execution and decide what belongs in your CI pipeline.",
    code: [
      "selected tests: inspectable",
      "runtime: estimated",
      "test execution: your CI pipeline",
    ],
  },
];

export default function Landing() {
  const root = useRef(null);
  const [step, setStep] = useState(0);
  useScrollMotion(root, setStep);
  const ActiveIcon = steps[step].icon;
  return (
    <div className="landing" ref={root}>
      <header className="landing-header">
        <div className="site-container nav-inner">
          <Brand />
          <nav aria-label="Main navigation">
            <a href="#how-it-works">How it works</a>
            <a href="#evaluation">Evaluation</a>
            <Link className="button nav-cta" to="/app">
              Open workspace
            </Link>
          </nav>
        </div>
      </header>
      <main id="main-content" tabIndex={-1}>
        <section className="hero site-container" aria-labelledby="hero-title">
          <div className="hero-copy">
            <p className="eyebrow">
              <span className="tiny-rule" /> ML PROJECT REVIEW & TEST PLANNING
            </p>
            <h1 id="hero-title">
              Less waiting.
              <br />
              More <em>signal.</em>
            </h1>
            <p className="hero-description">
              Turn your repository into a review you can act on. Find source
              errors, understand model risks, and decide what to test
              first—within the time you have.
            </p>
            <div className="hero-actions">
              <Link className="button primary" to="/app/projects">
                Analyze your project
              </Link>
              <a className="button secondary" href="#demo">
                Explore the results
              </a>
            </div>
            <div className="hero-note">
              <Check size={15} aria-hidden="true" />
              <span>
                GitHub, ZIP, Python, or notebook. Your code is never executed.
              </span>
            </div>
          </div>
          <div className="hero-art" aria-label="Project review workflow">
            <div className="review-preview">
              <div className="preview-top">
                <Terminal size={18} aria-hidden="true" />
                <span>Quant Ci / project review</span>
                <span className="preview-dot" />
              </div>
              <div className="preview-source">
                <span className="mono">YOUR INPUT</span>
                <strong>Repository → review</strong>
                <p>Source evidence. A practical test order.</p>
              </div>
              <div className="preview-stages">
                {[
                  [
                    "01",
                    "Inspect the source",
                    "Errors, unsafe loading, missing checks",
                  ],
                  [
                    "02",
                    "Understand the model",
                    "Detected families and possible applications",
                  ],
                  [
                    "03",
                    "Plan the next run",
                    "Ordered checks and an explicit time budget",
                  ],
                ].map(([number, title, detail]) => (
                  <div className="preview-stage" key={number}>
                    <span>{number}</span>
                    <div>
                      <strong>{title}</strong>
                      <p>{detail}</p>
                    </div>
                  </div>
                ))}
              </div>
              <Link className="preview-action" to="/app/projects">
                Start with your project <span aria-hidden="true">↗</span>
              </Link>
            </div>
          </div>
        </section>
        <div className="dataset-band">
          <div className="site-container dataset-inner">
            <p>
              Built on execution history.
              <br />
              <strong>Measured on held-out data.</strong>
            </p>
            <div>
              <strong>
                <span className="sr-only">
                  {recordCount.toLocaleString("en-US")}
                </span>
                <span aria-hidden="true" data-counter={recordCount}>
                  {recordCount.toLocaleString("en-US")}
                </span>
              </strong>
              <span>historical records</span>
            </div>
            <div>
              <strong>
                ActiveMQ <span className="plus-sign">+</span> HBase
              </strong>
              <span>evaluation repositories</span>
            </div>
            <div>
              <strong>Risk / second</strong>
              <span>the selection principle</span>
            </div>
          </div>
        </div>
        <section
          className="site-container problem-section"
          aria-labelledby="problem-title"
        >
          <div data-reveal>
            <p className="eyebrow">THE CI BOTTLENECK</p>
            <h2 id="problem-title">
              Every test takes time.
              <br />
              Not every test carries
              <br />
              <span className="muted-heading">the same risk.</span>
            </h2>
          </div>
          <div className="problem-copy" data-reveal>
            <p>
              A growing test suite can stretch the feedback loop between a code
              change and an actionable result.
            </p>
            <p>
              When a full run doesn’t fit your time budget, the order matters.
              Quant Ci gives you a way to choose that order using historical
              failure probability and estimated duration.
            </p>
            <div className="budget-illustration">
              <div>
                <span>Full candidate suite</span>
                <span>100%</span>
              </div>
              <div className="illustration-track full">
                <span />
              </div>
              <div>
                <span>Your selected budget</span>
                <span>10%</span>
              </div>
              <div className="illustration-track partial">
                <span />
              </div>
              <small>
                Illustration of a budget constraint, not a runtime guarantee.
              </small>
            </div>
          </div>
        </section>
        <section
          id="how-it-works"
          className="process-section"
          aria-labelledby="process-title"
        >
          <div className="site-container">
            <div className="section-intro" data-reveal>
              <p className="eyebrow">FROM HISTORY TO A TEST PLAN</p>
              <h2 id="process-title">
                A clear path to
                <br />a more useful run.
              </h2>
            </div>
            <div className="process-layout">
              <div className="process-visual">
                <div className="process-diagram">
                  <div className="process-diagram-top">
                    <span className="mono">SELECTION PIPELINE</span>
                    <Zap size={17} aria-hidden="true" />
                  </div>
                  <div className="process-icon">
                    <ActiveIcon size={38} aria-hidden="true" />
                  </div>
                  <h3>{steps[step].label}</h3>
                  <div className="process-code" aria-hidden="true">
                    {steps[step].code.map((line) => (
                      <div key={line}>{line}</div>
                    ))}
                  </div>
                  <div className="process-progress" aria-hidden="true">
                    {steps.map((item, index) => (
                      <span
                        key={item.label}
                        className={index <= step ? "complete" : ""}
                      />
                    ))}
                  </div>
                </div>
                <p className="process-caption">
                  A historical baseline and a greedy selector.
                  <br />
                  No hidden execution. No unexplained score.
                </p>
              </div>
              <div className="process-steps">
                {steps.map((item, index) => (
                  <article
                    className={`process-step ${index === step ? "current" : ""}`}
                    key={item.label}
                  >
                    <span className="step-symbol" aria-hidden="true">
                      <item.icon size={22} />
                    </span>
                    <p className="eyebrow">{item.label}</p>
                    <h3>{item.title}</h3>
                    <p>{item.text}</p>
                  </article>
                ))}
              </div>
            </div>
          </div>
        </section>
        <section
          id="demo"
          className="site-container demo-section"
          aria-labelledby="demo-title"
        >
          <div className="section-intro" data-reveal>
            <p className="eyebrow">CHANGE THE BUDGET. SEE THE TRADE-OFF.</p>
            <h2 id="demo-title">
              Less time.
              <br />
              <span className="muted-heading">How much signal?</span>
            </h2>
            <p>
              Explore the recorded evaluation at three time budgets.
              <br />
              The result changes. The evidence stays visible.
            </p>
          </div>
          <EvaluationDemo />
        </section>
        <section
          id="evaluation"
          className="results-section"
          aria-labelledby="results-title"
        >
          <div className="site-container">
            <div className="results-heading" data-reveal>
              <div>
                <p className="eyebrow">EVIDENCE, WITH CONTEXT</p>
                <h2 id="results-title">
                  The numbers.
                  <br />
                  And their limits.
                </h2>
              </div>
              <p>
                These results come from a chronological held-out evaluation of
                ActiveMQ and HBase. Failure scores use training history only.
                New repositories may behave differently.
              </p>
            </div>
            <div className="evaluation-rows">
              {evaluation.map((row) => (
                <div className="evaluation-row" key={row.budget} data-reveal>
                  <div className="evaluation-budget">
                    <strong>{row.budget}%</strong>
                    <span>estimated time budget</span>
                  </div>
                  <div className="evaluation-bar" aria-hidden="true">
                    <span
                      style={{ width: `${(row.caught / row.total) * 100}%` }}
                    />
                  </div>
                  <div className="evaluation-caught">
                    <strong>
                      {row.caught}
                      <span> / {row.total}</span>
                    </strong>
                    <span>failures caught</span>
                  </div>
                </div>
              ))}
            </div>
            <details className="methodology">
              <summary>What these results do—and don’t—measure</summary>
              <p>
                The historical baseline uses Laplace-smoothed failure frequency.
                Tests are ranked by failure probability divided by estimated
                duration. The reported budgets refer to estimated
                candidate-suite execution time, not CI wall-clock time. These
                are aggregate held-out observations, not a promise of future
                failure coverage or a replacement for full regression testing.
              </p>
            </details>
          </div>
        </section>
        <section
          className="site-container stack-section"
          aria-labelledby="stack-title"
        >
          <div data-reveal>
            <p className="eyebrow">LEARN FROM EVERY RUN</p>
            <h2 id="stack-title">Evidence before selective execution.</h2>
            <p>
              Connect your repository to collect real CI outcomes. Build a
              history of failures and durations, then measure recommendations
              against the full suite in shadow mode.
            </p>
            <p>
              Keep critical tests mandatory. Fall back to the full suite when
              history is thin, estimates are unknown, or a periodic validation
              is due.
            </p>
            <Link className="button primary" to="/app/repositories">
              Connect your repository
            </Link>
          </div>
          <div className="stack-list" data-reveal>
            {[
              ["01", "Register your repository"],
              ["02", "Collect full-suite reports"],
              ["03", "Measure shadow recommendations"],
              ["04", "Choose when to opt in"],
            ].map(([number, text]) => (
              <div key={number}>
                <strong>{number}</strong>
                <span>{text}</span>
              </div>
            ))}
          </div>
        </section>
        <section
          className="site-container stack-section"
          aria-labelledby="technology-title"
        >
          <div data-reveal>
            <p className="eyebrow">UNDER THE HOOD</p>
            <h2 id="technology-title">Built to be understood.</h2>
            <p>
              A straightforward stack for exploring, scoring, and selecting
              tests.
            </p>
          </div>
          <div className="stack-list" data-reveal>
            {[
              ["React", "Workspace"],
              ["FastAPI", "API"],
              ["PostgreSQL", "History store"],
              ["SQLAlchemy", "Data access"],
              ["Python", "Scoring & selection"],
              ["GSAP", "Scroll animation"],
            ].map(([name, role]) => (
              <div key={name}>
                <strong>{name}</strong>
                <span>{role}</span>
              </div>
            ))}
          </div>
        </section>
        <section
          className="site-container final-section"
          aria-labelledby="cta-title"
        >
          <div className="final-panel" data-reveal>
            <SlidersHorizontal size={30} aria-hidden="true" />
            <p className="eyebrow">YOUR NEXT RUN STARTS HERE</p>
            <h2 id="cta-title">
              Give your CI time
              <br />a better purpose.
            </h2>
            <p>
              Load historical tests or enter your own.
              <br />
              Set a budget. Inspect the selection.
            </p>
            <Link className="button dark" to="/app/optimize">
              Start optimizing
            </Link>
            <span className="final-watermark" aria-hidden="true">
              Q
            </span>
          </div>
        </section>
      </main>
      <footer className="landing-footer site-container">
        <Brand />
        <p>Historical evidence. Informed test selection.</p>
        <a href="#how-it-works">Back to the approach</a>
      </footer>
    </div>
  );
}
