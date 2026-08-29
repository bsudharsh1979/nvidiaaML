"use client";

import { use, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Provenance } from "@/lib/types";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { SourceRef } from "@/components/SourceRef";

interface ConceptDetail {
  slug: string;
  name: string;
  family: string;
  short_definition: string;
  explanations: { school: string; engineer: string; research: string };
  analogy: string;
  common_misconceptions: string[];
  misconceptions: { slug: string; title: string; distinction: string; discriminating_question: string }[];
  source_refs: Provenance[];
  twin_slug?: string | null;
  related: { relation: string; concept: string; name: string; direction: string }[];
  prerequisites: { concept: string; name: string }[];
  mastery: { mastery: number; confidence: number; best_bloom: number };
}

export default function ConceptDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const { data, error, loading } = useApiData<ConceptDetail>(() => api.get(`/concepts/${slug}`), [slug]);
  const [depth, setDepth] = useState<"school" | "engineer" | "research">("engineer");

  if (loading) return <Loading what="concept" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div>
      <PageHeader
        title={data.name}
        subtitle={data.short_definition}
        right={
          <Link href="/concepts" className="btn">
            ← Concept map
          </Link>
        }
      />

      <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
        <div className="space-y-4">
          <div className="card">
            <div className="mb-3 flex items-center gap-2">
              <span className="text-sm font-semibold">Explanation</span>
              <div className="flex overflow-hidden rounded-lg border border-surface-border text-xs">
                {(["school", "engineer", "research"] as const).map((d) => (
                  <button key={d} className={`px-2 py-1 capitalize ${depth === d ? "bg-brand text-white" : ""}`} onClick={() => setDepth(d)}>
                    {d}
                  </button>
                ))}
              </div>
            </div>
            <p className="text-sm leading-relaxed">{data.explanations[depth]}</p>
            {depth === "school" && data.analogy && (
              <p className="mt-3 rounded-lg bg-surface p-3 text-sm">
                <b>Analogy.</b> {data.analogy}
              </p>
            )}
          </div>

          {data.misconceptions.length > 0 && (
            <div className="card">
              <div className="mb-2 text-sm font-semibold">Common misconceptions</div>
              <ul className="space-y-2 text-sm">
                {data.misconceptions.map((m) => (
                  <li key={m.slug} className="rounded-lg border border-surface-border p-2">
                    <div className="font-medium">{m.title}</div>
                    <div className="text-xs text-ink-soft">{m.distinction}</div>
                    {m.discriminating_question && <div className="mt-1 text-xs italic">Q: {m.discriminating_question}</div>}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {data.source_refs.length > 0 && (
            <div className="card">
              <div className="mb-2 text-sm font-semibold">Source (View Source)</div>
              <SourceRef refs={data.source_refs} />
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="card">
            <div className="label">Mastery</div>
            <div className="mt-1 text-2xl font-bold">{Math.round(data.mastery.mastery * 100)}%</div>
            <div className="text-xs text-ink-soft">confidence {Math.round(data.mastery.confidence * 100)}% · best level {data.mastery.best_bloom}</div>
            <div className="mt-3 grid gap-2">
              <Link href={`/practice?concept=${data.slug}`} className="btn btn-primary justify-center">
                ✎ Quiz me on this
              </Link>
              {data.twin_slug && (
                <Link href={`/twins/${data.twin_slug}`} className="btn justify-center">
                  ◉ Open digital twin
                </Link>
              )}
              <Link href={`/tutor`} className="btn justify-center">
                ✦ Ask the tutor
              </Link>
            </div>
          </div>

          {data.prerequisites.length > 0 && (
            <div className="card">
              <div className="mb-1 text-sm font-semibold">Prerequisites</div>
              <ul className="space-y-1 text-sm">
                {data.prerequisites.map((p) => (
                  <li key={p.concept}>
                    <Link href={`/concepts/${p.concept}`} className="hover:text-brand">
                      {p.name}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {data.related.length > 0 && (
            <div className="card">
              <div className="mb-1 text-sm font-semibold">Related</div>
              <ul className="space-y-1 text-xs">
                {data.related.slice(0, 12).map((r, i) => (
                  <li key={i} className="flex items-center justify-between gap-2">
                    <Link href={`/concepts/${r.concept}`} className="hover:text-brand">
                      {r.name}
                    </Link>
                    <span className="chip">{r.relation}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
