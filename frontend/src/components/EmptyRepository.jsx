import { FolderGit2, ArrowUpRight, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";

export default function EmptyRepository({ preview = false }) {
  return (
    <div
      className={`repository-onboarding ${preview ? "onboarding-preview" : ""}`}
    >
      <span className="onboarding-icon">
        <FolderGit2 size={26} aria-hidden="true" />
      </span>
      <span className="mono">YOUR EVIDENCE STARTS HERE</span>
      <h2>Connect your first repository.</h2>
      <p>
        Bring your CI history into focus. Connect a repository to collect
        reports and build evidence for your next test run.
      </p>
      {preview && (
        <Link className="button primary" to="/app/repositories">
          Connect repository <ArrowUpRight size={15} aria-hidden="true" />
        </Link>
      )}
      <small>
        <ShieldCheck size={14} aria-hidden="true" /> Full-suite execution stays
        the default.
      </small>
    </div>
  );
}
