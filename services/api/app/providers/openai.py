"""OpenAIProvider — activates when OPENAI_API_KEY is set. Uses the Responses/Chat API over HTTP."""
from __future__ import annotations

import time

import httpx

from ..config import settings
from .base import TutorModelProvider, TutorReply, _now_ms


class OpenAIProvider(TutorModelProvider):
    name = "openai"

    def available(self) -> bool:
        return bool(settings.openai_api_key)

    def complete(self, system: str, messages: list[dict], *, max_tokens: int = 700,
                 temperature: float = 0.2) -> TutorReply:
        start = _now_ms()
        chat = [{"role": "system", "content": system}]
        for m in messages:
            if m.get("name") == "composed_answer":
                continue  # internal offline hint, not for the LLM
            role = m["role"] if m["role"] in ("user", "assistant", "system") else "user"
            chat.append({"role": role, "content": m["content"]})
        resp = httpx.post(
            f"{settings.openai_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={
                "model": settings.openai_model,
                "messages": chat,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        latency = int(_now_ms() - start) or 1
        out_tokens = usage.get("completion_tokens", max(1, len(text) // 4))
        return TutorReply(
            text=text,
            provider=self.name,
            model=settings.openai_model,
            input_tokens=usage.get("prompt_tokens", len(system) // 4),
            output_tokens=out_tokens,
            latency_ms=latency,
            tokens_per_sec=round(out_tokens / (latency / 1000), 2) if latency else None,
            trace_id=data.get("id", f"openai-{int(time.time()*1000)}"),
            grounded=True,
            raw={"usage": usage},
        )
