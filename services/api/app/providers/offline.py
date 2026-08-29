"""OfflineDeterministicProvider — the zero-key default tutor.

It does NOT hallucinate: it composes an answer strictly from the retrieved course spans and
concept records passed in via the system/context. This keeps the whole platform usable with no
API keys while remaining source-grounded. Responses are labeled TUTOR_INTERPRETATION and always
carry the citations of the evidence they were built from.
"""
from __future__ import annotations

import re
import time

from .base import TutorModelProvider, TutorReply, _now_ms


class OfflineDeterministicProvider(TutorModelProvider):
    name = "offline"

    def available(self) -> bool:
        return True

    def complete(self, system: str, messages: list[dict], *, max_tokens: int = 700,
                 temperature: float = 0.2) -> TutorReply:
        start = _now_ms()
        # The tutor service pre-builds a grounded 'context' block and a composed draft in the
        # last system message; the offline provider simply returns that composed answer so the
        # behavior is deterministic and fully traceable.
        composed = ""
        for m in reversed(messages):
            if m.get("role") == "system" and m.get("name") == "composed_answer":
                composed = m["content"]
                break
        if not composed:
            composed = (
                "This is not established by the supplied course material. Try rephrasing, or "
                "switch to Research Mode to allow external sources."
            )
        latency = int(_now_ms() - start) or 1
        out_tokens = max(1, len(composed) // 4)
        return TutorReply(
            text=composed,
            provider=self.name,
            model="deterministic-grounded",
            input_tokens=max(1, len(system) // 4),
            output_tokens=out_tokens,
            latency_ms=latency,
            ttft_ms=float(latency),
            tpot_ms=round(latency / out_tokens, 3),
            tokens_per_sec=round(out_tokens / (latency / 1000), 2) if latency else None,
            trace_id=f"offline-{int(time.time()*1000)}",
            grounded=True,
        )
