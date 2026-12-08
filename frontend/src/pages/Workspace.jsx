import { useRef, useState } from "react";
import {
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  BookOpen,
  ChevronRight,
  CircleDot,
  Code2,
  Database,
  FolderGit2,
  Github,
  LayoutDashboard,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Settings2,
  ShieldCheck,
  SlidersHorizontal,
  Workflow,
  X,
} from "lucide-react";
import Brand from "../components/Brand";
import ThemeToggle from "../components/ThemeToggle";
import useOptimizer from "../hooks/useOptimizer";
import useProjectReview from "../hooks/useProjectReview";
import useRepositories from "../hooks/useRepositories";
import Optimizer from "./Optimizer";
import Projects from "./Projects";
import Repositories from "./Repositories";
import "./workspace.css";
import "./workspace-premium.css";

const groups = [
  [
    "WORKSPACE",
    [
      ["/app/repositories?tab=Overview", "Overview", LayoutDashboard],
      ["/app/repositories", "Repositories", FolderGit2],
      ["/app/projects", "Source Review", Code2],
    ],
  ],
  [
    "INTELLIGENCE",
    [
      [
        "/app/repositories?tab=Recommendations",
        "Recommendations",
        SlidersHorizontal,
      ],
      ["/app/repositories?tab=Collection", "Historical ingestion", Database],
      ["/app/repositories?tab=History", "History", Database],
      ["/app/repositories?tab=Readiness", "Readiness", ShieldCheck],
      ["/app/repositories?tab=Shadow", "Shadow evaluation", Workflow],
      ["/app/optimize", "Manual optimizer", SlidersHorizontal],
    ],
  ],
  ["SYSTEM", [["/app/repositories?tab=Settings", "Settings", Settings2]]],
];
const github = "https://github.com/karthikkb0580-cmd/Quant-CI";

export default function Workspace() {
  const review = useProjectReview();
  const optimizer = useOptimizer();
  const repositories = useRepositories();
  const [collapsed, setCollapsed] = useState(false);
  const drawer = useRef(null);
  const location = useLocation();
  const navigate = useNavigate();
  const tab = new URLSearchParams(location.search).get("tab");
  const currentPage = location.pathname.endsWith("projects")
    ? "Source Review"
    : location.pathname.endsWith("optimize")
      ? "Manual optimizer"
      : tab || "Repositories";
  function isActive(to) {
    const [path, search] = to.split("?");
    return (
      location.pathname === path &&
      (search ? location.search === `?${search}` : !location.search)
    );
  }
  function navigation(mobile = false) {
    return (
      <>
        <div className="sidebar-brand">
          <Brand />
          {mobile ? (
            <button
              className="icon-button"
              aria-label="Close workspace navigation"
              onClick={() => drawer.current.close()}
            >
              <X size={18} />
            </button>
          ) : (
            <button
              className="icon-button collapse-control"
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              onClick={() => setCollapsed(!collapsed)}
            >
              {collapsed ? (
                <PanelLeftOpen size={16} />
              ) : (
                <PanelLeftClose size={16} />
              )}
            </button>
          )}
        </div>
        <nav
          aria-label={
            mobile ? "Mobile workspace navigation" : "Workspace navigation"
          }
        >
          {groups.map(([name, items]) => (
            <div className="nav-group" key={name}>
              <span className="sidebar-label">{name}</span>
              {items.map(([to, label, Icon]) => (
                <Link
                  key={label}
                  to={to}
                  aria-label={label}
                  title={collapsed && !mobile ? label : undefined}
                  className={`nav-item ${isActive(to) ? "active" : ""}`}
                  aria-current={isActive(to) ? "page" : undefined}
                  onClick={() => {
                    if (label === "Repositories") repositories.back();
                    if (mobile) drawer.current.close();
                  }}
                >
                  <Icon size={17} aria-hidden="true" />
                  <span>{label}</span>
                  {isActive(to) && <i className="nav-active-dot" />}
                </Link>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <a className="nav-item" href={`${github}/blob/main/README.md`}>
            <BookOpen size={17} aria-hidden="true" />
            <span>Documentation</span>
          </a>
          <a className="nav-item" href={github}>
            <Github size={17} aria-hidden="true" />
            <span>GitHub</span>
          </a>
          <div className="sidebar-session">
            <span
              className={`session-indicator ${repositories.connected ? "session-connected" : ""}`}
            />
            <span>
              {repositories.connected
                ? "Workspace authenticated"
                : "Authentication required"}
              <small>Credentials stay in memory</small>
            </span>
          </div>
        </div>
      </>
    );
  }
  return (
    <div className={`workspace ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside className="sidebar">{navigation()}</aside>
      <dialog
        className="workspace-drawer"
        ref={drawer}
        aria-label="Workspace navigation"
      >
        {navigation(true)}
      </dialog>
      <main id="main-content" tabIndex={-1} className="workspace-main">
        <div className="workspace-topbar">
          <div className="workspace-crumbs">
            <button
              className="icon-button mobile-sidebar-trigger"
              aria-label="Open workspace navigation"
              onClick={() => drawer.current.showModal()}
            >
              <Menu size={18} />
            </button>
            <Link to="/app" className="crumb-root">
              Workspace
            </Link>
            <ChevronRight size={13} aria-hidden="true" />
            <span>{currentPage}</span>
          </div>
          <div className="workspace-tools">
            {repositories.connected && repositories.repositories.length > 0 && (
              <label className="repository-context">
                <FolderGit2 size={14} aria-hidden="true" />
                <span className="sr-only">Selected repository</span>
                <select
                  aria-label="Selected repository"
                  disabled={repositories.busy}
                  value={repositories.detail?.repository.id || ""}
                  onChange={(event) => {
                    if (event.target.value) {
                      repositories.open(event.target.value);
                      navigate(
                        location.pathname === "/app/repositories"
                          ? `${location.pathname}${location.search}`
                          : "/app/repositories?tab=Overview",
                      );
                    } else repositories.back();
                  }}
                >
                  <option value="">Select repository</option>
                  {repositories.repositories.map((repo) => (
                    <option key={repo.id} value={repo.id}>
                      {repo.repository_owner}/{repo.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <ThemeToggle />
            <span
              className="workspace-identity"
              title={
                repositories.connected
                  ? "Owner workspace authenticated"
                  : "Authentication required"
              }
            >
              <CircleDot size={16} aria-hidden="true" />
              <span className="sr-only">
                {repositories.connected ? "Authenticated" : "Unauthenticated"}
              </span>
            </span>
          </div>
        </div>
        <Routes>
          <Route index element={<Navigate to="/app/repositories" replace />} />
          <Route
            path="repositories"
            element={<Repositories model={repositories} />}
          />
          <Route
            path="projects"
            element={<Projects optimizer={optimizer} review={review} />}
          />
          <Route
            path="optimize"
            element={<Optimizer optimizer={optimizer} />}
          />
          <Route
            path="*"
            element={
              <div className="workspace-content">
                <h1>Page not found</h1>
                <Link className="text-link" to="/app">
                  Return to the workspace
                </Link>
              </div>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
