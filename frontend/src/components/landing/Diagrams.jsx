export function Pipeline({ stage = 0 }) {
  return (
    <svg
      className="pipeline-drawing"
      viewBox="0 0 760 220"
      fill="none"
      aria-hidden="true"
    >
      <path d="M60 110h640" stroke="currentColor" opacity=".14" />
      <path
        className="pipeline-flow"
        d="M60 110h640"
        stroke="var(--accent)"
        strokeDasharray="5 16"
        opacity=".7"
      />
      {[0, 1, 2, 3, 4].map((i) => (
        <g
          key={i}
          className={stage === i ? "stage-lit" : ""}
          opacity={stage === i ? 1 : 0.55}
        >
          <rect
            x={36 + i * 156}
            y="84"
            width="52"
            height="52"
            rx="10"
            fill="var(--surface)"
            stroke={stage === i ? "var(--accent)" : "var(--line)"}
          />
          <path
            d={`m${51 + i * 156} 110 8 8 15-17`}
            stroke={stage === i ? "var(--accent)" : "var(--muted)"}
            strokeWidth="2"
          />
          <text
            x={62 + i * 156}
            y="170"
            fill="var(--muted)"
            textAnchor="middle"
            fontFamily="monospace"
            fontSize="10"
          >
            {["CONNECT", "COLLECT", "ANALYZE", "OPTIMIZE", "VALIDATE"][i]}
          </text>
          <circle cx={62 + i * 156} cy="52" r="2" fill="var(--accent)" />
        </g>
      ))}
    </svg>
  );
}

export function FeatureDiagram({ kind }) {
  const nodes = Array.from({ length: 12 }, (_, i) => i);
  return (
    <svg
      className={`feature-diagram diagram-${kind}`}
      viewBox="0 0 300 130"
      fill="none"
      aria-hidden="true"
    >
      {kind === "selection" &&
        nodes.map((i) => (
          <g key={i}>
            <path
              d={`M${35 + i * 19} 15v${25 + (i % 3) * 12}L${55 + (i % 6) * 38} 100`}
              stroke="var(--line)"
            />
            <circle
              cx={55 + (i % 6) * 38}
              cy={80 + Math.floor(i / 6) * 22}
              r="5"
              stroke={i < 5 ? "var(--accent)" : "var(--subtle)"}
              className="diagram-node"
            />
          </g>
        ))}
      {kind === "history" && (
        <>
          <path d="M20 90h260" stroke="var(--line)" />
          {[28, 65, 100, 153, 193, 253].map((x, i) => (
            <g key={x}>
              <path d={`M${x} 90v-${20 + (i % 3) * 12}`} stroke="var(--line)" />
              <circle
                cx={x}
                cy={70 - (i % 3) * 12}
                r="4"
                fill={i === 3 ? "var(--amber)" : "var(--accent)"}
              />
            </g>
          ))}
        </>
      )}
      {kind === "budget" && (
        <>
          <path
            d="M40 74h220"
            stroke="var(--line)"
            strokeWidth="5"
            strokeLinecap="round"
          />
          <path
            className="budget-line"
            d="M40 74h130"
            stroke="var(--accent)"
            strokeWidth="5"
            strokeLinecap="round"
          />
          <circle
            cx="170"
            cy="74"
            r="9"
            fill="var(--surface)"
            stroke="var(--accent)"
          />
          <path
            d="M40 100v5m55-5v5m55-5v5m55-5v5m55-5v5"
            stroke="var(--subtle)"
          />
        </>
      )}
      {kind === "repository" && (
        <>
          <path d="M60 35v60h95V60h90" stroke="var(--line)" strokeWidth="2" />
          <path
            className="pipeline-flow"
            d="M60 35v60h95V60h90"
            stroke="var(--accent)"
            strokeDasharray="5 12"
          />
          {[
            [60, 35],
            [60, 95],
            [155, 60],
            [245, 60],
          ].map(([x, y]) => (
            <circle
              key={`${x}-${y}`}
              cx={x}
              cy={y}
              r="8"
              fill="var(--surface)"
              stroke="var(--accent)"
            />
          ))}
        </>
      )}
      {kind === "reports" &&
        [0, 1, 2].map((i) => (
          <g
            key={i}
            transform={`translate(${55 + i * 68} ${35 + (i % 2) * 12})`}
          >
            <rect
              width="45"
              height="60"
              rx="4"
              fill="var(--surface)"
              stroke="var(--line)"
            />
            <path
              d="M10 15h25m-25 8h18m-18 8h25m-25 8h14"
              stroke="var(--muted)"
              opacity=".5"
            />
            <path d="m25 49 4 4 7-9" stroke="var(--accent)" />
          </g>
        ))}
      {kind === "safety" && (
        <>
          <path
            d="m150 23 37 16v29c0 26-37 42-37 42s-37-16-37-42V39z"
            fill="var(--accent-soft)"
            stroke="var(--accent)"
          />
          <path
            d="m134 64 11 11 22-24"
            stroke="var(--accent)"
            strokeWidth="3"
          />
          <path
            d="M35 64h55m120 0h55"
            stroke="var(--line)"
            strokeDasharray="4 5"
          />
        </>
      )}
      {kind === "source" && (
        <>
          <path
            d="m65 40-25 25 25 25m170-50 25 25-25 25m-65-60-35 70"
            stroke="var(--accent)"
            strokeWidth="2"
          />
          <path d="M85 110h130" stroke="var(--line)" />
          <circle cx="217" cy="28" r="4" fill="var(--amber)" />
        </>
      )}
      {kind === "quantum" && (
        <>
          {[38, 65, 92].map((y) => (
            <path key={y} d={`M25 ${y}h250`} stroke="var(--line)" />
          ))}
          {[
            [65, 38],
            [125, 65],
            [205, 92],
          ].map(([x, y]) => (
            <g key={x}>
              <rect
                x={x - 12}
                y={y - 12}
                width="24"
                height="24"
                rx="3"
                fill="var(--surface)"
                stroke="var(--accent)"
              />
              <path
                d={`M${x - 5} ${y - 5}v10m10-10v10m-10-5h10`}
                stroke="var(--accent)"
              />
            </g>
          ))}
          <path d="M170 38v54" stroke="var(--cyan)" />
          <circle cx="170" cy="38" r="4" fill="var(--cyan)" />
          <circle cx="170" cy="92" r="6" stroke="var(--cyan)" />
        </>
      )}
    </svg>
  );
}
