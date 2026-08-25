import type { EvidenceType } from "@/lib/types";

const MAP: Record<EvidenceType, { label: string; className: string; dot: string }> = {
  COURSE_SOURCE: { label: "NVIDIA COURSE SOURCE", className: "border-blue-500/40 text-blue-500", dot: "🔵" },
  EXPECTED_RESULT: { label: "EXPECTED RESULT", className: "border-amber-500/40 text-amber-500", dot: "🟠" },
  SIMULATED_RESULT: { label: "SIMULATION", className: "border-purple-500/40 text-purple-500", dot: "🟣" },
  ACTUAL_RUN: { label: "ACTUAL RUN", className: "border-green-500/40 text-green-500", dot: "🟢" },
  TUTOR_INTERPRETATION: { label: "TUTOR INTERPRETATION", className: "border-teal-500/40 text-teal-500", dot: "🟦" },
  EXTERNAL_RESEARCH: { label: "EXTERNAL RESEARCH", className: "border-rose-500/40 text-rose-500", dot: "🔴" },
};

export function EvidenceBadge({ type }: { type: EvidenceType }) {
  const m = MAP[type] ?? MAP.TUTOR_INTERPRETATION;
  return (
    <span
      className={`chip font-mono uppercase tracking-wide ${m.className}`}
      title="Evidence classification — simulations are never shown as measurements."
    >
      <span aria-hidden>{m.dot}</span>
      {m.label}
    </span>
  );
}
