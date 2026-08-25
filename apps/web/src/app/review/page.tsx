"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface DueItem {
  id: number;
  concept_slug: string;
  concept_name: string;
  reason: string;
  reps: number;
  prompt: string;
  question?: { id: number; prompt: string; options: string[]; qtype: string } | null;
}

const GRADES: [number, string, string][] = [
  [1, "Again", "border-rose-500 text-rose-500"],
  [2, "Hard", "border-amber-500 text-amber-500"],
  [3, "Good", "border-lime-500 text-lime-500"],
  [4, "Easy", "border-green-500 text-green-500"],
];

export default function ReviewPage() {
  const { data, error, loading, reload } = useApiData<{ due: DueItem[]; count: number }>(() => api.get("/review/due"));
  const [revealed, setRevealed] = useState<Record<number, boolean>>({});
  const [graded, setGraded] = useState<Set<number>>(new Set());

  if (loading) return <Loading what="reviews" />;
  if (error) return <ErrorBox error={error} />;

  async function grade(id: number, g: number) {
    await api.post(`/review/${id}/grade`, { grade: g });
    setGraded((s) => new Set(s).add(id));
  }

  const remaining = (data?.due || []).filter((d) => !graded.has(d.id));

  return (
    <div>
      <PageHeader
        title="Review"
        subtitle="Spaced repetition (FSRS). Cards are generated from wrong answers, diagnostic gaps, and weak concepts."
        right={<span className="chip">{remaining.length} due</span>}
      />
      {remaining.length === 0 ? (
        <div className="card text-sm text-ink-soft">
          {data?.count ? "All caught up for now — nice." : "No reviews due. Answer questions in "}
          {!data?.count && (
            <Link href="/practice" className="text-brand hover:underline">
              Practice
            </Link>
          )}
          {!data?.count && " to generate review cards."}
        </div>
      ) : (
        <div className="space-y-4">
          {remaining.map((item) => (
            <div key={item.id} className="card">
              <div className="mb-1 flex items-center justify-between">
                <Link href={`/concepts/${item.concept_slug}`} className="font-semibold hover:text-brand">
                  {item.concept_name}
                </Link>
                <span className="chip">{item.reason}</span>
              </div>
              <p className="text-sm text-ink-soft">{item.question?.prompt || item.prompt || "Recall this concept."}</p>
              {!revealed[item.id] ? (
                <button className="btn mt-3" onClick={() => setRevealed((r) => ({ ...r, [item.id]: true }))}>
                  Reveal &amp; self-grade
                </button>
              ) : (
                <div className="mt-3">
                  <div className="mb-2 text-xs text-ink-soft">How well did you recall it?</div>
                  <div className="flex gap-2">
                    {GRADES.map(([g, label, cls]) => (
                      <button key={g} className={`btn ${cls}`} onClick={() => grade(item.id, g)}>
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
          <button className="btn" onClick={reload}>
            Refresh queue
          </button>
        </div>
      )}
    </div>
  );
}
