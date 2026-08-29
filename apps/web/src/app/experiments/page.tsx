"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";

interface Experiment {
  id: number;
  name: string;
  kind: string;
  metrics: Record<string, number | string>;
  metadata: Record<string, unknown>;
  evidence_type: string;
}
interface Comparison {
  a: { id: number; name: string };
  b: { id: number; name: string };
  deltas: { metric: string; a: number; b: number; delta: number; pct_change: number | null; better: string | null }[];
  confounders: string[];
  caveat: string;
}

const SAMPLE = JSON.stringify(
  [
    { name: "cw_bf16", attack: "cw", epsilon: 0.05, attack_success_rate: 0.91, l2: 0.42, queries: 0, gpu_count: 1 },
    { name: "hsj_labelonly", attack: "hopskipjump", epsilon: 0.1, attack_success_rate: 0.74, l2: 1.6, queries: 8200, gpu_count: 1 },
  ],
  null,
  2
);

export default function ExperimentsPage() {
  const list = useApiData<{ experiments: Experiment[] }>(() => api.get("/experiments"));
  const [name, setName] = useState("My attack run");
  const [format, setFormat] = useState("json");
  const [content, setContent] = useState(SAMPLE);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [selA, setSelA] = useState<number | null>(null);
  const [selB, setSelB] = useState<number | null>(null);
  const [cmp, setCmp] = useState<Comparison | null>(null);
  const [explain, setExplain] = useState<Record<string, unknown> | null>(null);

  async function doImport() {
    setBusy(true);
    setMsg("");
    try {
      const r = await api.post<{ imported: number }>("/experiments/import", { name, content, source_format: format });
      setMsg(`Imported ${r.imported} run(s) as ACTUAL_RUN.`);
      list.reload();
    } catch (e) {
      setMsg(`Error: ${(e as Error).message}`);
    } finally {
      setBusy(false);
    }
  }

  async function doCompare() {
    if (selA == null || selB == null) return;
    setCmp(await api.post<Comparison>("/experiments/compare", { a_id: selA, b_id: selB }));
  }

  return (
    <div>
      <PageHeader
        title="Experiments"
        subtitle="Import real attack telemetry (JSON/CSV/ART) as ACTUAL_RUN, then compare with confounder detection. Simulations are never mixed in."
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-2 font-semibold">Import a real run</h2>
          <div className="grid gap-2">
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" />
            <select className="input" value={format} onChange={(e) => setFormat(e.target.value)}>
              <option value="json">JSON</option>
              <option value="csv">CSV</option>
            </select>
            <textarea className="input font-mono text-xs" rows={8} value={content} onChange={(e) => setContent(e.target.value)} />
            <button className="btn btn-primary" onClick={doImport} disabled={busy}>
              Import as ACTUAL_RUN
            </button>
            {msg && <div className="text-xs text-ink-soft">{msg}</div>}
          </div>
        </div>

        <div className="card">
          <h2 className="mb-2 font-semibold">Comparison workbench</h2>
          {list.loading ? (
            <Loading what="experiments" />
          ) : list.error ? (
            <ErrorBox error={list.error} />
          ) : (list.data?.experiments.length ?? 0) === 0 ? (
            <p className="text-sm text-ink-soft">Import at least two runs to compare.</p>
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-2">
                <select
                  className="input"
                  value={selA ?? ""}
                  onChange={(e) => setSelA(e.target.value ? Number(e.target.value) : null)}
                >
                  <option value="">Run A</option>
                  {list.data!.experiments.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.name}
                    </option>
                  ))}
                </select>
                <select
                  className="input"
                  value={selB ?? ""}
                  onChange={(e) => setSelB(e.target.value ? Number(e.target.value) : null)}
                >
                  <option value="">Run B</option>
                  {list.data!.experiments.map((e) => (
                    <option key={e.id} value={e.id}>
                      {e.name}
                    </option>
                  ))}
                </select>
              </div>
              <button className="btn btn-primary" onClick={doCompare} disabled={selA == null || selB == null}>
                Compare
              </button>
            </div>
          )}
          {cmp && (
            <div className="mt-3 space-y-2 text-sm">
              {cmp.confounders.length > 0 && (
                <div className="rounded-lg border border-amber-500/50 p-2 text-xs text-amber-500">
                  <b>Confounders detected:</b>
                  <ul className="ml-4 list-disc">
                    {cmp.confounders.map((c, i) => (
                      <li key={i}>{c}</li>
                    ))}
                  </ul>
                </div>
              )}
              <table className="w-full text-left text-xs">
                <thead className="text-ink-soft">
                  <tr>
                    <th className="py-1">Metric</th>
                    <th>A</th>
                    <th>B</th>
                    <th>Δ</th>
                  </tr>
                </thead>
                <tbody>
                  {cmp.deltas.map((d) => (
                    <tr key={d.metric} className="border-t border-surface-border">
                      <td className="py-1">{d.metric}</td>
                      <td>{d.a}</td>
                      <td>{d.b}</td>
                      <td className={d.better === "b" ? "text-green-500" : d.better === "a" ? "text-rose-500" : ""}>
                        {d.delta > 0 ? "+" : ""}
                        {d.delta}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="text-[11px] text-ink-soft">{cmp.caveat}</p>
            </div>
          )}
        </div>
      </div>

      <div className="mt-4">
        <h2 className="mb-2 font-semibold">Imported runs</h2>
        {(list.data?.experiments.length ?? 0) === 0 ? (
          <div className="card text-sm text-ink-soft">No imports yet.</div>
        ) : (
          <div className="grid gap-2 md:grid-cols-2">
            {list.data!.experiments.map((e) => (
              <div key={e.id} className="card">
                <div className="flex items-center justify-between">
                  <span className="font-medium">{e.name}</span>
                  <EvidenceBadge type="ACTUAL_RUN" />
                </div>
                <div className="mt-1 font-mono text-xs text-ink-soft">
                  {Object.entries(e.metrics)
                    .map(([k, v]) => `${k}=${v}`)
                    .join("  ")}
                </div>
                <button
                  className="mt-2 text-xs text-brand hover:underline"
                  onClick={async () => setExplain(await api.get(`/experiments/${e.id}/explain`))}
                >
                  Explain this experiment →
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {explain && (
        <div className="card mt-4 text-sm">
          <div className="mb-2 flex items-center gap-2">
            <h3 className="font-semibold">Experiment explainer</h3>
            <EvidenceBadge type="ACTUAL_RUN" />
          </div>
          <pre className="overflow-x-auto whitespace-pre-wrap text-xs">{JSON.stringify(explain, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}
