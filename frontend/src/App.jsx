import { Component, lazy, Suspense, useEffect } from "react";
import { Link, Route, Routes, useLocation } from "react-router-dom";
import { LogoMark } from "./components/Brand";

const Landing = lazy(() => import("./pages/Landing"));
const Workspace = lazy(() => import("./pages/Workspace"));

class ErrorBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed)
      return (
        <main className="route-message">
          <h1>This view could not load.</h1>
          <p>
            Reload the page to try again. Unsaved form entries will be cleared.
          </p>
          <button
            className="button primary"
            onClick={() => window.location.reload()}
          >
            Reload page
          </button>
        </main>
      );
    return this.props.children;
  }
}

export default function App() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
    document.title =
      pathname === "/"
        ? "QuantCI — Run smarter. Test less."
        : "QuantCI — Workspace";
    document.querySelector("main")?.focus({ preventScroll: true });
  }, [pathname]);

  return (
    <ErrorBoundary>
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <Suspense
        fallback={
          <main id="main-content" tabIndex={-1} className="route-message">
            <LogoMark loading />
            <h1 className="sr-only">QuantCI</h1>
            <p role="status">Loading…</p>
          </main>
        }
      >
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/app/*" element={<Workspace />} />
          <Route
            path="*"
            element={
              <main id="main-content" tabIndex={-1} className="route-message">
                <p className="eyebrow">PAGE NOT FOUND</p>
                <h1>That route doesn’t exist.</h1>
                <Link className="button primary" to="/">
                  Back to QuantCI
                </Link>
              </main>
            }
          />
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}
