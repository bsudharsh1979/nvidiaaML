"""Provider abstractions. The rest of the codebase depends on these interfaces, never a vendor."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class TutorReply:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    ttft_ms: float | None = None
    tpot_ms: float | None = None
    tokens_per_sec: float | None = None
    trace_id: str = ""
    grounded: bool = True
    raw: dict = field(default_factory=dict)


class TutorModelProvider(ABC):
    name: str = "base"

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def complete(self, system: str, messages: list[dict], *, max_tokens: int = 700,
                 temperature: float = 0.2) -> TutorReply: ...

    def status(self) -> dict:
        return {"provider": self.name, "connected": self.available()}


def _now_ms() -> float:
    return time.perf_counter() * 1000
