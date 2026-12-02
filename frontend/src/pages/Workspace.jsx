import { NavLink, Route, Routes, useSearchParams } from "react-router-dom";
import { FolderGit2, LayoutDashboard, SlidersHorizontal } from "lucide-react";
import Brand from "../components/Brand";
import useOptimizer from "../hooks/useOptimizer";
import useProjectReview from "../hooks/useProjectReview";
import Dashboard from "./Dashboard";
import Optimizer from "./Optimizer";
import Projects from "./Projects";
import Repositories from "./Repositories";
import "./workspace.css";

const links = [
  ["/app", "Dashboard", LayoutDashboard],
  ["/app/projects", "My projects", FolderGit2],
  ["/app/repositories", "Repositories", FolderGit2],
  ["/app/optimize", "Optimize", SlidersHorizontal],
];

export default function Workspace() {
  const review = useProjectReview();
  const [params] = useSearchParams();
  const optimizer = useOptimizer(
    params.get("mode") === "historical" ? "historical" : "manual",
  );
  return (
    <div className="workspace">
      <aside className="sidebar">
        <Brand />
        <span className="sidebar-label">WORKSPACE</span>
        <nav aria-label="Workspace navigation">
          {links.map(([to, label, Icon]) => (
            <NavLink
              key={to}
              end={to === "/app"}
              to={to}
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}`
              }
            >
              <Icon size={19} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <p className="sidebar-note">
          Your time budget.
          <br />
          An informed test order.
        </p>
      </aside>
      <main id="main-content" tabIndex={-1} className="workspace-main">
        <div className="workspace-topbar">
          <span>Quant Ci workspace</span>
          <span className="quiet-badge">Estimates, not execution</span>
        </div>
        <Routes>
          <Route index element={<Dashboard optimizer={optimizer} />} />
          <Route path="repositories" element={<Repositories />} />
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
                <NavLink to="/app">Return to the dashboard</NavLink>
              </div>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
