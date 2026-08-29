"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { EvidenceBadge } from "@/components/EvidenceBadge";
import type { Provenance } from "@/lib/types";

interface SourceList {
  modules: Record<string, { id: number; filename: string; title: string; source_type: string; cell_count: number; span_count: number }[]>;
  total: number;
}
interface SearchResult {
  query: string;
  results: { text: string; score: number; lexical: number; semantic: number; provenance: Provenance; kind: string; evidence_type: string }[];
}

export default function SourcesPage() {
  const { data, error, loading } = useApiData<SourceList>(() => api.get("/sources"));
  const [q, setQ] = useState("");
  const [search, setSearch] = useState<SearchResult | null>(null);
  const [busy, setBusy] = useState(false);

  async function doSearch(e: React.FormEvent) {
    e.preventDefault();
    if (q.trim().length < 2) return;
    setBusy(true);
    try {
      setSearch(await api.get<SearchResult>(`/sources/search?q=${encodeURIComponent(q)}&limit=10`));
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <Loading what="sources" />;
  if (error) return <ErrorBox error={error} />;

  return (
    <div>
      <PageHeader
        title="Sources"
        subtitle={`${data?.total ?? 0} source artifacts. Hybrid search (lexical + semantic) over slides, notebook markdown, code, and outputs.`}
      />
      <form className="mb-4 flex gap-2" onSubmit={doSearch}>
        <input className="input" placeholder="Search the course… e.g. 'why is random noise confidently classified'" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn btn-primary" disabled={busy}>
          Search
        </button>
      </form>

      {search && (
        <div className="mb-6 space-y-2">
          <div className="text-sm font-semibold">Results for “{search.query}”</div>
          {search.results.map((r, i) => (
            <div key={i} className="card">
              <div className="mb-1 flex flex-wrap items-center gap-2 text-xs">
                <EvidenceBadge type={r.evidence_type as never} />
                <span className="chip">{r.kind}</span>
                <span className="text-ink-soft">score {r.score} (lex {r.lexical} · sem {r.semantic})</span>
              </div>
              <p className="text-sm">{r.text}</p>
              <div className="mt-1">
                <Link
                  href={`/notebooks?file=${encodeURIComponent(r.provenance.file)}${
                    r.provenance.cell_index != null ? `&cell=${r.provenance.cell_index}` : ""
                  }`}
                  className="chip hover:border-brand hover:text-brand"
                >
                  📄 {r.provenance.file}
                  {r.provenance.cell_index != null ? ` · cell ${r.provenance.cell_index}` : ""}
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-5">
        {data &&
          Object.entries(data.modules).map(([module, arts]) => (
            <div key={module}>
              <h2 className="mb-2 text-sm font-semibold text-ink-soft">{module}</h2>
              <div className="grid gap-2 md:grid-cols-2">
                {arts.map((a) => (
                  <div key={a.id} className="card">
                    <div className="flex items-center justify-between">
                      <span className="font-medium">{a.filename}</span>
                      <span className="chip">{a.source_type}</span>
                    </div>
                    <div className="mt-1 text-xs text-ink-soft">
                      {a.cell_count > 0 ? `${a.cell_count} cells · ` : ""}
                      {a.span_count} spans
                    </div>
                    {a.source_type === "notebook" && (
                      <Link href={`/notebooks?file=${encodeURIComponent(a.filename)}`} className="mt-2 inline-block text-xs text-brand hover:underline">
                        Open in Notebook Studio →
                      </Link>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
      </div>
    </div>
  );
}
