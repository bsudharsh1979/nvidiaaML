"""PerplexityResearchProvider (spec §40). Used only in Research Mode, only when configured."""
from __future__ import annotations

import httpx

from ..config import settings


class PerplexityResearchProvider:
    name = "perplexity"

    def available(self) -> bool:
        return bool(settings.perplexity_api_key)

    def search(self, query: str, *, max_results: int = 4) -> list[dict]:
        if not self.available():
            return []
        try:
            resp = httpx.post(
                "https://api.perplexity.ai/chat/completions",
                headers={"Authorization": f"Bearer {settings.perplexity_api_key}"},
                json={
                    "model": "sonar",
                    "messages": [
                        {"role": "system", "content": "Return concise, cited facts."},
                        {"role": "user", "content": query},
                    ],
                },
                timeout=45,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            citations = data.get("citations", [])
            snippets = [{"title": f"Perplexity result {i+1}", "url": c, "snippet": content[:400]}
                        for i, c in enumerate(citations[:max_results])]
            if not snippets:
                snippets = [{"title": "Perplexity answer", "url": "", "snippet": content[:400]}]
            return snippets
        except Exception:
            return []

    def status(self) -> dict:
        return {"provider": self.name, "connected": self.available()}
