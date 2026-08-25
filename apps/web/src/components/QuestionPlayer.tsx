"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Question, Provenance } from "@/lib/types";
import { EvidenceBadge } from "./EvidenceBadge";
import { SourceRef } from "./SourceRef";

interface SubmitResult {
  correct: boolean;
  score: number;
  explanation: string;
  correct_answer: unknown;
  matched?: string[];
  missing?: string[];
  detected_misconceptions: string[];
  why_wrong?: {
    what_this_suggests: string;
    missing_distinction: string;
    simple_correction: string;
    discriminating_question?: string;
    source_evidence: Provenance[];
  } | null;
  source_refs: Provenance[];
}

const CHOICE_TYPES = ["mcq", "prediction", "metric_diagnosis", "code_interpretation", "troubleshooting", "fill_fixme"];
const MULTI_TYPES = ["multi_select", "architecture"];
const TEXT_TYPES = ["short_answer", "free_response", "explain_back"];

export function QuestionPlayer({ question, onAnswered }: { question: Question; onAnswered?: (r: SubmitResult) => void }) {
  const [choice, setChoice] = useState<number | null>(null);
  const [choices, setChoices] = useState<number[]>([]);
  const [order, setOrder] = useState<number[]>(question.options.map((_, i) => i));
  const [text, setText] = useState("");
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [busy, setBusy] = useState(false);
  const start = useState(() => Date.now())[0];

  async function submit() {
    setBusy(true);
    let response: Record<string, unknown> = {};
    if (CHOICE_TYPES.includes(question.qtype)) response = { choice };
    else if (MULTI_TYPES.includes(question.qtype)) response = { choices };
    else if (question.qtype === "sequence") response = { order };
    else response = { text };
    try {
      const r = await api.post<SubmitResult>(`/questions/${question.id}/submit`, {
        response,
        latency_ms: Date.now() - start,
      });
      setResult(r);
      onAnswered?.(r);
    } finally {
      setBusy(false);
    }
  }

  const answered = !!result;

  const canSubmit = (() => {
    if (CHOICE_TYPES.includes(question.qtype)) return choice !== null;
    if (MULTI_TYPES.includes(question.qtype)) return choices.length > 0;
    if (question.qtype === "sequence") return true;
    return text.trim().length > 0;
  })();

  return (
    <div className="card">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <span className="chip">{question.module}</span>
        <span className="chip">{question.qtype}</span>
        <span className="chip">Bloom {question.bloom}</span>
        <EvidenceBadge type={question.evidence_type} />
      </div>
      <p className="font-medium">{question.prompt}</p>

      <div className="mt-3 space-y-2">
        {CHOICE_TYPES.includes(question.qtype) &&
          question.options.map((o, i) => (
            <button
              key={i}
              disabled={answered}
              onClick={() => setChoice(i)}
              className={`block w-full rounded-lg border px-3 py-2 text-left text-sm transition ${
                answered
                  ? i === (result?.correct_answer as number)
                    ? "border-green-500 bg-green-500/10"
                    : i === choice
                    ? "border-rose-500 bg-rose-500/10"
                    : "border-surface-border"
                  : choice === i
                  ? "border-brand bg-brand-soft"
                  : "border-surface-border hover:border-brand"
              }`}
            >
              {o}
            </button>
          ))}

        {MULTI_TYPES.includes(question.qtype) &&
          question.options.map((o, i) => (
            <label key={i} className="flex items-center gap-2 rounded-lg border border-surface-border px-3 py-2 text-sm">
              <input
                type="checkbox"
                disabled={answered}
                checked={choices.includes(i)}
                onChange={(e) => setChoices((c) => (e.target.checked ? [...c, i] : c.filter((x) => x !== i)))}
              />
              {o}
            </label>
          ))}

        {question.qtype === "sequence" && (
          <ol className="space-y-1">
            {order.map((idx, pos) => (
              <li key={idx} className="flex items-center gap-2 rounded-lg border border-surface-border px-3 py-2 text-sm">
                <span className="font-mono text-xs text-ink-soft">{pos + 1}.</span>
                <span className="flex-1">{question.options[idx]}</span>
                {!answered && (
                  <span className="flex gap-1">
                    <button
                      className="btn px-2 py-0.5"
                      onClick={() => pos > 0 && setOrder(swap(order, pos, pos - 1))}
                    >
                      ↑
                    </button>
                    <button
                      className="btn px-2 py-0.5"
                      onClick={() => pos < order.length - 1 && setOrder(swap(order, pos, pos + 1))}
                    >
                      ↓
                    </button>
                  </span>
                )}
              </li>
            ))}
          </ol>
        )}

        {TEXT_TYPES.includes(question.qtype) && (
          <textarea
            className="input"
            rows={4}
            disabled={answered}
            placeholder="Type your answer…"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        )}
      </div>

      {!answered ? (
        <button className="btn btn-primary mt-3" disabled={busy || !canSubmit} onClick={submit}>
          Submit
        </button>
      ) : (
        <div className="mt-4 space-y-3">
          <div className={`rounded-lg border p-3 text-sm ${result!.correct ? "border-green-500 bg-green-500/10" : "border-rose-500 bg-rose-500/10"}`}>
            <b>{result!.correct ? "Correct" : "Not quite"}</b> · score {Math.round(result!.score * 100)}%
            <p className="mt-1 text-ink-soft">{result!.explanation}</p>
            {result!.matched && result!.missing && (result!.missing.length > 0 || result!.matched.length > 0) && (
              <div className="mt-2 grid gap-1 text-xs">
                {result!.matched.length > 0 && <div>✓ Covered: {result!.matched.join("; ")}</div>}
                {result!.missing.length > 0 && <div>✗ Missing: {result!.missing.join("; ")}</div>}
              </div>
            )}
          </div>

          {result!.why_wrong && (
            <div className="rounded-lg border border-amber-500/40 p-3 text-sm">
              <div className="mb-1 font-semibold text-amber-500">Why am I wrong?</div>
              <p><b>What this suggests you believe:</b> {result!.why_wrong.what_this_suggests}</p>
              <p className="mt-1"><b>The missing distinction:</b> {result!.why_wrong.missing_distinction}</p>
              <p className="mt-1"><b>Simple correction:</b> {result!.why_wrong.simple_correction}</p>
              {result!.why_wrong.discriminating_question && (
                <p className="mt-1 italic">Try this: {result!.why_wrong.discriminating_question}</p>
              )}
            </div>
          )}

          {result!.source_refs.length > 0 && (
            <div>
              <div className="label mb-1">Source evidence</div>
              <SourceRef refs={result!.source_refs} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function swap<T>(arr: T[], i: number, j: number): T[] {
  const copy = [...arr];
  [copy[i], copy[j]] = [copy[j], copy[i]];
  return copy;
}
