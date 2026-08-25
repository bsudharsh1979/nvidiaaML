"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";

interface SourceList {
  modules: Record<string, { id: number; filename: string; title: string; source_type: string; cell_count: number }[]>;
  total: number;
}
interface Cell {
  cell_index: number;
  cell_type: string;
  section: string;
  source: string;
  outputs: { type: string; text: string }[];
  has_stored_output: boolean;
  signals: Record<string, unknown>;
}
interface Artifact {
  id: number;
  filename: string;
  title: string;
  module: string;
  cells: Cell[];
}

const TABS = ["Code", "Plain English", "Line by line", "Why this exists", "What should happen", "How to verify", "Common failure"];

function NotebooksInner() {
  const sp = useSearchParams();
  const fileParam = sp.get("file");
  const cellParam = sp.get("cell");
  const { data, error, loading } = useApiData<SourceList>(() => api.get("/sources"));
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const notebooks = useMemo(() => {
    if (!data) return [];
    return Object.values(data.modules)
      .flat()
      .filter((a) => a.source_type === "notebook");
  }, [data]);

  useEffect(() => {
    if (fileParam && notebooks.length) {
      const match = notebooks.find((n) => n.filename === fileParam);
      if (match) setSelectedId(match.id);
    } else if (notebooks.length && selectedId == null) {
      setSelectedId(notebooks[0].id);
    }
  }, [fileParam, notebooks, selectedId]);

  if (loading) return <Loading what="notebooks" />;
  if (error) return <ErrorBox error={error} />;

  return (
    <div>
      <PageHeader
        title="Notebook Studio"
        subtitle="Every notebook, every cell — preserved verbatim and never executed. Explanations are generated on demand, grounded in the cell."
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
        {selectedId != null && <NotebookView id={selectedId} focusCell={cellParam ? Number(cellParam) : null} />}
      </div>
    </div>
  );
}

function NotebookView({ id, focusCell }: { id: number; focusCell: number | null }) {
  const { data, error, loading } = useApiData<Artifact>(() => api.get(`/sources/artifact/${id}`), [id]);
  useEffect(() => {
    if (focusCell != null) {
      const el = document.getElementById(`cell-${focusCell}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [focusCell, data]);

  if (loading) return <Loading what="cells" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div className="space-y-3">
      <div className="card">
        <h2 className="font-semibold">{data.filename}</h2>
        <p className="text-xs text-ink-soft">{data.module} · {data.cells.length} cells</p>
      </div>
      {data.cells.map((c) => (
        <CellView key={c.cell_index} file={data.filename} cell={c} highlight={focusCell === c.cell_index} />
      ))}
    </div>
  );
}

function CellView({ file, cell, highlight }: { file: string; cell: Cell; highlight: boolean }) {
  const [tab, setTab] = useState(cell.cell_type === "code" ? "Code" : "Plain English");
  const [gen, setGen] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const sensitive = (cell.signals?.contains_sensitive_commands as string[] | undefined) || [];

  async function loadTab(t: string) {
    setTab(t);
    if (t === "Code" || gen[t]) return;
    setBusy(true);
    const prompts: Record<string, string> = {
      "Plain English": "Explain in plain English what this notebook cell does",
      "Line by line": "Explain this notebook cell line by line",
      "Why this exists": "Why does this cell exist in the lab? What is its pedagogical purpose?",
      "What should happen": "What should happen when this cell runs (expected result)?",
      "How to verify": "How would a learner verify this cell worked correctly?",
      "Common failure": "What are common failures or mistakes with this cell and how to fix them?",
    };
    try {
      const r = await api.post<{ answer: string }>("/tutor/ask", {
        question: `${prompts[t]}. Cell from ${file}:\n\n${cell.source.slice(0, 1500)}`,
        mode: "course",
        depth: "engineer",
      });
      setGen((g) => ({ ...g, [t]: r.answer }));
    } catch (e) {
      setGen((g) => ({ ...g, [t]: `Could not generate: ${(e as Error).message}` }));
    } finally {
      setBusy(false);
    }
  }

  const tabs = cell.cell_type === "code" ? TABS : ["Plain English", "Why this exists"];

  return (
    <div id={`cell-${cell.cell_index}`} className={`card ${highlight ? "ring-2 ring-brand" : ""}`}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="chip">[{cell.cell_index}] {cell.cell_type}</span>
        {cell.section && <span className="chip">{cell.section}</span>}
        {sensitive.length > 0 && <span className="chip border-rose-500/50 text-rose-500">⚠ not executed: {sensitive.join(", ")}</span>}
      </div>

      <div className="mb-2 flex flex-wrap gap-1">
        {tabs.map((t) => (
          <button key={t} className={`chip ${tab === t ? "border-brand text-brand" : ""}`} onClick={() => loadTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === "Code" ? (
        <pre className="overflow-x-auto rounded-lg bg-surface p-3 font-mono text-xs">{cell.source}</pre>
      ) : cell.cell_type !== "code" && tab === "Plain English" && !gen[tab] ? (
        <div className="whitespace-pre-wrap text-sm">{cell.source}</div>
      ) : (
        <div className="whitespace-pre-wrap rounded-lg bg-surface p-3 text-sm">
          {busy && !gen[tab] ? "Generating (grounded in this cell)…" : gen[tab] || "Click to generate."}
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
