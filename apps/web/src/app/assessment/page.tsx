"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { SourceRef } from "@/components/SourceRef";
import type { Provenance } from "@/lib/types";

interface Scenario {
  id: string;
  title: string;
  workload: string;
  choices: { key: string; label: string }[];
  source_refs: Provenance[];
  concept_slugs: string[];
}
interface Levels {
  levels: { level: number; name: string; reached: boolean }[];
  current_level: number;
  avg_mastery: number;
}
interface ArenaResult {
  choice_correct: boolean;
  reasoning_score: number;
  total_score: number;
  matched_points: string[];
  missing_points: string[];
  choice_feedback: string;
  best_choice: string;
  source_refs: Provenance[];
}

export default function AssessmentPage() {
  const arena = useApiData<{ scenarios: Scenario[] }>(() => api.get("/assessment/arena"));
  const levels = useApiData<Levels>(() => api.get("/assessment/levels"));
  const [active, setActive] = useState<string | null>(null);
  const [choice, setChoice] = useState<string>("");
  const [justification, setJustification] = useState("");
  const [result, setResult] = useState<ArenaResult | null>(null);
  const [busy, setBusy] = useState(false);

  if (arena.loading) return <Loading what="assessment arena" />;
  if (arena.error) return <ErrorBox error={arena.error} />;

  const scenario = arena.data?.scenarios.find((s) => s.id === active);

  async function submit() {
    if (!scenario) return;
    setBusy(true);
    try {
      const r = await api.post<ArenaResult>("/assessment/arena/submit", {
        scenario_id: scenario.id,
        choice,
        justification,
      });
      setResult(r);
      levels.reload();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Assessment Arena"
        subtitle="Design-and-defend scenarios. The tutor grades your REASONING, not only the option you pick."
      />

      {levels.data && (
        <div className="card mb-4">
          <div className="mb-2 text-sm font-semibold">Mastery levels (transfer beyond recall)</div>
          <div className="flex flex-wrap gap-2">
            {levels.data.levels.map((l) => (
              <span key={l.level} className={`chip ${l.reached ? "border-green-500 text-green-500" : "opacity-60"}`}>
                {l.reached ? "✓" : "○"} L{l.level} {l.name}
              </span>
            ))}
          </div>
        </div>
      )}

      {!scenario ? (
        <div className="grid gap-3 md:grid-cols-2">
          {arena.data?.scenarios.map((s) => (
            <button
              key={s.id}
              className="card text-left transition hover:border-brand"
              onClick={() => {
                setActive(s.id);
                setChoice("");
                setJustification("");
                setResult(null);
              }}
            >
              <h2 className="font-semibold">{s.title}</h2>
              <p className="mt-1 text-sm text-ink-soft">{s.workload}</p>
            </button>
          ))}
        </div>
      ) : (
        <div className="space-y-4">
          <button className="btn" onClick={() => setActive(null)}>
            ← All scenarios
          </button>
          <div className="card">
            <h2 className="font-semibold">{scenario.title}</h2>
            <p className="mt-1 text-sm text-ink-soft">{scenario.workload}</p>
            <div className="mt-3 space-y-2">
              {scenario.choices.map((c) => (
                <button
                  key={c.key}
                  disabled={!!result}
                  onClick={() => setChoice(c.key)}
                  className={`block w-full rounded-lg border px-3 py-2 text-left text-sm ${
                    choice === c.key ? "border-brand bg-brand-soft" : "border-surface-border hover:border-brand"
                  } ${result && c.key === result.best_choice ? "border-green-500" : ""}`}
                >
                  {c.label}
                </button>
              ))}
            </div>
            <div className="mt-3">
              <label className="label">Defend your choice (this is what is graded most heavily)</label>
              <textarea
                className="input mt-1"
                rows={4}
                disabled={!!result}
                value={justification}
                onChange={(e) => setJustification(e.target.value)}
                placeholder="Explain the threat model, why your choice is strongest, and why the alternatives fail…"
              />
            </div>
            {!result ? (
              <button className="btn btn-primary mt-3" disabled={!choice || busy} onClick={submit}>
                Submit for grading
              </button>
            ) : (
              <div className="mt-4 space-y-3">
                <div className="rounded-lg border border-surface-border p-3 text-sm">
                  <div className="flex items-center gap-2">
                    <EvidenceBadge type="COURSE_SOURCE" />
                    <b>Total score {Math.round(result.total_score * 100)}%</b>
                    <span className="text-ink-soft">
                      (choice {result.choice_correct ? "✓" : "✗"} · reasoning {Math.round(result.reasoning_score * 100)}%)
                    </span>
                  </div>
                  <p className="mt-2">{result.choice_feedback}</p>
                  {result.matched_points.length > 0 && (
                    <p className="mt-2 text-xs">✓ You covered: {result.matched_points.join("; ")}</p>
                  )}
                  {result.missing_points.length > 0 && (
                    <p className="mt-1 text-xs">✗ You missed: {result.missing_points.join("; ")}</p>
                  )}
                </div>
                <SourceRef refs={result.source_refs} />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
