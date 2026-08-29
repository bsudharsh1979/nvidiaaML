"use client";

import { use, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface Step {
  kind: string;
  content?: string;
  concept?: string;
  prompt?: string;
  twin?: string;
  inputs?: Record<string, unknown>;
  concept_slugs?: string[];
}
interface Lesson {
  slug: string;
  module: string;
  title: string;
  summary: string;
  twin_slug?: string;
  steps: Step[];
  concepts: { slug: string; name: string; short_definition: string; twin_slug?: string }[];
}

const KIND_LABEL: Record<string, string> = {
  explain: "Explain",
  predict: "Predict",
  experiment: "Experiment",
  observe: "Observe",
  explain_back: "Explain back",
  diagnose: "Diagnose",
  practice: "Practice",
};

export default function LessonPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const { data, error, loading } = useApiData<Lesson>(() => api.get(`/lessons/${slug}`), [slug]);
  const [step, setStep] = useState(0);
  const [prediction, setPrediction] = useState("");
  const [teachBack, setTeachBack] = useState("");
  const [tbResult, setTbResult] = useState<{ correctly_explained: string[]; missing: string[]; quality: number } | null>(null);
  const [saved, setSaved] = useState(false);

  if (loading) return <Loading what="lesson" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  const s = data.steps[step];
  const pct = Math.round(((step + 1) / data.steps.length) * 100);

  async function savePrediction() {
    if (prediction.trim())
      await api.post("/twins/predict", {
        twin_slug: data!.twin_slug || data!.slug,
        prompt: s.prompt || "Prediction",
        predicted: { text: prediction },
        context: `lesson:${data!.slug}`,
      });
    setSaved(true);
  }

  async function submitTeachBack() {
    const concept = s.concept || data!.concepts[0]?.slug;
    if (!concept) return;
    const r = await api.post<{ correctly_explained: string[]; missing: string[]; quality: number }>("/tutor/teach-back", {
      concept_slug: concept,
      transcript: teachBack,
    });
    setTbResult(r);
  }

  return (
    <div>
      <PageHeader
        title={data.title}
        subtitle={data.summary}
        right={
          <Link href="/learn" className="btn">
            ← All lessons
          </Link>
        }
      />
      <div className="mb-4 h-2 w-full rounded bg-surface-border">
        <div className="h-2 rounded bg-brand transition-all" style={{ width: `${pct}%` }} />
      </div>

      <div className="card min-h-[260px]">
        <div className="mb-2 flex items-center gap-2">
          <span className="chip border-brand text-brand">{KIND_LABEL[s.kind] || s.kind}</span>
          <span className="text-xs text-ink-soft">
            Step {step + 1} / {data.steps.length}
          </span>
        </div>

        {s.content && <p className="text-sm leading-relaxed">{s.content}</p>}

        {s.kind === "predict" && (
          <div className="mt-3">
            <p className="text-sm font-medium">{s.prompt}</p>
            {!saved ? (
              <>
                <textarea className="input mt-2" rows={3} value={prediction} onChange={(e) => setPrediction(e.target.value)} placeholder="Write your prediction before revealing…" />
                <button className="btn btn-primary mt-2" onClick={savePrediction}>
                  Save prediction
                </button>
              </>
            ) : (
              <p className="mt-2 text-sm text-green-500">Prediction saved. Now run the experiment to compare.</p>
            )}
          </div>
        )}

        {s.kind === "experiment" && s.twin && (
          <div className="mt-3">
            <p className="text-sm">Run this scenario in the twin, then come back and compare with your prediction.</p>
            <Link href={`/twins/${s.twin}`} className="btn btn-primary mt-2">
              ◉ Open {s.twin}
            </Link>
          </div>
        )}

        {s.kind === "explain_back" && (
          <div className="mt-3">
            <p className="text-sm font-medium">{s.prompt}</p>
            <textarea className="input mt-2" rows={4} value={teachBack} onChange={(e) => setTeachBack(e.target.value)} placeholder="Teach it back in your own words…" />
            <button className="btn btn-primary mt-2" onClick={submitTeachBack}>
              Analyze my explanation
            </button>
            {tbResult && (
              <div className="mt-3 rounded-lg border border-surface-border p-3 text-sm">
                <div>Quality: {Math.round(tbResult.quality * 100)}%</div>
                {tbResult.correctly_explained.length > 0 && <div className="text-xs">✓ {tbResult.correctly_explained.join(", ")}</div>}
                {tbResult.missing.length > 0 && <div className="text-xs">✗ missing: {tbResult.missing.join(", ")}</div>}
              </div>
            )}
          </div>
        )}

        {s.kind === "practice" && (
          <div className="mt-3">
            <p className="text-sm">Cement it with a few targeted questions.</p>
            <Link href={`/practice?concept=${(s.concept_slugs || [])[0] || data.concepts[0]?.slug}`} className="btn btn-primary mt-2">
              ✎ Practice now
            </Link>
          </div>
        )}
      </div>

      <div className="mt-4 flex justify-between">
        <button className="btn" disabled={step === 0} onClick={() => { setStep((v) => v - 1); setSaved(false); setTbResult(null); }}>
          ← Back
        </button>
        {step < data.steps.length - 1 ? (
          <button className="btn btn-primary" onClick={() => { setStep((v) => v + 1); setSaved(false); setTbResult(null); }}>
            Next →
          </button>
        ) : (
          <Link href="/practice" className="btn btn-primary">
            Finish → Practice
          </Link>
        )}
      </div>
    </div>
  );
}
