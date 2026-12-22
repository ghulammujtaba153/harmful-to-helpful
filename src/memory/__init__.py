"""Memory conditions. Phase 0 only has the no-memory baseline.

A condition returns, for an episode, the text to show the agent, the ids of the
memories used and the intervention applied. Real memory (build / retrieve /
repair / ground / select) is designed in Phase 3, after the literature review.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MemoryContext:
    text: str = ""
    memory_ids: list[str] = field(default_factory=list)
    intervention: str = "none"
    extra_llm_calls: int = 0
    extra_tokens: int = 0


class NoMemory:
    name = "no_memory"

    def prepare(self, game_id: str, first_obs: str, task: str) -> MemoryContext:
        return MemoryContext()


CONDITIONS = {"no_memory": NoMemory}


def make_condition(name: str):
    if name not in CONDITIONS:
        raise NotImplementedError(f"condition {name!r} is not built yet (Phase 3)")
    return CONDITIONS[name]()
