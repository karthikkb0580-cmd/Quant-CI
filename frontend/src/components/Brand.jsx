import { Link } from "react-router-dom";
import { Zap } from "lucide-react";

export default function Brand() {
  return (
    <Link to="/" className="brand" aria-label="Quant Ci home">
      <span className="brand-mark">
        <Zap size={19} fill="currentColor" aria-hidden="true" />
      </span>
      <span>
        Quant <span className="brand-ci">Ci</span>
      </span>
    </Link>
  );
}
