"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { WalkthroughPlayer } from "@/components/WalkthroughPlayer";

interface NotebookList {
  notebooks: { id: string; filename: string; title: string; module: string; cell_count: number }[];
  total: number;
}
interface Insights {
  plain: string;
  why: string;
  business: string;
  should: string;
  verify: string;
  failure: string;
}
interface Cell {
  id: string;
  cell_index: number;
  cell_type: string;
  section: string;
  source: string;
  outputs: { type: string; text: string }[];
  has_stored_output: boolean;
  signals: Record<string, unknown>;
  insights: Insights;
  never_execute: boolean;
  never_execute_banner: string | null;
}
interface Artifact {
  id: string;
  filename: string;
  title: string;
  module: string;
  business_impact?: string;
  cells: Cell[];
}

const CODE_TABS = [
  { id: "code", label: "Code" },
  { id: "plain", label: "Plain" },
  { id: "why", label: "Why" },
  { id: "business", label: "Business impact" },
  { id: "should", label: "What should happen" },
  { id: "verify", label: "How to verify" },
  { id: "failure", label: "Common failure" },
] as const;

function NotebooksInner() {
  const sp = useSearchParams();
  const fileParam = sp.get("file");
  const cellParam = sp.get("cell");
  const walkParam = sp.get("walkthrough");
  const { data, error, loading } = useApiData<NotebookList>(() => api.get("/notebooks"));
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [walkOpen, setWalkOpen] = useState(walkParam === "1");
  const [range, setRange] = useState<{ start: number | null; end: number | null }>({ start: null, end: null });

  const notebooks = useMemo(() => data?.notebooks || [], [data]);

  useEffect(() => {
    if (fileParam && notebooks.length) {
      const match = notebooks.find((n) => n.filename === fileParam || n.id === fileParam);
      if (match) setSelectedId(match.id);
    } else if (notebooks.length && selectedId == null) {
      const flag = notebooks.find((n) => n.filename === "1_evasion-open-box.ipynb");
      setSelectedId((flag || notebooks[0]).id);
    }
  }, [fileParam, notebooks, selectedId]);

  if (loading) return <Loading what="notebooks" />;
  if (error) return <ErrorBox error={error} />;

  return (
    <div>
      <PageHeader
        title="Notebook Studio"
        subtitle="Every notebook, every cell — preserved verbatim and never executed. Insight tabs and audio lectures are original teaching text, not NVIDIA's script."
        right={
          <button className="btn btn-primary" data-testid="open-walkthrough" onClick={() => setWalkOpen(true)}>
            Audio lecture
          </button>
        }
      />
      <div className="grid gap-4 lg:grid-cols-[240px_1fr]">
        <div className="card max-h-[75vh] space-y-1 overflow-y-auto">
          {notebooks.map((n) => (
            <button
              key={n.id}
              className={`block w-full rounded-lg px-2 py-1.5 text-left text-xs ${
                selectedId === n.id ? "bg-brand text-white" : "hover:bg-surface"
              }`}
              onClick={() => setSelectedId(n.id)}
            >
              {n.filename} <span className="opacity-60">({n.cell_count})</span>
            </button>
          ))}
        </div>
        {selectedId != null && (
          <NotebookView
            id={selectedId}
            focusCell={cellParam ? Number(cellParam) : null}
            range={range}
            walkOpen={walkOpen}
            onRange={setRange}
            onCloseWalk={() => setWalkOpen(false)}
          />
        )}
      </div>
    </div>
  );
}

function NotebookView({
  id,
  focusCell,
  range,
  walkOpen,
  onRange,
  onCloseWalk,
}: {
  id: string;
  focusCell: number | null;
  range: { start: number | null; end: number | null };
  walkOpen: boolean;
  onRange: (r: { start: number | null; end: number | null }) => void;
  onCloseWalk: () => void;
}) {
  const { data, error, loading } = useApiData<Artifact>(() => api.get(`/notebooks/${id}`), [id]);
  useEffect(() => {
    if (focusCell != null) {
      const el = document.getElementById(`cell-${focusCell}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [focusCell, data]);

  useEffect(() => {
    if (range.start != null) {
      const el = document.getElementById(`cell-${range.start}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [range.start]);

  if (loading) return <Loading what="cells" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div className="space-y-3">
      <div className="card">
        <h2 className="font-semibold">{data.filename}</h2>
        <p className="text-xs text-ink-soft">
          {data.module} · {data.cells.length} cells · id {data.id.slice(0, 10)}…
        </p>
        {data.business_impact && <p className="mt-2 text-sm">{data.business_impact}</p>}
      </div>
      {data.cells.map((c) => {
        const narrating =
          range.start != null && range.end != null && c.cell_index >= range.start && c.cell_index <= range.end;
        return (
          <CellView
            key={c.cell_index}
            cell={c}
            highlight={focusCell === c.cell_index || narrating}
            narrating={narrating}
          />
        );
      })}
      {walkOpen && (
        <WalkthroughPlayer
          notebookId={id}
          onRange={(start, end) => onRange({ start, end })}
          onClose={onCloseWalk}
        />
      )}
    </div>
  );
}

function CellView({ cell, highlight, narrating }: { cell: Cell; highlight: boolean; narrating: boolean }) {
  const [tab, setTab] = useState(cell.cell_type === "code" ? "code" : "plain");
  const tabs = cell.cell_type === "code" ? CODE_TABS : CODE_TABS.filter((t) => t.id !== "code");

  return (
    <div
      id={`cell-${cell.cell_index}`}
      className={`card ${highlight ? "ring-2 ring-brand" : ""} ${narrating ? "bg-brand/5" : ""}`}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="chip">
          [{cell.cell_index}] {cell.cell_type}
        </span>
        {cell.section && <span className="chip">{cell.section}</span>}
        {narrating && <span className="chip border-brand text-brand">narrating this stage</span>}
        {cell.never_execute && (
          <span className="chip border-rose-500/50 text-rose-500">{cell.never_execute_banner || "never_execute"}</span>
        )}
      </div>

      <div className="mb-2 flex flex-wrap gap-1">
        {tabs.map((t) => (
          <button key={t.id} className={`chip ${tab === t.id ? "border-brand text-brand" : ""}`} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === "code" ? (
        <pre className="overflow-x-auto rounded-lg bg-surface p-3 font-mono text-xs">{cell.source}</pre>
      ) : tab === "plain" && cell.cell_type !== "code" ? (
        <div className="whitespace-pre-wrap text-sm">{cell.source}</div>
      ) : (
        <div className="whitespace-pre-wrap rounded-lg bg-surface p-3 text-sm">
          {cell.insights[tab as keyof Insights] || cell.source}
        </div>
      )}

      {cell.outputs.length > 0 && (
        <div className="mt-3">
          <div className="mb-1 flex items-center gap-2">
            <span className="label">Stored output</span>
            <EvidenceBadge type="COURSE_SOURCE" />
          </div>
          {cell.outputs.map((o, i) => (
            <pre key={i} className="overflow-x-auto rounded-lg bg-surface p-2 font-mono text-[11px]">
              {o.text.slice(0, 1500)}
            </pre>
          ))}
        </div>
      )}
      {cell.cell_type === "code" && (
        <div className="mt-2 flex items-center gap-2 text-[11px] text-ink-soft">
          <span>Expected behavior</span>
          <EvidenceBadge type="EXPECTED_RESULT" />
        </div>
      )}
    </div>
  );
}

export default function NotebooksPage() {
  return (
    <Suspense fallback={<Loading what="notebooks" />}>
      <NotebooksInner />
    </Suspense>
  );
}
