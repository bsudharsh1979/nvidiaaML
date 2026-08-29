"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";

interface Node {
  id: string;
  label: string;
  family: string;
  twin_slug?: string | null;
}
interface Edge {
  source: string;
  target: string;
  relation: string;
}

const FAMILY_COLORS: Record<string, string> = {
  Foundations: "#5865f2",
  Evasion: "#ef4444",
  Extraction: "#f59e0b",
  Privacy: "#a855f7",
  Poisoning: "#22c55e",
  "LLM Security": "#14b8a6",
  Defense: "#3b82f6",
  Tooling: "#8b949e",
  Optimization: "#ec4899",
};

export function ConceptGraph({ nodes, edges }: { nodes: Node[]; edges: Edge[] }) {
  const router = useRouter();
  const [selected, setSelected] = useState<string | null>(null);

  // Deterministic layout: families around a circle, nodes clustered per family.
  const positions = useMemo(() => {
    const families = Array.from(new Set(nodes.map((n) => n.family)));
    const W = 760;
    const H = 620;
    const cx = W / 2;
    const cy = H / 2;
    const R = 230;
    const pos: Record<string, { x: number; y: number }> = {};
    families.forEach((fam, fi) => {
      const angle = (fi / families.length) * Math.PI * 2;
      const fx = cx + R * Math.cos(angle);
      const fy = cy + R * Math.sin(angle);
      const members = nodes.filter((n) => n.family === fam);
      members.forEach((n, mi) => {
        const a2 = (mi / Math.max(1, members.length)) * Math.PI * 2;
        const r2 = 32 + members.length * 6;
        pos[n.id] = { x: fx + r2 * Math.cos(a2), y: fy + r2 * Math.sin(a2) };
      });
    });
    return { pos, W, H };
  }, [nodes]);

  const neighbors = useMemo(() => {
    if (!selected) return new Set<string>();
    const s = new Set<string>();
    edges.forEach((e) => {
      if (e.source === selected) s.add(e.target);
      if (e.target === selected) s.add(e.source);
    });
    return s;
  }, [selected, edges]);

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <div className="card overflow-hidden">
        <svg viewBox={`0 0 ${positions.W} ${positions.H}`} className="w-full">
          {edges.map((e, i) => {
            const a = positions.pos[e.source];
            const b = positions.pos[e.target];
            if (!a || !b) return null;
            const active = selected && (e.source === selected || e.target === selected);
            return (
              <line
                key={i}
                x1={a.x}
                y1={a.y}
                x2={b.x}
                y2={b.y}
                stroke={active ? "rgb(var(--brand))" : "rgb(var(--border))"}
                strokeWidth={active ? 1.6 : 0.6}
                opacity={selected && !active ? 0.15 : 0.7}
              />
            );
          })}
          {nodes.map((n) => {
            const p = positions.pos[n.id];
            if (!p) return null;
            const isSel = selected === n.id;
            const isNeighbor = neighbors.has(n.id);
            const dim = selected && !isSel && !isNeighbor;
            return (
              <g
                key={n.id}
                transform={`translate(${p.x},${p.y})`}
                className="cursor-pointer"
                onMouseEnter={() => setSelected(n.id)}
                onClick={() => router.push(`/concepts/${n.id}`)}
                opacity={dim ? 0.25 : 1}
              >
                <circle r={isSel ? 8 : 5} fill={FAMILY_COLORS[n.family] || "#8b949e"} stroke="white" strokeWidth={isSel ? 1.5 : 0.5} />
                {(isSel || isNeighbor || !selected) && (
                  <text x={9} y={3} fontSize="8.5" fill="rgb(var(--ink))">
                    {n.label.length > 22 ? n.label.slice(0, 21) + "…" : n.label}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
      <div className="card">
        <div className="mb-2 text-sm font-semibold">Legend</div>
        <ul className="space-y-1 text-xs">
          {Object.entries(FAMILY_COLORS).map(([fam, color]) => (
            <li key={fam} className="flex items-center gap-2">
              <span className="inline-block h-3 w-3 rounded-full" style={{ background: color }} />
              {fam}
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-ink-soft">
          Hover to highlight relationships; click a node to open the concept (definition, 3 depths, prerequisites, source,
          twin, quiz).
        </p>
      </div>
    </div>
  );
}
