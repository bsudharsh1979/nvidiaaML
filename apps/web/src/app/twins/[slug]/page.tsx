"use client";

import Link from "next/link";
import { use } from "react";
import { api } from "@/lib/api";
import type { Twin } from "@/lib/types";
import { PageHeader, Loading, ErrorBox, useApiData } from "@/components/ui";
import { TwinRunner } from "@/components/TwinRunner";

export default function TwinPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const { data, error, loading } = useApiData<Twin>(() => api.get(`/twins/${slug}`), [slug]);
  if (loading) return <Loading what="twin" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;
  return (
    <div>
      <PageHeader
        title={data.title}
        subtitle={data.description}
        right={
          <Link href="/twins" className="btn">
            ← All twins
          </Link>
        }
      />
      <div className="mb-4 flex flex-wrap gap-1.5">
        {data.concept_slugs.map((c) => (
          <Link key={c} href={`/concepts/${c}`} className="chip hover:border-brand hover:text-brand">
            ⬡ {c}
          </Link>
        ))}
      </div>
      <TwinRunner twin={data} />
    </div>
  );
}
