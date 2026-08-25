"use client";

// Lightweight dependency-free SVG charts (line + bar). Kept simple so the app builds anywhere;
// swap for Plotly later if richer interactivity is needed.

export function LineChart({
  x,
  series,
  height = 220,
  xLabel,
}: {
  x: number[];
  series: { name: string; values: number[]; color?: string }[];
  height?: number;
  xLabel?: string;
}) {
  const width = 520;
  const pad = 36;
  const all = series.flatMap((s) => s.values).filter((v) => Number.isFinite(v));
  const yMax = Math.max(1e-9, ...all);
  const yMin = Math.min(0, ...all);
  const xMin = Math.min(...x);
  const xMax = Math.max(...x);
  const palette = ["#5865f2", "#22c55e", "#a855f7", "#f59e0b", "#ef4444", "#14b8a6"];

  const sx = (v: number) => pad + ((v - xMin) / (xMax - xMin || 1)) * (width - 2 * pad);
  const sy = (v: number) => height - pad - ((v - yMin) / (yMax - yMin || 1)) * (height - 2 * pad);

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full" role="img" aria-label="line chart">
      <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="rgb(var(--border))" />
      <line x1={pad} y1={pad} x2={pad} y2={height - pad} stroke="rgb(var(--border))" />
      {series.map((s, i) => {
        const color = s.color || palette[i % palette.length];
        const d = s.values
          .map((v, j) => `${j === 0 ? "M" : "L"} ${sx(x[j])} ${sy(v)}`)
          .join(" ");
        return <path key={s.name} d={d} fill="none" stroke={color} strokeWidth={2} />;
      })}
      {xLabel && (
        <text x={width / 2} y={height - 4} textAnchor="middle" fontSize="10" fill="rgb(var(--ink-soft))">
          {xLabel}
        </text>
      )}
      <text x={pad - 4} y={sy(yMax)} textAnchor="end" fontSize="9" fill="rgb(var(--ink-soft))">
        {yMax.toFixed(2)}
      </text>
    </svg>
  );
}

export function BarChart({ data, height = 200 }: { data: { label: string; value: number; color?: string }[]; height?: number }) {
  const width = 520;
  const pad = 36;
  const yMax = Math.max(1e-9, ...data.map((d) => d.value));
  const bw = (width - 2 * pad) / (data.length || 1);
  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full" role="img" aria-label="bar chart">
      <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="rgb(var(--border))" />
      {data.map((d, i) => {
        const h = ((d.value / yMax) * (height - 2 * pad)) || 0;
        const x = pad + i * bw + bw * 0.15;
        return (
          <g key={d.label}>
            <rect x={x} y={height - pad - h} width={bw * 0.7} height={h} rx={3} fill={d.color || "#5865f2"} />
            <text x={x + bw * 0.35} y={height - pad + 12} textAnchor="middle" fontSize="8" fill="rgb(var(--ink-soft))">
              {d.label.length > 8 ? d.label.slice(0, 7) + "…" : d.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
