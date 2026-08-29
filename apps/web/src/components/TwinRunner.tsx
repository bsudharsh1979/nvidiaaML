"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import type { Twin } from "@/lib/types";
import { EvidenceBadge } from "./EvidenceBadge";
import { LineChart } from "./Chart";

type Outputs = Record<string, number>;

export function TwinRunner({ twin }: { twin: Twin }) {
  const initial = useMemo(() => {
    const o: Record<string, unknown> = {};
    for (const c of twin.controls) o[c.key] = c.default;
    return o;
  }, [twin]);

  const [inputs, setInputs] = useState<Record<string, unknown>>(initial);
  const [outputs, setOutputs] = useState<Outputs>({});
  const [notes, setNotes] = useState<string[]>([]);
  const [evidence, setEvidence] = useState("SIMULATED_RESULT");
  const [sweepKey, setSweepKey] = useState<string>("");
  const [sweep, setSweep] = useState<{ x: number[]; series: { name: string; values: number[] }[] } | null>(null);

  // Prediction capture (active learning)
  const [prediction, setPrediction] = useState("");
  const [predicted, setPredicted] = useState(false);

  useEffect(() => {
    setInputs(initial);
    setSweepKey(twin.controls.find((c) => c.type === "number")?.key || "");
  }, [initial, twin]);

  async function run() {
    const res = await api.post<{ outputs: Outputs; notes: string[]; evidence_type: string }>(
      `/twins/${twin.slug}/run`,
      { inputs, save: true }
    );
    setOutputs(res.outputs);
    setNotes(res.notes || []);
    setEvidence(res.evidence_type);
  }

  async function runSweep() {
    const ctrl = twin.controls.find((c) => c.key === sweepKey);
    if (!ctrl || ctrl.type !== "number") return;
    const lo = ctrl.min ?? 0;
    const hi = ctrl.max ?? 1;
    const values = Array.from({ length: 12 }, (_, i) => +(lo + ((hi - lo) * i) / 11).toFixed(4));
    const res = await api.post<{ x: number[]; series: Record<string, number[]> }>(`/twins/${twin.slug}/sweep`, {
      control: sweepKey,
      values,
      base_inputs: inputs,
    });
    setSweep({
      x: res.x,
      series: Object.entries(res.series)
        .filter(([, v]) => v.every((n) => Number.isFinite(n)))
        .slice(0, 4)
        .map(([name, values]) => ({ name, values })),
    });
  }

  function applyPreset(p: Record<string, unknown>) {
    setInputs((prev) => ({ ...prev, ...p }));
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
      {/* Controls */}
      <div className="card space-y-3">
        <div className="text-sm font-semibold">Controls</div>
        {twin.controls.map((c) => (
          <div key={c.key}>
            <div className="flex items-center justify-between">
              <label className="label">{c.label}</label>
              {c.type === "number" && (
                <span className="font-mono text-xs text-ink-soft">
                  {String(inputs[c.key])}
                  {c.unit ? ` ${c.unit}` : ""}
                </span>
              )}
            </div>
            {c.type === "number" && (
              <input
                type="range"
                className="w-full accent-[rgb(var(--brand))]"
                min={c.min}
                max={c.max}
                step={c.step}
                value={Number(inputs[c.key])}
                onChange={(e) => setInputs({ ...inputs, [c.key]: Number(e.target.value) })}
              />
            )}
            {c.type === "choice" && (
              <select
                className="input"
                value={String(inputs[c.key])}
                onChange={(e) => setInputs({ ...inputs, [c.key]: e.target.value })}
              >
                {c.options?.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            )}
            {c.type === "boolean" && (
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={Boolean(inputs[c.key])}
                  onChange={(e) => setInputs({ ...inputs, [c.key]: e.target.checked })}
                />
                {c.help}
              </label>
            )}
            {c.help && c.type !== "boolean" && <div className="mt-0.5 text-[11px] text-ink-soft">{c.help}</div>}
          </div>
        ))}
        <div className="flex flex-wrap gap-2 pt-1">
          <button className="btn btn-primary" onClick={run}>
            Run simulation
          </button>
        </div>
        {twin.presets?.length > 0 && (
          <div className="space-y-1 border-t border-surface-border pt-2">
            <div className="label">Presets</div>
            {twin.presets.map((p) => (
              <button
                key={p.name}
                className="btn w-full justify-start text-left"
                onClick={() => applyPreset(p.inputs)}
                title={p.description}
              >
                {p.name}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Output */}
      <div className="space-y-4">
        {/* Predict-first (active learning) */}
        {!predicted && (
          <div className="card border-brand/40">
            <div className="text-sm font-semibold">Predict first</div>
            <p className="mt-1 text-xs text-ink-soft">
              {twin.predict_prompt ||
                "Before running, jot what you expect to happen. Active learning beats passively watching."}
            </p>
            <textarea
              className="input mt-2"
              rows={2}
              placeholder="e.g. switching to a closed-box attack raises queries and detectability…"
              value={prediction}
              onChange={(e) => setPrediction(e.target.value)}
            />
            <button
              className="btn mt-2"
              onClick={async () => {
                setPredicted(true);
                if (prediction.trim())
                  await api.post(`/twins/predict`, {
                    twin_slug: twin.slug,
                    prompt: `Prediction for ${twin.title}`,
                    predicted: { text: prediction },
                    context: twin.slug,
                  });
              }}
            >
              Save prediction &amp; reveal
            </button>
          </div>
        )}

        <div className="card">
          <div className="mb-3 flex items-center justify-between">
            <div className="text-sm font-semibold">Result</div>
            <EvidenceBadge type={evidence as never} />
          </div>
          {Object.keys(outputs).length === 0 ? (
            <div className="text-sm text-ink-soft">Run the simulation to see metrics.</div>
          ) : (
            <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
              {twin.metrics.map((m) => (
                <div key={m.key} className="rounded-lg border border-surface-border p-3">
                  <div className="label">{m.label}</div>
                  <div className="mt-1 font-mono text-lg">
                    {outputs[m.key] != null ? String(outputs[m.key]) : "—"}
                    {m.unit ? <span className="ml-1 text-xs text-ink-soft">{m.unit}</span> : null}
                  </div>
                </div>
              ))}
            </div>
          )}
          {notes.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-ink-soft">
              {notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          )}
        </div>

        {/* Sweep chart */}
        <div className="card">
          <div className="mb-2 flex items-center gap-2">
            <div className="text-sm font-semibold">Sweep</div>
            <select className="input max-w-[220px] py-1" value={sweepKey} onChange={(e) => setSweepKey(e.target.value)}>
              {twin.controls
                .filter((c) => c.type === "number")
                .map((c) => (
                  <option key={c.key} value={c.key}>
                    {c.label}
                  </option>
                ))}
            </select>
            <button className="btn py-1" onClick={runSweep}>
              Plot
            </button>
            <EvidenceBadge type={"SIMULATED_RESULT"} />
          </div>
          {sweep ? (
            <LineChart x={sweep.x} series={sweep.series} xLabel={sweepKey} />
          ) : (
            <div className="text-xs text-ink-soft">Plot a control to see how metrics respond across its range.</div>
          )}
        </div>

        <div className="card text-xs text-ink-soft">
          <b>Teaching note.</b> {twin.teaching_notes}
        </div>
      </div>
    </div>
  );
}
