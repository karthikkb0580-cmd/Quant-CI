import { useId, useRef } from "react";
import useVisibleMotion from "../../hooks/useVisibleMotion";

export default function QuantumCore({ compact = false }) {
  const root = useRef(null);
  const id = useId().replaceAll(":", "");
  useVisibleMotion(root);
  const move = (event) => {
    if (
      !window.matchMedia(
        "(pointer: fine) and (prefers-reduced-motion: no-preference)",
      ).matches
    )
      return;
    const bounds = event.currentTarget.getBoundingClientRect();
    event.currentTarget.style.setProperty(
      "--core-x",
      `${(event.clientX - bounds.left - bounds.width / 2) / 35}px`,
    );
    event.currentTarget.style.setProperty(
      "--core-y",
      `${(event.clientY - bounds.top - bounds.height / 2) / 35}px`,
    );
  };
  return (
    <div
      className={`quantum-core ${compact ? "core-compact" : ""}`}
      ref={root}
      onPointerMove={move}
      onPointerLeave={(event) => {
        event.currentTarget.style.setProperty("--core-x", "0px");
        event.currentTarget.style.setProperty("--core-y", "0px");
      }}
    >
      <svg
        className="core-drawing"
        viewBox="0 0 600 560"
        fill="none"
        aria-hidden="true"
      >
        <defs>
          <radialGradient id={`${id}-halo`}>
            <stop stopColor="#8b5cf6" stopOpacity=".2" />
            <stop offset="1" stopColor="#8b5cf6" stopOpacity="0" />
          </radialGradient>
          <linearGradient
            id={`${id}-metal`}
            x1="220"
            y1="190"
            x2="375"
            y2="360"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#36313e" />
            <stop offset=".42" stopColor="#131219" />
            <stop offset="1" stopColor="#08080c" />
          </linearGradient>
          <linearGradient
            id={`${id}-edge`}
            x1="220"
            y1="190"
            x2="360"
            y2="340"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#bba6fa" />
            <stop offset=".5" stopColor="#43335c" />
            <stop offset="1" stopColor="#22d3ee" />
          </linearGradient>
          <linearGradient id={`${id}-orbit`}>
            <stop stopColor="#8b5cf6" stopOpacity="0" />
            <stop offset=".5" stopColor="#a78bfa" />
            <stop offset="1" stopColor="#22d3ee" stopOpacity=".2" />
          </linearGradient>
        </defs>
        <circle cx="300" cy="280" r="280" fill={`url(#${id}-halo)`} />
        <g className="core-floor" stroke="#302839" opacity=".7">
          {[100, 150, 200, 250, 300, 350, 400, 450, 500].map((x) => (
            <path key={x} d={`M300 155 ${x} 500 M60 ${x}h480`} />
          ))}
        </g>
        <g
          className="core-circuits"
          stroke="#22d3ee"
          strokeWidth="1"
          opacity=".5"
        >
          <path d="M42 280h112l50-50h52M558 280H446l-50 50h-52M135 130v45l95 95M465 430v-45l-95-95" />
          <circle cx="42" cy="280" r="4" />
          <circle cx="558" cy="280" r="4" />
          <circle cx="135" cy="130" r="3" />
          <circle cx="465" cy="430" r="3" />
        </g>
        <g transform="rotate(-28 300 280)">
          <ellipse
            cx="300"
            cy="280"
            rx="242"
            ry="99"
            stroke={`url(#${id}-orbit)`}
          />
          <ellipse
            cx="300"
            cy="280"
            rx="218"
            ry="87"
            stroke="#6c568c"
            strokeDasharray="2 12"
            opacity=".4"
          />
          <g className="orbital-particle particle-one">
            <circle cx="542" cy="280" r="5" fill="#a78bfa" />
            <circle cx="542" cy="280" r="12" fill="#8b5cf6" opacity=".15" />
          </g>
        </g>
        <g transform="rotate(48 300 280)">
          <ellipse
            cx="300"
            cy="280"
            rx="216"
            ry="81"
            stroke={`url(#${id}-orbit)`}
          />
          <g className="orbital-particle particle-two">
            <circle cx="84" cy="280" r="4" fill="#22d3ee" />
          </g>
        </g>
        <g transform="rotate(96 300 280)">
          <ellipse
            cx="300"
            cy="280"
            rx="215"
            ry="72"
            stroke="#69528d"
            opacity=".55"
          />
          <g className="orbital-particle particle-three">
            <circle cx="515" cy="280" r="3" fill="#ff9d32" />
          </g>
        </g>
        <g className="processor-body">
          <path
            d="m300 184 88 50v99l-88 51-88-51v-99z"
            fill="#09090e"
            stroke="#463452"
          />
          <path
            d="m300 170 88 50v99l-88 51-88-51v-99z"
            fill={`url(#${id}-metal)`}
            stroke={`url(#${id}-edge)`}
            strokeWidth="1.5"
          />
          <path
            d="m300 170 88 50-88 51-88-51m88 51v99"
            stroke="#72627f"
            opacity=".6"
          />
          <path
            d="m300 203 40 23-40 23-40-23z"
            stroke="#b5a0ec"
            fill="#7c3aed"
            fillOpacity=".1"
          />
          <path
            d="m279 224 14 8 23-13m-23 13 17 10"
            stroke="#c9b5ff"
            strokeWidth="3"
            strokeLinecap="round"
          />
          <path
            d="m238 257 14 8m-14 10 14 8m-14 10 14 8m96-36 14-8m-14 26 14-8m-14 26 14-8"
            stroke="#a78bfa"
            strokeWidth="2"
          />
          <circle cx="300" cy="351" r="3" fill="#22d3ee" />
        </g>
        <g fill="#8b5cf6">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <rect
              key={index}
              className={`input-particle input-${index}`}
              x={60 + index * 17}
              y={344 + index * 7}
              width="5"
              height="5"
              rx="1"
            />
          ))}
        </g>
        <g stroke="#a78bfa" fill="#151020">
          {[0, 1, 2, 3].map((index) => (
            <g key={index}>
              <path d={`M410 ${213 + index * 22}h58`} opacity=".3" />
              <rect
                className="output-node"
                x="470"
                y={207 + index * 22}
                width="12"
                height="12"
                rx="2"
              />
              <path d={`m473 ${213 + index * 22} 2 2 4-4`} strokeWidth="1.5" />
            </g>
          ))}
        </g>
        {!compact && (
          <g
            fill="#a1a1aa"
            fontSize="8"
            fontFamily="monospace"
            letterSpacing="2"
          >
            <text x="45" y="310">
              TEST INPUT
            </text>
            <text x="443" y="325">
              PRIORITIZED
            </text>
            <text x="252" y="450">
              RISK × CONSTRAINTS
            </text>
          </g>
        )}
      </svg>
      {!compact && (
        <span className="visual-caption">
          <span /> Illustrative system visualization
        </span>
      )}
    </div>
  );
}
