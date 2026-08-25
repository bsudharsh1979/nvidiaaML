"use client";

import Link from "next/link";
import type { Provenance } from "@/lib/types";

export function SourceRef({ refs }: { refs: Provenance[] }) {
  if (!refs?.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {refs.slice(0, 6).map((r, i) => {
        const loc =
          r.cell_index != null ? `cell ${r.cell_index}` : r.page != null ? `p.${r.page}` : r.section || "";
        const href =
          r.source_type === "external"
            ? r.file
            : `/notebooks?file=${encodeURIComponent(r.file)}${
                r.cell_index != null ? `&cell=${r.cell_index}` : ""
              }`;
        const label = `${r.file}${loc ? ` · ${loc}` : ""}`;
        if (r.source_type === "external") {
          return (
            <a key={i} href={href} target="_blank" rel="noreferrer" className="chip hover:border-brand hover:text-brand">
              🔗 {r.section || r.file || "source"}
            </a>
          );
        }
        return (
          <Link key={i} href={href} className="chip hover:border-brand hover:text-brand" title="View Source">
            📄 {label}
          </Link>
        );
      })}
    </div>
  );
}
