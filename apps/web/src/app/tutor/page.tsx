"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { EvidenceType, Provenance } from "@/lib/types";
import { PageHeader } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import { SourceRef } from "@/components/SourceRef";

interface AskResponse {
  answer: string;
  intent: string;
  mode: string;
  depth: string;
  evidence_type: EvidenceType;
  citations: Provenance[];
  concepts: { slug: string; name: string }[];
  provider_disclosure: string | null;
  served_by: {
    provider: string;
    model: string;
    input_tokens: number;
    output_tokens: number;
    latency_ms: number;
    ttft_ms: number | null;
    tpot_ms: number | null;
    tokens_per_sec: number | null;
    trace_id: string;
  };
  session_id: number;
}

interface Msg {
  role: "learner" | "tutor";
  content: string;
  meta?: AskResponse;
}

const SUGGESTIONS = [
  "Explain the difference between open-box and closed-box evasion",
  "Compare model extraction and model inversion",
  "Why is defensive distillation not real robustness?",
  "Quiz me on membership inference",
];

export default function TutorPage() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [mode, setMode] = useState("course");
  const [depth, setDepth] = useState("engineer");
  const [engine, setEngine] = useState("offline");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [showServed, setShowServed] = useState<number | null>(null);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setBusy(true);
    setMessages((m) => [...m, { role: "learner", content: text }]);
    setInput("");
    try {
      const res = await api.post<AskResponse>("/tutor/ask", {
        question: text,
        mode,
        depth,
        engine,
        session_id: sessionId,
      });
      setSessionId(res.session_id);
      setMessages((m) => [...m, { role: "tutor", content: res.answer, meta: res }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "tutor", content: `Error: ${(e as Error).message}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="AI Tutor"
        subtitle="Source-grounded answers with evidence labels and citations. Works offline; connect OpenAI/NIM in settings."
      />

      <div className="mb-3 flex flex-wrap items-center gap-2 text-xs">
        <Toggle label="Mode" value={mode} setValue={setMode} options={[["course", "Course"], ["research", "Research"]]} />
        <Toggle
          label="Depth"
          value={depth}
          setValue={setDepth}
          options={[["school", "School"], ["engineer", "Engineer"], ["research", "Research"]]}
        />
        <Toggle label="Engine" value={engine} setValue={setEngine} options={[["offline", "Offline"], ["openai", "OpenAI"], ["nim", "NIM"]]} />
      </div>

      <div className="card mb-3 min-h-[45vh] space-y-4">
        {messages.length === 0 && (
          <div className="text-sm text-ink-soft">
            Ask anything about the course. Try:
            <div className="mt-2 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button key={s} className="chip hover:border-brand hover:text-brand" onClick={() => send(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "learner" ? "flex justify-end" : ""}>
            <div className={`max-w-[85%] rounded-xl border border-surface-border p-3 ${m.role === "learner" ? "bg-brand-soft" : "bg-surface"}`}>
              {m.meta && (
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <EvidenceBadge type={m.meta.evidence_type} />
                  {m.meta.concepts.map((c) => (
                    <span key={c.slug} className="chip">
                      ⬡ {c.name}
                    </span>
                  ))}
                </div>
              )}
              <div className="whitespace-pre-wrap text-sm leading-relaxed">{m.content}</div>
              {m.meta?.provider_disclosure && (
                <div className="mt-2 text-xs text-amber-500">{m.meta.provider_disclosure}</div>
              )}
              {m.meta && m.meta.citations.length > 0 && (
                <div className="mt-2">
                  <div className="label mb-1">Sources</div>
                  <SourceRef refs={m.meta.citations} />
                </div>
              )}
              {m.meta && (
                <div className="mt-2">
                  <button className="text-xs text-brand hover:underline" onClick={() => setShowServed(showServed === i ? null : i)}>
                    How this answer was served ▾
                  </button>
                  {showServed === i && (
                    <div className="mt-1 rounded-lg border border-surface-border p-2 font-mono text-[11px] text-ink-soft">
                      <div>Provider: {m.meta.served_by.provider}</div>
                      <div>Model: {m.meta.served_by.model}</div>
                      <div>Input tokens: {m.meta.served_by.input_tokens}</div>
                      <div>Output tokens: {m.meta.served_by.output_tokens}</div>
                      <div>Latency: {m.meta.served_by.latency_ms} ms</div>
                      {m.meta.served_by.tokens_per_sec != null && <div>Tokens/sec: {m.meta.served_by.tokens_per_sec}</div>}
                      <div>Trace: {m.meta.served_by.trace_id}</div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && <div className="text-sm text-ink-soft">Tutor is thinking…</div>}
      </div>

      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <input
          className="input"
          placeholder="Ask about evasion, extraction, poisoning, prompt injection…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button className="btn btn-primary" disabled={busy}>
          Send
        </button>
      </form>
    </div>
  );
}

function Toggle({
  label,
  value,
  setValue,
  options,
}: {
  label: string;
  value: string;
  setValue: (v: string) => void;
  options: [string, string][];
}) {
  return (
    <div className="flex items-center gap-1">
      <span className="label">{label}</span>
      <div className="flex overflow-hidden rounded-lg border border-surface-border">
        {options.map(([val, lbl]) => (
          <button
            key={val}
            className={`px-2 py-1 ${value === val ? "bg-brand text-white" : "hover:bg-surface-soft"}`}
            onClick={() => setValue(val)}
            type="button"
          >
            {lbl}
          </button>
        ))}
      </div>
    </div>
  );
}
