"""Memory conditions.

A condition returns, for an episode, the text to show the agent, the ids of the
memories used, the intervention applied and its cost. I0 (no memory) is here; I1–I5 are
`memory.conditions.MemoryCondition` over a `memory.bank.MemoryBank`.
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
    stats: dict = field(default_factory=dict)


class NoMemory:
    name = "no_memory"

    def prepare(self, game_id: str, first_obs: str, task: str, admissible=None) -> MemoryContext:
        return MemoryContext()


CONDITIONS = {"no_memory": NoMemory}


def make_condition(name: str):
    if name not in CONDITIONS:
        raise NotImplementedError(f"condition {name!r} is not built yet (Phase 3)")
    return CONDITIONS[name]()
