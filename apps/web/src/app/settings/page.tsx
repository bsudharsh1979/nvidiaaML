"use client";

import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface Providers {
  intelligence_and_research: { provider: string; state: string; connected: boolean; note: string }[];
  voice: { provider: string; connected: boolean; capabilities: string[] }[];
  tutor_engine: string;
  embedding_provider: string;
  database: string;
}

function StatePill({ state, connected }: { state: string; connected: boolean }) {
  const cls = connected
    ? "border-green-500 text-green-500"
    : state === "Not configured"
    ? "border-surface-border text-ink-soft"
    : "border-amber-500 text-amber-500";
  return <span className={`chip ${cls}`}>{state}</span>;
}

export default function SettingsPage() {
  const { data, error, loading } = useApiData<Providers>(() => api.get("/providers"));
  if (loading) return <Loading what="providers" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div>
      <PageHeader
        title="Providers & Settings"
        subtitle="The core experience runs fully offline. Optional providers light up when their API keys are set — and the app never silently switches providers."
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 font-semibold">Intelligence & research</h2>
          <ul className="space-y-2">
            {data.intelligence_and_research.map((p) => (
              <li key={p.provider} className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-medium">{p.provider}</div>
                  <div className="text-xs text-ink-soft">{p.note}</div>
                </div>
                <StatePill state={p.state} connected={p.connected} />
              </li>
            ))}
          </ul>
        </div>

        <div className="card">
          <h2 className="mb-3 font-semibold">Voice</h2>
          <ul className="space-y-2">
            {data.voice.map((p) => (
              <li key={p.provider} className="flex items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-medium capitalize">{p.provider.replace("_", " ")}</div>
                  <div className="text-xs text-ink-soft">{p.capabilities.join(" · ")}</div>
                </div>
                <StatePill state={p.connected ? "Connected" : "Not configured"} connected={p.connected} />
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-ink-soft">
            Without a voice key, the client falls back to the browser&apos;s built-in speech synthesis.
          </p>
        </div>
      </div>

      <div className="card mt-4">
        <h2 className="mb-2 font-semibold">Runtime</h2>
        <div className="grid grid-cols-3 gap-3 text-sm">
          <div>
            <div className="label">Tutor engine</div>
            <div className="font-mono">{data.tutor_engine}</div>
          </div>
          <div>
            <div className="label">Embeddings</div>
            <div className="font-mono">{data.embedding_provider}</div>
          </div>
          <div>
            <div className="label">Database</div>
            <div className="font-mono">{data.database}</div>
          </div>
        </div>
      </div>

      <div className="card mt-4 text-sm text-ink-soft">
        <b>Add API keys</b> to the API service&apos;s <code>.env</code> (see <code>.env.example</code>) to enable OpenAI/NIM
        tutoring, ElevenLabs/Sarvam voice, or Perplexity research. Then restart the API.
      </div>
    </div>
  );
}
