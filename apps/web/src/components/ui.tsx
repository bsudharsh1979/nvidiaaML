"use client";

import { useEffect, useState } from "react";

export function PageHeader({ title, subtitle, right }: { title: string; subtitle?: string; right?: React.ReactNode }) {
  return (
    <header className="mb-6 flex items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-ink-soft">{subtitle}</p>}
      </div>
      {right}
    </header>
  );
}

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="card">
      <div className="label">{label}</div>
      <div className="mt-1 text-2xl font-bold">{value}</div>
      {hint && <div className="mt-1 text-xs text-ink-soft">{hint}</div>}
    </div>
  );
}

export function Loading({ what = "data" }: { what?: string }) {
  return <div className="animate-pulse text-sm text-ink-soft">Loading {what}…</div>;
}

export function ErrorBox({ error }: { error: string }) {
  return (
    <div className="card border-rose-500/40 text-sm text-rose-500">
      <b>Something went wrong.</b> {error}
      <div className="mt-1 text-xs text-ink-soft">
        Is the API running? Start it with <code>uvicorn app.main:app</code> in <code>services/api</code>.
      </div>
    </div>
  );
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <div className="card text-sm text-ink-soft">{children}</div>;
}

/** Generic client fetch hook. */
export function useApiData<T>(fetcher: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  useEffect(() => {
    let live = true;
    setLoading(true);
    fetcher()
      .then((d) => live && (setData(d), setError(null)))
      .catch((e) => live && setError(String(e.message || e)))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadKey]);
  return { data, error, loading, reload: () => setReloadKey((k) => k + 1) };
}
