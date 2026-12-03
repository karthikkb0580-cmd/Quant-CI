import { Link } from "react-router-dom";

export function LogoMark({ loading = false }) {
  return (
    <svg
      className={`quantci-symbol ${loading ? "symbol-loading" : ""}`}
      width="34"
      height="34"
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M30.4 24A13 13 0 1 0 24 31"
        stroke="currentColor"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
      <ellipse
        className="symbol-orbit"
        cx="20"
        cy="20"
        rx="18"
        ry="6.8"
        transform="rotate(-38 20 20)"
        stroke="currentColor"
        strokeWidth="1.2"
        opacity=".65"
      />
      <path
        d="m23 23 10 10h4"
        stroke="currentColor"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="23" cy="23" r="2.5" fill="currentColor" />
      <circle cx="35" cy="9" r="2" fill="currentColor" />
    </svg>
  );
}

export default function Brand() {
  return (
    <Link to="/" className="brand" aria-label="QuantCI home">
      <LogoMark />
      <span className="brand-wordmark">
        Quant<span className="brand-ci">CI</span>
      </span>
    </Link>
  );
}
