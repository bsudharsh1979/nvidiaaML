"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";

const DEPTH_KEY = "ata-walkthrough-depth";

export interface WalkStep {
  id: string;
  kind: string;
  title: string;
  narration: string;
  cell_start: number | null;
  cell_end: number | null;
  duration_s: number;
}

export interface Walkthrough {
  notebook_id: string;
  filename: string;
  title: string;
  depth: "simple" | "expert";
  steps: WalkStep[];
  stage_count: number;
  disclaimer: string;
}

export function WalkthroughPlayer({
  notebookId,
  onRange,
  onClose,
}: {
  notebookId: string;
  onRange?: (start: number | null, end: number | null) => void;
  onClose?: () => void;
}) {
  const [depth, setDepth] = useState<"simple" | "expert">("simple");
  const [data, setData] = useState<Walkthrough | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [autoplay, setAutoplay] = useState(true);
  const [unavailable, setUnavailable] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const cacheRef = useRef<Record<string, string>>({});
  const fastFinishes = useRef(0);
  const objectUrls = useRef<string[]>([]);

  useEffect(() => {
    const stored = window.localStorage.getItem(DEPTH_KEY);
    if (stored === "expert" || stored === "simple") setDepth(stored);
  }, []);

  const cacheKey = useCallback((d: string, stepId: string) => `${d}:${stepId}`, []);

  const invalidateCache = useCallback(() => {
    objectUrls.current.forEach((u) => URL.revokeObjectURL(u));
    objectUrls.current = [];
    cacheRef.current = {};
  }, []);

  useEffect(() => {
    let live = true;
    setError(null);
    setData(null);
    setIdx(0);
    setPlaying(false);
    invalidateCache();
    api
      .get<Walkthrough>(`/notebooks/${encodeURIComponent(notebookId)}/walkthrough?depth=${depth}`)
      .then((w) => {
        if (live) setData(w);
      })
      .catch((e) => live && setError(String(e.message || e)));
    return () => {
      live = false;
    };
  }, [notebookId, depth, invalidateCache]);

  const step = data?.steps[idx];

  useEffect(() => {
    onRange?.(step?.cell_start ?? null, step?.cell_end ?? null);
  }, [step, onRange]);

  const speakBrowser = useCallback(
    (text: string, onEnd: (elapsedMs: number) => void) => {
      const synth = window.speechSynthesis;
      if (!synth) {
        onEnd(0);
        return;
      }
      synth.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.rate = speed;
      const t0 = performance.now();
      u.onend = () => onEnd(performance.now() - t0);
      u.onerror = () => onEnd(performance.now() - t0);
      synth.speak(u);
    },
    [speed]
  );

  const finishStep = useCallback(
    (elapsedMs: number) => {
      if (elapsedMs < 400) {
        fastFinishes.current += 1;
        if (fastFinishes.current >= 2) {
          setUnavailable(true);
          setPlaying(false);
          setAutoplay(false);
          return;
        }
      } else {
        fastFinishes.current = 0;
      }
      if (autoplay && data && idx < data.steps.length - 1) {
        setIdx((i) => i + 1);
      } else {
        setPlaying(false);
      }
    },
    [autoplay, data, idx]
  );

  const playStep = useCallback(
    async (s: WalkStep) => {
      if (!s) return;
      const key = cacheKey(depth, s.id);
      let url = cacheRef.current[key];
      if (!url) {
        const blob = await api.tts(s.narration);
        if (blob && blob.size > 0) {
          url = URL.createObjectURL(blob);
          cacheRef.current[key] = url;
          objectUrls.current.push(url);
        }
      }
      if (url && audioRef.current) {
        const el = audioRef.current;
        el.src = url;
        el.playbackRate = speed;
        const t0 = performance.now();
        el.onended = () => finishStep(performance.now() - t0);
        try {
          await el.play();
          return;
        } catch {
          /* fall through to browser voice */
        }
      }
      speakBrowser(s.narration, finishStep);
    },
    [cacheKey, depth, finishStep, speakBrowser, speed]
  );

  useEffect(() => {
    if (!playing || !step) return;
    const el = audioRef.current;
    playStep(step);
    return () => {
      window.speechSynthesis?.cancel();
      el?.pause();
    };
  }, [playing, step, playStep]);

  const stages = useMemo(() => data?.steps.filter((s) => s.kind === "stage") || [], [data]);

  if (error) return <div className="card border-rose-500/40 text-sm">{error}</div>;
  if (!data) return <div className="card text-sm text-ink-soft">Loading lecture…</div>;

  return (
    <div
      data-testid="walkthrough-player"
      className="sticky bottom-0 z-20 mt-4 rounded-xl border border-brand/40 bg-surface-soft p-3 shadow-lg"
    >
      <audio ref={audioRef} className="hidden" />
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-sm font-semibold">Audio lecture — {data.title}</div>
          <div className="text-[11px] text-ink-soft">
            {step?.kind.replace("_", " ")} · {idx + 1}/{data.steps.length}
            {step?.cell_start != null ? ` · cells ${step.cell_start}–${step.cell_end}` : ""}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1">
          <button
            data-testid="walkthrough-depth"
            className="chip"
            onClick={() => {
              const next = depth === "simple" ? "expert" : "simple";
              setDepth(next);
              window.localStorage.setItem(DEPTH_KEY, next);
            }}
          >
            {depth === "simple" ? "SIMPLE" : "EXPERT"}
          </button>
          <select
            className="input w-20 py-1 text-xs"
            value={speed}
            onChange={(e) => setSpeed(Number(e.target.value))}
            aria-label="Speed"
          >
            {[0.8, 1, 1.25, 1.5].map((s) => (
              <option key={s} value={s}>
                {s}×
              </option>
            ))}
          </select>
          <button className="btn py-1" onClick={onClose}>
            Close
          </button>
        </div>
      </div>

      {unavailable && (
        <div className="mb-2 rounded-lg border border-amber-500/50 px-2 py-1 text-xs text-amber-600">
          audio unavailable — step through manually
        </div>
      )}

      <p className="mb-2 max-h-24 overflow-y-auto text-sm" data-testid="walkthrough-narration">
        {step?.title}: {step?.narration}
      </p>

      <div className="mb-2 flex flex-wrap gap-1">
        <button
          className="btn py-1"
          data-testid="walkthrough-prev"
          disabled={idx === 0}
          onClick={() => setIdx((i) => Math.max(0, i - 1))}
        >
          Prev
        </button>
        <button
          className="btn btn-primary py-1"
          data-testid="walkthrough-play"
          onClick={() => setPlaying((p) => !p)}
        >
          {playing ? "Pause" : "Play"}
        </button>
        <button
          className="btn py-1"
          data-testid="walkthrough-next"
          disabled={idx >= data.steps.length - 1}
          onClick={() => setIdx((i) => Math.min(data.steps.length - 1, i + 1))}
        >
          Next
        </button>
        <label className="ml-2 flex items-center gap-1 text-[11px] text-ink-soft">
          <input type="checkbox" checked={autoplay} onChange={(e) => setAutoplay(e.target.checked)} />
          autoplay next
        </label>
      </div>

      <div className="flex max-h-28 flex-wrap gap-1 overflow-y-auto">
        {data.steps.map((s, i) => (
          <button
            key={s.id}
            data-testid={`walkthrough-jump-${i}`}
            className={`chip ${i === idx ? "border-brand text-brand" : ""}`}
            onClick={() => {
              setIdx(i);
              setPlaying(false);
            }}
            title={`${s.duration_s}s`}
          >
            {s.kind === "stage" ? s.title : s.kind.replace("_", " ")} · {s.duration_s}s
          </button>
        ))}
      </div>
      <div className="mt-1 text-[10px] text-ink-soft">
        {data.disclaimer} · {stages.length} stages
      </div>
    </div>
  );
}
