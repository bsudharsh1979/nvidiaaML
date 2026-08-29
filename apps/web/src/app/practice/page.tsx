"use client";

import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import type { Question } from "@/lib/types";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { QuestionPlayer } from "@/components/QuestionPlayer";

function PracticeInner() {
  const sp = useSearchParams();
  const concept = sp.get("concept") || undefined;
  const moduleSlug = sp.get("module") || undefined;
  const qs = new URLSearchParams();
  if (concept) qs.set("concept", concept);
  if (moduleSlug) qs.set("module", moduleSlug);
  qs.set("limit", "8");

  const { data, error, loading } = useApiData<{ questions: Question[]; count: number }>(
    () => api.get(`/questions/practice?${qs.toString()}`),
    [concept, moduleSlug]
  );
  const [idx, setIdx] = useState(0);
  const [correctCount, setCorrectCount] = useState(0);
  const [answeredCount, setAnsweredCount] = useState(0);

  if (loading) return <Loading what="practice set" />;
  if (error) return <ErrorBox error={error} />;
  if (!data || data.questions.length === 0)
    return (
      <div>
        <PageHeader title="Practice" />
        <div className="card text-sm text-ink-soft">No questions found. Try a different concept or module.</div>
      </div>
    );

  const q = data.questions[idx];
  const done = idx >= data.questions.length;

  return (
    <div>
      <PageHeader
        title="Practice"
        subtitle={
          concept
            ? `Focused on ${concept}. Adaptive: weak concepts come first.`
            : "Adaptive practice — your weakest concepts are prioritized."
        }
        right={
          <div className="text-sm text-ink-soft">
            {answeredCount}/{data.questions.length} answered · {correctCount} correct
          </div>
        }
      />
      {done ? (
        <div className="card">
          <h2 className="text-lg font-semibold">Session complete</h2>
          <p className="mt-1 text-sm text-ink-soft">
            You answered {answeredCount} questions and got {correctCount} correct. Misses became spaced-repetition
            reviews.
          </p>
          <div className="mt-3 flex gap-2">
            <button className="btn btn-primary" onClick={() => { setIdx(0); setCorrectCount(0); setAnsweredCount(0); }}>
              Practice again
            </button>
            <a className="btn" href="/review">Go to reviews</a>
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          <QuestionPlayer
            key={q.id}
            question={q}
            onAnswered={(r) => {
              setAnsweredCount((c) => c + 1);
              if (r.correct) setCorrectCount((c) => c + 1);
            }}
          />
          <div className="flex justify-between">
            <span className="text-sm text-ink-soft">
              Question {idx + 1} of {data.questions.length}
            </span>
            <button className="btn" onClick={() => setIdx((i) => i + 1)}>
              Next →
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default function PracticePage() {
  return (
    <Suspense fallback={<Loading what="practice" />}>
      <PracticeInner />
    </Suspense>
  );
}
