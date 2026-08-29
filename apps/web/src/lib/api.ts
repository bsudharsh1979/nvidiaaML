// Tiny API client. Uses the Next.js /api rewrite proxy to the FastAPI backend, and sends a
// stable X-Learner header so the demo works without auth (multiple named learners supported).
// When NEXT_PUBLIC_API_BASE is set (Modal), requests go straight to the API origin.

const LEARNER_KEY = "ata-learner";

function apiRoot(): string {
  const base = (process.env.NEXT_PUBLIC_API_BASE || "").replace(/\/$/, "");
  return `${base}/api`;
}

export function getLearner(): string {
  if (typeof window === "undefined") return "demo";
  return window.localStorage.getItem(LEARNER_KEY) || "demo";
}

export function setLearner(handle: string) {
  if (typeof window !== "undefined") window.localStorage.setItem(LEARNER_KEY, handle);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${apiRoot()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Learner": getLearner(),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(`${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  post: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
  tts: async (text: string, provider = "auto"): Promise<Blob | null> => {
    const res = await fetch(`${apiRoot()}/voice/tts`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Learner": getLearner(),
      },
      body: JSON.stringify({ text, provider, clip: false }),
      cache: "no-store",
    });
    if (!res.ok) return null;
    return res.blob();
  },
};
