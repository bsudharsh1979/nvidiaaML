"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";

interface TwinList {
  twins: { slug: string; title: string; subtitle: string; family: string; description: string }[];
}

export default function TwinsPage() {
  const { data, error, loading } = useApiData<TwinList>(() => api.get("/twins"));
  if (loading) return <Loading what="digital twins" />;
  if (error) return <ErrorBox error={error} />;
  return (
    <div>
      <PageHeader
        title="Digital Twins"
        subtitle="Interactive attack/defense simulators. Every output is a labeled SIMULATION for building intuition — never a measurement."
      />
      <div className="grid gap-3 md:grid-cols-2">
        {data?.twins.map((t) => (
          <Link key={t.slug} href={`/twins/${t.slug}`} className="card transition hover:border-brand">
            <div className="flex items-center justify-between">
              <span className="chip">{t.family}</span>
            </div>
            <h2 className="mt-2 font-semibold">{t.title}</h2>
            <p className="text-xs text-ink-soft">{t.subtitle}</p>
            <p className="mt-2 text-sm">{t.description}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
