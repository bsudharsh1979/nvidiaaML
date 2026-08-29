"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface LessonList {
  lessons: { slug: string; module: string; title: string; summary: string; twin_slug?: string; step_count: number }[];
}
interface DiagQ {
  id: number;
  prompt: string;
  options: string[];
  qtype: string;
  concept_slugs: string[];
  module: string;
}

function LearnInner() {
  const sp = useSearchParams();
  const [tab, setTab] = useState<"lessons" | "diagnostic">(sp.get("diagnostic") ? "diagnostic" : "lessons");
  const lessons = useApiData<LessonList>(() => api.get("/lessons"));

  return (
    <div>
      <PageHeader
        title="Learn"
        subtitle="Active lessons that make you predict before you observe — plus a diagnostic to personalize your path."
        right={
          <div className="flex overflow-hidden rounded-lg border border-surface-border text-sm">
            {(["lessons", "diagnostic"] as const).map((t) => (
              <button key={t} className={`px-3 py-1.5 capitalize ${tab === t ? "bg-brand text-white" : ""}`} onClick={() => setTab(t)}>
                {t}
              </button>
            ))}
          </div>
        }
      />
      {tab === "lessons" ? (
        lessons.loading ? (
          <Loading what="lessons" />
        ) : lessons.error ? (
          <ErrorBox error={lessons.error} />
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {lessons.data?.lessons.map((l) => (
              <Link key={l.slug} href={`/learn/${l.slug}`} className="card transition hover:border-brand">
                <span className="chip">{l.module}</span>
                <h2 className="mt-2 font-semibold">{l.title}</h2>
                <p className="mt-1 text-sm text-ink-soft">{l.summary}</p>
                <p className="mt-2 text-xs text-ink-soft">{l.step_count} steps · active learning</p>
              </Link>
            ))}
          </div>
        )
      ) : (
        <Diagnostic />
      )}
    </div>
  );
}

function Diagnostic() {
  const { data, error, loading } = useApiData<{ questions: DiagQ[]; covers_concepts: string[] }>(() => api.get("/diagnostic"));
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<{ heatmap: { name: string; score: number; family: string }[]; recommended_30_minutes: { minutes: number; detail: string; twin_slug?: string }[] } | null>(null);
  const [busy, setBusy] = useState(false);

  if (loading) return <Loading what="diagnostic" />;
  if (error) return <ErrorBox error={error} />;
  if (!data || data.questions.length === 0) return <div className="card text-sm text-ink-soft">No diagnostic questions available.</div>;

  async function submit() {
    setBusy(true);
    try {
      const payload = {
        answers: Object.entries(answers).map(([qid, choice]) => ({ question_id: Number(qid), response: { choice } })),
      };
      setResult(await api.post("/diagnostic/submit", payload));
    } finally {
      setBusy(false);
    }
  }

  if (result) {
    return (
      <div className="space-y-4">
        <div className="card">
          <h2 className="mb-2 font-semibold">Your mastery heatmap</h2>
          <div className="space-y-1">
            {result.heatmap.map((h) => (
              <div key={h.name} className="flex items-center gap-2 text-sm">
                <span className="w-56 truncate">{h.name}</span>
                <div className="h-2 flex-1 rounded bg-surface-border">
                  <div className="h-2 rounded bg-brand" style={{ width: `${Math.round(h.score * 100)}%` }} />
                </div>
                <span className="w-10 text-right font-mono text-xs">{Math.round(h.score * 100)}%</span>
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <h2 className="mb-2 font-semibold">Recommended next 30 minutes</h2>
          <ol className="space-y-2 text-sm">
            {result.recommended_30_minutes.map((p, i) => (
              <li key={i} className="rounded-lg border border-surface-border p-2">
                <span className="chip">{p.minutes} min</span> {p.detail}{" "}
                {p.twin_slug && (
                  <Link href={`/twins/${p.twin_slug}`} className="text-brand hover:underline">
                    Open twin →
                  </Link>
                )}
              </li>
            ))}
          </ol>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-ink-soft">Answer what you can — skips are fine. This adapts your path.</p>
      {data.questions.map((q, i) => (
        <div key={q.id} className="card">
          <div className="mb-1 flex items-center gap-2">
            <span className="chip">{q.module}</span>
            <span className="text-xs text-ink-soft">Q{i + 1}</span>
          </div>
          <p className="font-medium">{q.prompt}</p>
          <div className="mt-2 space-y-1">
            {q.options.map((o, oi) => (
              <button
                key={oi}
                className={`block w-full rounded-lg border px-3 py-2 text-left text-sm ${
                  answers[q.id] === oi ? "border-brand bg-brand-soft" : "border-surface-border hover:border-brand"
                }`}
                onClick={() => setAnswers((a) => ({ ...a, [q.id]: oi }))}
              >
                {o}
              </button>
            ))}
          </div>
        </div>
      ))}
      <button className="btn btn-primary" onClick={submit} disabled={busy || Object.keys(answers).length === 0}>
        See my results
      </button>
    </div>
  );
}

export default function LearnPage() {
  return (
    <Suspense fallback={<Loading what="learn" />}>
      <LearnInner />
    </Suspense>
  );
}
