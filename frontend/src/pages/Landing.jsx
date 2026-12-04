import { lazy, Suspense, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  ArrowUpRight,
  Database,
  FolderGit2,
  Menu,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from "lucide-react";
import Brand, { LogoMark } from "../components/Brand";
import ThemeToggle from "../components/ThemeToggle";
import useScrollMotion from "../hooks/useScrollMotion";
import "./landing.css";

const QuantumScene = lazy(() => import("../components/landing/QuantumScene"));
const github = "https://github.com/karthikkb0580-cmd/Quant-CI";
const links = [
  ["#how-it-works", "How it works"],
  [`${github}/blob/main/README.md`, "Docs"],
];
const steps = [
  [FolderGit2, "Connect", "Bring your GitHub repository."],
  [Database, "Collect", "Learn from real CI history."],
  [SlidersHorizontal, "Prioritize", "Choose tests within your budget."],
];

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
          {links.map(([href, label]) => (
            <a key={label} href={href}>
              {label}
            </a>
          ))}
        </nav>
        <div className="nav-actions">
          <ThemeToggle />
          <Link className="button primary nav-cta" to="/app">
            Launch Workspace <ArrowUpRight size={14} aria-hidden="true" />
          </Link>
          <button
            ref={trigger}
            className="icon-button mobile-menu-button"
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
        >
          {[...links, ["/app", "Launch Workspace"]].map(([href, label]) => (
            <a href={href} key={label} onClick={() => setOpen(false)}>
              {label}
              <ArrowUpRight size={14} aria-hidden="true" />
            </a>
          ))}
        </nav>
      )}
    </header>
  );
}

export default function Landing() {
  const root = useRef(null);
  useScrollMotion(root);
  return (
    <div className="landing landing-minimal" ref={root}>
      <LandingNav />
      <main id="main-content" tabIndex={-1}>
        <section className="quantum-hero" aria-labelledby="hero-title">
          <div className="hero-grid" aria-hidden="true" />
          <div className="site-container hero-layout">
            <div className="hero-copy">
              <h1 id="hero-title">
                <span className="hero-line">
                  <span>Run smarter.</span>
                </span>
                <span className="hero-line">
                  <span className="gradient-word">Test less.</span>
                </span>
                <span className="hero-line">
                  <span>Ship with confidence.</span>
                </span>
              </h1>
              <p className="hero-description">
                Test recommendations, built from your CI history.
              </p>
              <div className="hero-actions">
                <Link className="button primary" to="/app">
                  Launch Workspace <ArrowUpRight size={16} aria-hidden="true" />
                </Link>
                <a className="text-link" href="#how-it-works">
                  How it works <ArrowRight size={15} aria-hidden="true" />
                </a>
              </div>
            </div>
            <div className="hero-visual">
              <Suspense
                fallback={
                  <div className="core-fallback">
                    <LogoMark />
                  </div>
                }
              >
                <QuantumScene />
              </Suspense>
            </div>
          </div>
        </section>
        <section
          className="site-container minimal-workflow"
          id="how-it-works"
          aria-labelledby="workflow-title"
        >
          <h2 id="workflow-title" data-reveal>
            From history to action.
          </h2>
          <ol className="minimal-steps">
            {steps.map(([Icon, title, description]) => (
              <li key={title} data-reveal>
                <Icon size={22} strokeWidth={1.5} aria-hidden="true" />
                <h3>{title}</h3>
                <p>{description}</p>
              </li>
            ))}
          </ol>
          <p className="minimal-safety">
            <ShieldCheck size={15} aria-hidden="true" /> Selective execution
            requires evidence and your opt-in.
          </p>
        </section>
        <section
          className="site-container minimal-product product-perspective"
          id="product"
          aria-labelledby="connect-title"
        >
          <div className="product-browser">
            <div className="minimal-connect-copy">
              <FolderGit2 size={25} strokeWidth={1.5} aria-hidden="true" />
              <h2 id="connect-title">Connect your first repository.</h2>
              <p>Your test history belongs here.</p>
            </div>
            <Link className="button primary" to="/app/repositories">
              Connect repository <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </section>
      </main>
      <footer className="landing-footer site-container">
        <Brand />
        <nav aria-label="Footer navigation">
          <a href={`${github}/blob/main/README.md`}>Docs</a>
          <a href={github}>GitHub</a>
          <a href={`${github}/blob/main/docs/METHODOLOGY.md`}>Research</a>
        </nav>
      </footer>
    </div>
  );
}
