"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface Risk {
  id: string;
  title: string;
  category: string;
  leading_signal: string;
  spot_it_live: string;
  mitigation: string;
  example: string;
  twin_slug: string;
  twin_drill: string;
}

export default function RisksPage() {
  const { data, error, loading } = useApiData<{ risks: Risk[]; total: number }>(() => api.get("/risks"));
  if (loading) return <Loading what="risks" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div>
      <PageHeader
        title="Risk Radar"
        subtitle="Curated technical, security, and business risks for adversarial ML systems — each with a twin drill."
      />
      <div className="space-y-3">
        {data.risks.map((r) => (
          <div key={r.id} className="card">
            <div className="mb-1 flex flex-wrap items-center gap-2">
              <h2 className="font-semibold">{r.title}</h2>
              <span className="chip capitalize">{r.category}</span>
            </div>
            <dl className="grid gap-2 text-sm md:grid-cols-2">
              <div>
                <dt className="label">Leading signal</dt>
                <dd>{r.leading_signal}</dd>
              </div>
              <div>
                <dt className="label">Spot it live</dt>
                <dd>{r.spot_it_live}</dd>
              </div>
              <div>
                <dt className="label">Mitigation</dt>
                <dd>{r.mitigation}</dd>
              </div>
              <div>
                <dt className="label">Example</dt>
                <dd>{r.example}</dd>
              </div>
            </dl>
            <Link href={r.twin_drill} className="mt-2 inline-block text-sm text-brand hover:underline">
              Open twin drill → {r.twin_slug}
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
