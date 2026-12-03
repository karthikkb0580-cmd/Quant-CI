import { lazy, Suspense, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronRight,
  Code2,
  Copy,
  Database,
  FileCode2,
  FolderGit2,
  GitBranch,
  Github,
  Menu,
  ShieldCheck,
  SlidersHorizontal,
  Workflow,
  X,
} from "lucide-react";
import Brand, { LogoMark } from "../components/Brand";
import ThemeToggle from "../components/ThemeToggle";
import EmptyRepository from "../components/EmptyRepository";
import { FeatureDiagram, Pipeline } from "../components/landing/Diagrams";
import Playground from "../components/landing/Playground";
import useScrollMotion from "../hooks/useScrollMotion";
import "./landing.css";

const QuantumCore = lazy(() => import("../components/landing/QuantumCore"));
const github = "https://github.com/karthikkb0580-cmd/Quant-CI";
const stages = [
  {
    name: "Connect",
    title: "One repository. Your context.",
    text: "Connect an accessible GitHub repository. Keep its identity, credentials, and execution policy together.",
    icon: FolderGit2,
  },
  {
    name: "Collect",
    title: "Start with what actually happened.",
    text: "Retrieve available JUnit reports or connect your CI runner. Missing artifacts stay missing. No invented history.",
    icon: Database,
  },
  {
    name: "Analyze",
    title: "Turn observations into perspective.",
    text: "Inspect actual outcomes, duration coverage, and repository-specific failure estimates. Keep uncertainty visible.",
    icon: GitBranch,
  },
  {
    name: "Optimize",
    title: "Make the constraint explicit.",
    text: "Set an estimated time budget. Protect mandatory tests. Inspect the recommended subset and its limitations.",
    icon: SlidersHorizontal,
  },
  {
    name: "Validate",
    title: "Earn the right to run less.",
    text: "Measure recommendations against complete runs in shadow mode. Selective execution requires evidence and your explicit opt-in.",
    icon: ShieldCheck,
  },
];
const features = [
  [
    "selection",
    "Intelligent test selection",
    "A precise recommendation, grounded in your repository’s available failure history.",
    "01",
  ],
  [
    "history",
    "History with context",
    "Keep outcomes, retries, and unknowns distinct. Inspect the evidence behind each estimate.",
    "02",
  ],
  [
    "budget",
    "A budget you control",
    "Balance estimated duration with risk. Mandatory tests remain protected.",
    "03",
  ],
  [
    "repository",
    "Your repository. Connected.",
    "GitHub metadata, workflows, and scoped CI credentials in one place.",
    "04",
  ],
  [
    "reports",
    "Reports into intelligence",
    "Secure JUnit processing, persistent collection checkpoints, and duplicate protection.",
    "05",
  ],
  [
    "safety",
    "Safety is part of the system",
    "Full-suite defaults, shadow evaluation, and clear readiness requirements.",
    "06",
  ],
  [
    "source",
    "Understand the source",
    "Inspect source errors, dependency signals, and model risks without executing uploaded code.",
    "07",
  ],
  [
    "quantum",
    "Room for exploration",
    "Independent QUBO and QAOA research. Separate from the live production decision path.",
    "08",
  ],
];
const snippet = `env:
  QUANTCI_API_URL: \${{ secrets.QUANTCI_API_URL }}
  QUANTCI_API_TOKEN: \${{ secrets.QUANTCI_API_TOKEN }}
  QUANTCI_REPOSITORY_ID: \${{ secrets.QUANTCI_REPOSITORY_ID }}
run: >-
  python -m integrations.quantci_ci.client
  --require-ingestion -- tests backend/tests -q`;

function LandingNav() {
  const [open, setOpen] = useState(false);
  const trigger = useRef(null);
  return (
    <header
      className="landing-header"
      onKeyDown={(event) => {
        if (event.key === "Escape" && open) {
          setOpen(false);
          trigger.current?.focus();
        }
      }}
    >
      <div className="nav-inner">
        <Brand />
        <nav className="desktop-links" aria-label="Main navigation">
          <a href="#product">Product</a>
          <a href="#how-it-works">How it works</a>
          <a href="#integrations">Integrations</a>
          <a href="#research">Research</a>
          <a href={`${github}/blob/main/README.md`}>
            Docs <ArrowUpRight size={11} aria-hidden="true" />
          </a>
        </nav>
        <div className="nav-actions">
          <a
            className="icon-button github-link"
            href={github}
            aria-label="QuantCI on GitHub"
          >
            <Github size={18} />
          </a>
          <ThemeToggle />
          <Link className="button primary nav-cta" to="/app">
            Launch Workspace <ArrowUpRight size={13} aria-hidden="true" />
          </Link>
          <button
            className="icon-button mobile-menu-button"
            ref={trigger}
            aria-label={open ? "Close navigation" : "Open navigation"}
            aria-expanded={open}
            aria-controls="mobile-navigation"
            onClick={() => setOpen(!open)}
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
      {open && (
        <nav
          id="mobile-navigation"
          className="mobile-links"
          aria-label="Mobile navigation"
          onKeyDown={(event) => {
            if (event.key === "Escape") setOpen(false);
          }}
        >
          {[
            ["#product", "Product"],
            ["#how-it-works", "How it works"],
            ["#integrations", "Integrations"],
            ["#research", "Research"],
            [`${github}/blob/main/README.md`, "Documentation"],
            ["/app", "Launch Workspace"],
          ].map(([href, label]) => (
            <a href={href} key={label} onClick={() => setOpen(false)}>
              {label}
              <ArrowUpRight size={15} aria-hidden="true" />
            </a>
          ))}
        </nav>
      )}
    </header>
  );
}

function Integration() {
  const [copied, setCopied] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(snippet);
      setCopied("Copied configuration");
    } catch {
      setCopied("Select and copy the configuration below.");
    }
  }
  return (
    <section className="landing-section integration-section" id="integrations">
      <div className="section-copy" data-reveal>
        <p className="eyebrow">FITS WHERE YOU ALREADY WORK</p>
        <h2>
          Your pipeline.
          <br />
          <span className="muted-heading">A better-informed next run.</span>
        </h2>
        <p>
          Keep execution on your CI runners. QuantCI receives structured reports
          and returns recommendations through the existing Python integration.
        </p>
        <div className="integration-flow">
          <GitBranch size={16} />
          <span>Repository</span>
          <ChevronRight size={14} />
          <Workflow size={16} />
          <span>CI runner</span>
          <ChevronRight size={14} />
          <LogoMark />
        </div>
        <p className="fine-print">
          Excerpt from the supported trusted-branch workflow. Install the client
          and adapt test paths first. Untrusted pull requests run without
          integration secrets.
        </p>
        <a
          className="text-link"
          href={`${github}/blob/main/integrations/github-actions/quantci.yml`}
        >
          Read the full workflow <ArrowUpRight size={14} aria-hidden="true" />
        </a>
      </div>
      <div className="terminal-frame" data-reveal>
        <div className="terminal-title">
          <span>
            <FileCode2 size={15} aria-hidden="true" />{" "}
            .github/workflows/quantci.yml
          </span>
          <button
            className="icon-button"
            aria-label="Copy CI configuration"
            onClick={copy}
          >
            {copied === "Copied configuration" ? (
              <Check size={16} />
            ) : (
              <Copy size={16} />
            )}
          </button>
        </div>
        <pre tabIndex={0} aria-label="Supported CI configuration">
          <code>
            {snippet.split("\n").map((line, i) => (
              <span
                key={i}
                className={
                  line.includes("QUANTCI_")
                    ? "code-config"
                    : line.startsWith("run:") || line.startsWith("env:")
                      ? "code-key"
                      : ""
                }
              >
                <i aria-hidden="true">{String(i + 1).padStart(2, "0")}</i>
                {line}
                {"\n"}
              </span>
            ))}
          </code>
        </pre>
        <div className="terminal-foot">
          <span>
            <ShieldCheck size={13} aria-hidden="true" /> Secrets stay in your CI
            environment
          </span>
          <span role="status">{copied}</span>
        </div>
      </div>
    </section>
  );
}

export default function Landing() {
  const root = useRef(null);
  const [stage, setStage] = useState(0);
  useScrollMotion(root, setStage);
  const ActiveIcon = stages[stage].icon;
  return (
    <div className="landing" ref={root}>
      <LandingNav />
      <main id="main-content" tabIndex={-1}>
        <section className="quantum-hero" aria-labelledby="hero-title">
          <div className="hero-grid" aria-hidden="true" />
          <div className="site-container hero-layout">
            <div className="hero-copy">
              <p className="eyebrow hero-eyebrow">
                <span className="signal-dot" /> THE INTELLIGENT CI OPTIMIZATION
                ENGINE
              </p>
              <h1 id="hero-title">
                <span className="hero-line">
                  <span>Run smarter.</span>
                </span>
                <span className="hero-line">
                  <span className="gradient-word">Test less.</span>
                </span>
                <span className="hero-line">
                  <span>
                    Ship with
                    <br className="hero-mobile-break" /> confidence.
                  </span>
                </span>
              </h1>
              <p className="hero-description">
                QuantCI uses historical test behavior and risk-aware
                optimization to recommend which tests to prioritize within your
                CI execution budget.
              </p>
              <div className="hero-actions">
                <Link className="button primary" to="/app">
                  Launch Workspace <ArrowUpRight size={16} aria-hidden="true" />
                </Link>
                <a className="button secondary" href="#how-it-works">
                  See how it works <ArrowRight size={16} aria-hidden="true" />
                </a>
              </div>
              <a className="hero-github" href={github}>
                <Github size={15} aria-hidden="true" /> Explore GitHub{" "}
                <span>Open source. Evidence first.</span>
              </a>
            </div>
            <div className="hero-visual">
              <Suspense
                fallback={
                  <div className="core-fallback">
                    <LogoMark />
                  </div>
                }
              >
                <QuantumCore />
              </Suspense>
            </div>
          </div>
          <div className="hero-bottom site-container">
            <span className="mono">REPOSITORY → EVIDENCE → RECOMMENDATION</span>
            <a href="#ecosystem" className="mono">
              SCROLL TO EXPLORE <span aria-hidden="true">↓</span>
            </a>
          </div>
        </section>
        <section
          className="ecosystem-band"
          id="ecosystem"
          aria-label="Technology ecosystem"
        >
          <div className="site-container">
            <p>Built on proven engineering technologies.</p>
            <div className="ecosystem-logos">
              {[
                [Code2, "Python"],
                [Check, "pytest"],
                [Github, "GitHub Actions"],
                [Workflow, "FastAPI"],
                [Database, "PostgreSQL"],
                [Code2, "React"],
              ].map(([Icon, name]) => (
                <span key={name}>
                  <Icon size={20} aria-hidden="true" />
                  {name}
                </span>
              ))}
            </div>
            <small>
              Independent open-source technologies. No partnership implied.
            </small>
          </div>
        </section>
        <section className="landing-section problem-section" id="problem">
          <div className="section-heading-row" data-reveal>
            <p className="eyebrow">01 / RECONSIDER THE DEFAULT</p>
            <span className="section-coordinate mono">
              SIGNAL OVER REPETITION
            </span>
          </div>
          <div className="problem-layout">
            <h2 data-reveal>
              Your code changes.
              <br />
              <span className="muted-heading">
                Why run every test
                <br />
                every time?
              </span>
            </h2>
            <div data-reveal>
              <p>
                Large suites compete with limited execution budgets. The hard
                part is knowing where to spend the next second.
              </p>
              <p>
                Use observed behavior to prioritize. Keep the full suite running
                until the evidence supports a safer, smaller selection.
              </p>
            </div>
          </div>
          <div
            className="congestion-visual"
            aria-label="Illustration of test nodes being prioritized"
          >
            <div className="congestion-label mono">SOURCE CHANGE</div>
            <div className="congestion-nodes">
              {Array.from({ length: 24 }, (_, i) => (
                <span key={i} className={`congestion-node node-${i % 6}`} />
              ))}
            </div>
            <div className="pipeline-processor">
              <LogoMark />
              <span>QuantCI</span>
            </div>
            <div className="ordered-nodes">
              {Array.from({ length: 8 }, (_, i) => (
                <span key={i}>
                  <Check size={12} />
                </span>
              ))}
            </div>
          </div>
          <p className="visual-caption">
            Illustrative prioritization flow — not test execution or measured
            savings.
          </p>
        </section>
        <section className="product-section" id="product">
          <div className="site-container">
            <div className="center-heading" data-reveal>
              <p className="eyebrow">02 / MEET YOUR CONTROL ROOM</p>
              <h2>
                Complex decisions.
                <br />
                <span className="muted-heading">
                  A remarkably clear workspace.
                </span>
              </h2>
              <p>
                One place for repository evidence, execution budgets, and the
                reasons behind a recommendation.
              </p>
            </div>
            <div className="product-perspective">
              <div className="product-browser">
                <div className="browser-chrome">
                  <span className="window-dots" aria-hidden="true">
                    <i />
                    <i />
                    <i />
                  </span>
                  <span className="mono">QuantCI / Workspace</span>
                  <span className="preview-badge">Empty-state preview</span>
                </div>
                <div className="product-preview">
                  <aside>
                    <LogoMark />
                    <span className="mono">WORKSPACE</span>
                    <span className="preview-nav-active">
                      <FolderGit2 size={15} />
                      Repositories
                    </span>
                    <span>
                      <SlidersHorizontal size={15} />
                      Recommendations
                    </span>
                    <span>
                      <ShieldCheck size={15} />
                      Readiness
                    </span>
                  </aside>
                  <div className="preview-main">
                    <div className="preview-breadcrumb mono">
                      WORKSPACE <ChevronRight size={12} /> REPOSITORIES
                    </div>
                    <EmptyRepository preview />
                    <div className="preview-states">
                      <span>
                        Repository <strong>Not connected</strong>
                      </span>
                      <span>
                        Execution budget <strong>Not configured</strong>
                      </span>
                      <span>
                        Readiness <strong>Not evaluated</strong>
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div className="product-principles">
              <span>
                <Check size={15} /> Actual observations
              </span>
              <span>
                <Check size={15} /> Explicit estimates
              </span>
              <span>
                <Check size={15} /> Visible uncertainty
              </span>
            </div>
          </div>
        </section>
        <section className="workflow-section" id="how-it-works">
          <div className="site-container workflow-pin">
            <div className="center-heading">
              <p className="eyebrow">03 / THE INTELLIGENCE LOOP</p>
              <h2>
                From repository
                <br />
                <span className="muted-heading">
                  to intelligent recommendation.
                </span>
              </h2>
            </div>
            <div className="workflow-desktop">
              <div
                className="workflow-tabs"
                role="group"
                aria-label="Explore workflow stages"
              >
                {stages.map((item, i) => (
                  <button
                    key={item.name}
                    aria-pressed={stage === i}
                    onClick={() => setStage(i)}
                  >
                    <span className="mono">0{i + 1}</span>
                    {item.name}
                  </button>
                ))}
              </div>
              <Pipeline stage={stage} />
              <div className="workflow-active" key={stage}>
                <ActiveIcon size={23} aria-hidden="true" />
                <div>
                  <h3>{stages[stage].title}</h3>
                  <p>{stages[stage].text}</p>
                </div>
              </div>
            </div>
            <ol className="workflow-mobile">
              {stages.map((item, i) => (
                <li key={item.name}>
                  <span className="workflow-number mono">0{i + 1}</span>
                  <div>
                    <item.icon size={20} aria-hidden="true" />
                    <h3>{item.name}</h3>
                    <p>{item.text}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
        <section className="landing-section features-section" id="features">
          <div className="section-heading-row" data-reveal>
            <div>
              <p className="eyebrow">04 / BUILT WITH INTENT</p>
              <h2>
                Intelligence at every stage
                <br />
                <span className="muted-heading">of your pipeline.</span>
              </h2>
            </div>
            <p>
              Focused tools.
              <br />A shared foundation of evidence.
            </p>
          </div>
          <div className="feature-bento">
            {features.map(([kind, title, text, index]) => (
              <article
                key={kind}
                className={`feature-card feature-${kind}`}
                data-reveal
              >
                <div className="feature-top">
                  <span className="mono">{index}</span>
                  {kind === "quantum" && (
                    <span className="research-tag">RESEARCH</span>
                  )}
                </div>
                <FeatureDiagram kind={kind} />
                <h3>{title}</h3>
                <p>{text}</p>
                {kind === "budget" && (
                  <a href="#playground" className="text-link">
                    Explore the constraint <ArrowUpRight size={13} />
                  </a>
                )}
                {kind === "source" && (
                  <Link to="/app/projects" className="text-link">
                    Open Source Review <ArrowUpRight size={13} />
                  </Link>
                )}
              </article>
            ))}
          </div>
        </section>
        <section className="landing-section playground-section">
          <div className="center-heading" data-reveal>
            <p className="eyebrow">05 / EXPLORE THE IDEA</p>
            <h2>
              See how intelligent
              <br />
              <span className="muted-heading">selection works.</span>
            </h2>
          </div>
          <Playground />
        </section>
        <section className="research-section" id="research">
          <div className="site-container">
            <div className="center-heading" data-reveal>
              <p className="eyebrow">06 / GROUNDED. CURIOUS. OPEN.</p>
              <h2>
                Classical foundations.
                <br />
                <span className="gradient-word">Quantum exploration.</span>
              </h2>
            </div>
            <div className="research-split">
              <article className="classical-lane" data-reveal>
                <span className="research-tag">PRODUCTION FOUNDATION</span>
                <FeatureDiagram kind="selection" />
                <h3>Decisions you can inspect.</h3>
                <p>
                  Classical risk-per-duration selection with explicit budgets
                  and mandatory-test constraints. Independent CP-SAT comparisons
                  remain in the research toolkit.
                </p>
                <span className="mono">
                  GREEDY · CONSTRAINTS · TRANSPARENCY
                </span>
              </article>
              <article className="quantum-lane" data-reveal>
                <span className="research-tag">EXPERIMENTAL RESEARCH</span>
                <FeatureDiagram kind="quantum" />
                <h3>Questions worth exploring.</h3>
                <p>
                  QUBO formulations and QAOA experiments explore alternative
                  approaches. Quantum research is separate from the production
                  recommendation engine.
                </p>
                <span className="mono">QUBO · QAOA · REPRODUCIBILITY</span>
              </article>
            </div>
            <div className="research-convergence">
              <span className="mono">ONE STANDARD: REPRODUCIBLE EVIDENCE</span>
              <p>
                No claimed quantum advantage. No production quantum
                acceleration.
              </p>
            </div>
          </div>
        </section>
        <div className="site-container">
          <Integration />
        </div>
        <section className="landing-section trust-section">
          <div data-reveal>
            <p className="eyebrow">07 / SAFETY IS A REQUIREMENT</p>
            <h2>
              Optimization
              <br />
              <span className="muted-heading">without blind shortcuts.</span>
            </h2>
            <p>
              Run less only when the evidence supports it. Every recommendation
              has boundaries, and the workspace keeps them visible.
            </p>
            <Link className="text-link" to="/app/repositories?tab=Readiness">
              Explore repository readiness <ArrowRight size={15} />
            </Link>
          </div>
          <div className="trust-checks">
            {[
              [
                "Full suite by default",
                "Keep collecting complete outcomes while history is limited.",
              ],
              [
                "Mandatory tests stay protected",
                "An infeasible budget never silently removes a protected test.",
              ],
              [
                "Evidence before opt-in",
                "Shadow evaluation, freshness checks, and explicit permission.",
              ],
              [
                "Uncertainty stays visible",
                "Unknown durations and missing reports remain unavailable.",
              ],
            ].map(([title, text]) => (
              <div key={title} data-reveal>
                <ShieldCheck size={20} aria-hidden="true" />
                <div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
        <section className="transparency-strip site-container" data-reveal>
          <div>
            <span className="eyebrow">OPEN RESEARCH. HONEST PRODUCT.</span>
            <h3>
              Benchmarks stay in the lab.
              <br />
              Your workspace learns from your runs.
            </h3>
          </div>
          <p>
            Historical datasets and experimental comparisons are research
            assets. Live observations, estimated risks, and current
            recommendations remain distinct.
          </p>
          <a
            className="text-link"
            href={`${github}/blob/main/docs/METHODOLOGY.md`}
          >
            Read the methodology <ArrowUpRight size={14} />
          </a>
        </section>
        <section className="closing-section">
          <div className="closing-core">
            <Suspense fallback={null}>
              <QuantumCore compact />
            </Suspense>
          </div>
          <div className="closing-copy" data-reveal>
            <p className="eyebrow">YOUR NEXT RUN STARTS HERE</p>
            <h2>
              Make every
              <br />
              <span className="gradient-word">test count.</span>
            </h2>
            <p>Bring intelligent test prioritization to your CI workflow.</p>
            <div className="hero-actions">
              <Link className="button primary" to="/app">
                Launch Workspace <ArrowUpRight size={15} />
              </Link>
              <a className="button secondary" href={github}>
                <Github size={15} />
                Explore GitHub
              </a>
            </div>
          </div>
        </section>
      </main>
      <footer className="landing-footer site-container">
        <div className="footer-brand">
          <Brand />
          <p>
            Intelligent test selection
            <br />
            for modern CI pipelines.
          </p>
          <span className="mono">© {new Date().getFullYear()} QuantCI</span>
        </div>
        <div>
          <h3>Product</h3>
          <a href="#how-it-works">How it works</a>
          <Link to="/app/repositories">Workspace</Link>
          <Link to="/app/projects">Source Review</Link>
        </div>
        <div>
          <h3>Resources</h3>
          <a href={`${github}/blob/main/README.md`}>Documentation</a>
          <a href={`${github}/blob/main/docs/METHODOLOGY.md`}>Research</a>
          <a
            href={`${github}/blob/main/docs/CONTINUOUS_INTELLIGENCE_DELIVERY.md`}
          >
            Security & architecture
          </a>
        </div>
        <div>
          <h3>Build with us</h3>
          <a href={github}>
            GitHub <ArrowUpRight size={12} />
          </a>
          <a href={`${github}/issues`}>Report an issue</a>
          <a href="#hero-title">Back to top ↑</a>
        </div>
      </footer>
    </div>
  );
}
