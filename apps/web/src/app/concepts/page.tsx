"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { ConceptGraph } from "@/components/ConceptGraph";

interface Graph {
  nodes: { id: string; label: string; family: string; twin_slug?: string | null }[];
  edges: { source: string; target: string; relation: string }[];
}
interface ConceptList {
  families: Record<string, { slug: string; name: string; short_definition: string; twin_slug?: string; has_source: boolean }[]>;
  total: number;
}

export default function ConceptsPage() {
  const graph = useApiData<Graph>(() => api.get("/concepts/graph"));
  const list = useApiData<ConceptList>(() => api.get("/concepts"));
  const [view, setView] = useState<"map" | "list">("map");

  if (graph.loading || list.loading) return <Loading what="concept graph" />;
  if (graph.error || list.error) return <ErrorBox error={graph.error || list.error || "failed to load"} />;

  return (
    <div>
      <PageHeader
        title="Concept Map"
        subtitle={`${list.data?.total ?? 0} source-grounded concepts across the adversarial-ML knowledge graph.`}
        right={
          <div className="flex overflow-hidden rounded-lg border border-surface-border text-sm">
            {(["map", "list"] as const).map((v) => (
              <button key={v} className={`px-3 py-1.5 ${view === v ? "bg-brand text-white" : ""}`} onClick={() => setView(v)}>
                {v === "map" ? "Graph" : "List"}
              </button>
            ))}
          </div>
        }
      />
      {view === "map" && graph.data && <ConceptGraph nodes={graph.data.nodes} edges={graph.data.edges} />}
      {view === "list" && list.data && (
        <div className="space-y-5">
          {Object.entries(list.data.families).map(([family, concepts]) => (
            <div key={family}>
              <h2 className="mb-2 text-sm font-semibold text-ink-soft">{family}</h2>
              <div className="grid gap-2 md:grid-cols-2">
                {concepts.map((c) => (
                  <Link key={c.slug} href={`/concepts/${c.slug}`} className="card transition hover:border-brand">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{c.name}</span>
                      {c.has_source && <span className="chip">📄 sourced</span>}
                    </div>
                    <p className="mt-1 text-xs text-ink-soft">{c.short_definition}</p>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
