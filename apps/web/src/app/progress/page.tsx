"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Stat, Loading, ErrorBox, useApiData } from "@/components/ui";
import { BarChart } from "@/components/Chart";

interface Home {
  overall_mastery: number;
  assessment_readiness: number;
  reviews_due_today: number;
  attempts: number;
  misconception_count: number;
  misconceptions: string[];
  concept_heatmap: { concept_slug: string; name: string; family: string; mastery: number }[];
}
interface Cost {
  by_provider: Record<string, { calls: number; input_tokens: number; output_tokens: number; cost_usd: number }>;
  total_input_tokens: number;
  total_output_tokens: number;
  total_cost_usd: number;
}

export default function ProgressPage() {
  const home = useApiData<Home>(() => api.get("/progress/home"));
  const cost = useApiData<Cost>(() => api.get("/progress/cost"));

  if (home.loading) return <Loading what="progress" />;
  if (home.error) return <ErrorBox error={home.error} />;
  if (!home.data) return null;

  const byFamily: Record<string, { sum: number; n: number }> = {};
  home.data.concept_heatmap.forEach((c) => {
    const f = byFamily[c.family] || { sum: 0, n: 0 };
    f.sum += c.mastery;
    f.n += 1;
    byFamily[c.family] = f;
  });
  const familyBars = Object.entries(byFamily).map(([label, v]) => ({ label, value: v.sum / v.n }));

  return (
    <div>
      <PageHeader title="Progress" subtitle="What you know, what you're forgetting, and what to learn next." />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Overall mastery" value={`${Math.round(home.data.overall_mastery * 100)}%`} />
        <Stat label="Assessment readiness" value={`${Math.round(home.data.assessment_readiness * 100)}%`} />
        <Stat label="Questions attempted" value={home.data.attempts} />
        <Stat label="Misconceptions" value={home.data.misconception_count} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-2 font-semibold">Mastery by family</h2>
          <BarChart data={familyBars.map((b) => ({ ...b, color: "#5865f2" }))} />
        </div>
        <div className="card">
          <h2 className="mb-2 font-semibold">Active misconceptions</h2>
          {home.data.misconceptions.length === 0 ? (
            <p className="text-sm text-ink-soft">None detected yet. They appear when you miss a discriminating question.</p>
          ) : (
            <ul className="space-y-1 text-sm">
              {home.data.misconceptions.map((m) => (
                <li key={m} className="chip">
                  {m}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="mt-4 card">
        <h2 className="mb-2 font-semibold">Cost governance</h2>
        {cost.data ? (
          <div className="text-sm">
            <div className="grid grid-cols-3 gap-3">
              <Stat label="Input tokens" value={cost.data.total_input_tokens} />
              <Stat label="Output tokens" value={cost.data.total_output_tokens} />
              <Stat label="Est. cost" value={`$${cost.data.total_cost_usd.toFixed(4)}`} />
            </div>
            <table className="mt-3 w-full text-left text-xs">
              <thead className="text-ink-soft">
                <tr>
                  <th className="py-1">Provider</th>
                  <th>Calls</th>
                  <th>In</th>
                  <th>Out</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(cost.data.by_provider).map(([p, v]) => (
                  <tr key={p} className="border-t border-surface-border">
                    <td className="py-1">{p}</td>
                    <td>{v.calls}</td>
                    <td>{v.input_tokens}</td>
                    <td>{v.output_tokens}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-ink-soft">No provider usage yet (offline tutor is free).</p>
        )}
      </div>

      <div className="mt-4 flex gap-2">
        <Link href="/practice" className="btn btn-primary">
          Practice weak spots
        </Link>
        <Link href="/review" className="btn">
          {home.data.reviews_due_today} reviews due
        </Link>
      </div>
    </div>
  );
}
