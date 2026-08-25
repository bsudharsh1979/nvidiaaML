"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { PageHeader, Stat, Loading, ErrorBox, useApiData } from "@/components/ui";

interface Home {
  learner: string;
  onboarded: boolean;
  overall_mastery: number;
  assessment_readiness: number;
  concept_heatmap: { concept_slug: string; name: string; family: string; mastery: number; twin_slug?: string }[];
  strongest: { concept_slug: string; name: string; mastery: number }[];
  weakest: { concept_slug: string; name: string; mastery: number }[];
  misconception_count: number;
  reviews_due_today: number;
  attempts: number;
  todays_30_minute_plan: { minutes: number; activity: string; detail: string; concept_slug?: string; twin_slug?: string }[];
}

function heatColor(m: number) {
  if (m >= 0.75) return "bg-green-500/80";
  if (m >= 0.5) return "bg-lime-500/70";
  if (m >= 0.3) return "bg-amber-500/70";
  if (m > 0) return "bg-orange-500/70";
  return "bg-surface-border";
}

export default function HomePage() {
  const { data, error, loading } = useApiData<Home>(() => api.get("/progress/home"));
  const resume = useApiData<{ message: string; suggested_concept?: string }>(() => api.get("/progress/resume"));

  if (loading) return <Loading what="your dashboard" />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return null;

  return (
    <div>
      <PageHeader
        title={`Welcome back, ${data.learner}`}
        subtitle="Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove Mastery."
        right={
          !data.onboarded ? (
            <Link href="/learn?diagnostic=1" className="btn btn-primary">
              Take the diagnostic
            </Link>
          ) : (
            <Link href="/review" className="btn btn-primary">
              {data.reviews_due_today} reviews due
            </Link>
          )
        }
      />

      {resume.data?.message && (
        <div className="card mb-4 border-brand/40 text-sm">
          <b>Resume.</b> {resume.data.message}{" "}
          {resume.data.suggested_concept && (
            <Link className="text-brand hover:underline" href={`/concepts/${resume.data.suggested_concept}`}>
              Continue →
            </Link>
          )}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Overall mastery" value={`${Math.round(data.overall_mastery * 100)}%`} hint="Evidence-weighted" />
        <Stat label="Assessment readiness" value={`${Math.round(data.assessment_readiness * 100)}%`} />
        <Stat label="Reviews due today" value={data.reviews_due_today} />
        <Stat label="Active misconceptions" value={data.misconception_count} />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <div className="card lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold">Concept mastery heatmap</h2>
            <Link href="/concepts" className="text-xs text-brand hover:underline">
              Open concept map →
            </Link>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {data.concept_heatmap.map((c) => (
              <Link
                key={c.concept_slug}
                href={`/concepts/${c.concept_slug}`}
                className={`h-9 w-9 rounded-md ${heatColor(c.mastery)} transition hover:ring-2 hover:ring-brand`}
                title={`${c.name} — ${Math.round(c.mastery * 100)}% mastery`}
              />
            ))}
          </div>
          <div className="mt-3 flex gap-3 text-[11px] text-ink-soft">
            <span>Weak</span>
            <div className="h-3 w-24 rounded bg-gradient-to-r from-orange-500 via-amber-500 to-green-500" />
            <span>Strong</span>
          </div>
        </div>

        <div className="card">
          <h2 className="mb-2 font-semibold">Today&apos;s 30-minute plan</h2>
          <ol className="space-y-2 text-sm">
            {data.todays_30_minute_plan.map((p, i) => (
              <li key={i} className="rounded-lg border border-surface-border p-2">
                <div className="flex items-center justify-between">
                  <span className="chip">{p.minutes} min</span>
                  <span className="text-xs text-ink-soft">{p.activity}</span>
                </div>
                <div className="mt-1">{p.detail}</div>
                {p.twin_slug && (
                  <Link href={`/twins/${p.twin_slug}`} className="text-xs text-brand hover:underline">
                    Open twin →
                  </Link>
                )}
              </li>
            ))}
          </ol>
        </div>
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <QuestionCard title="What do I know?" items={data.strongest} href="/concepts" empty="Answer some questions to build evidence." />
        <QuestionCard title="What should I learn next?" items={data.weakest} href="/learn" empty="Take the diagnostic first." />
        <div className="card">
          <h3 className="mb-2 text-sm font-semibold">Jump in</h3>
          <div className="grid gap-2">
            <Link href="/tutor" className="btn justify-start">✦ Ask the AI tutor</Link>
            <Link href="/twins/evasion-budget" className="btn justify-start">◉ Run the flagship twin</Link>
            <Link href="/practice" className="btn justify-start">✎ Practice weak spots</Link>
            <Link href="/assessment" className="btn justify-start">★ Assessment arena</Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function QuestionCard({
  title,
  items,
  href,
  empty,
}: {
  title: string;
  items: { concept_slug: string; name: string; mastery: number }[];
  href: string;
  empty: string;
}) {
  return (
    <div className="card">
      <h3 className="mb-2 text-sm font-semibold">{title}</h3>
      {items.length === 0 ? (
        <p className="text-xs text-ink-soft">{empty}</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {items.map((c) => (
            <li key={c.concept_slug} className="flex items-center justify-between">
              <Link href={`/concepts/${c.concept_slug}`} className="hover:text-brand">
                {c.name}
              </Link>
              <span className="font-mono text-xs text-ink-soft">{Math.round(c.mastery * 100)}%</span>
            </li>
          ))}
        </ul>
      )}
      <Link href={href} className="mt-2 inline-block text-xs text-brand hover:underline">
        See all →
      </Link>
    </div>
  );
}
