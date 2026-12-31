"""Memory conditions I1–I5 (docs/method.md §3 table): retrieve -> repair -> ground -> text.

| id | name            | repair | ground        |
|----|-----------------|--------|---------------|
| I1 | raw             | none   | none          |
| I2 | exact repair    | exact  | none          |
| I3 | inferred repair | mfr    | none          |
| I4 | ground          | none   | deterministic |
| I5 | mfr + ground    | mfr    | deterministic |
| I4v2, I5v2 | same, corrected grounder | none / mfr | visible |
(I0 = NoMemory.)

`exact` uses the ground-truth map from the memory's grammar to the environment's grammar
(an oracle, MATE-like). `mfr` uses an InferredMap (drift/mfr.py), induced beforehand from
tuning-game logs. Memory actions that cannot be rewritten are dropped, together with their
observation, and counted.
"""
from __future__ import annotations

from drift.grammar import IDENTITY, Grammar, translate
from memory import MemoryContext
from memory.bank import FORMATS, LeakageError, MemoryBank, Retriever, game_key, render_memory
from memory.ground import ground_action, present_entities, start_visible_types

REPAIRS = ("none", "exact", "mfr")
GROUNDS = ("none", "deterministic", "visible")   # v1, v2: see memory/ground.py


class MemoryCondition:
    def __init__(self, name: str, bank: MemoryBank, retriever: Retriever, fmt: str = "trajectory",
                 top_k: int = 1, repair: str = "none", ground: str = "none",
                 g_env: Grammar = IDENTITY, inferred_map=None):
        if fmt not in FORMATS or repair not in REPAIRS or ground not in GROUNDS:
            raise ValueError(f"bad condition spec {fmt=} {repair=} {ground=}")
        if repair == "mfr" and inferred_map is None:
            raise ValueError("repair=mfr needs an inferred map")
        self.name, self.bank, self.retriever = name, bank, retriever
        self.fmt, self.top_k, self.repair, self.ground = fmt, top_k, repair, ground
        self.g_env, self.inferred = g_env, inferred_map
        self._keys = bank.source_keys
        self._start_visible = (start_visible_types(m.first_obs for m in bank.memories)
                               if ground == "visible" else None)

    @property
    def intervention(self) -> str:
        return f"repair={self.repair},ground={self.ground}"

    def _repair(self, m) -> tuple[str, list[dict], int]:
        g_old = m.g
        if self.repair == "none":
            return m.task, list(m.steps), 0
        if self.repair == "exact":
            fix = lambda t: self.g_env.render_text(g_old.canonical_text(t))
            rewrite = lambda a: translate(a, g_old, self.g_env)
        else:
            fix = lambda t: t                 # MFR rewrites commands only (no entity map)
            rewrite = self.inferred.rewrite
        steps, dropped = [], 0
        for s in m.steps:
            a = rewrite(s["action"])
            if a is None:
                dropped += 1
                continue
            steps.append({**s, "action": a, "obs": fix(s["obs"])})
        return fix(m.task), steps, dropped

    def prepare(self, game_id: str, first_obs: str, task: str, admissible=None) -> MemoryContext:
        if game_key(game_id) in self._keys:
            raise LeakageError(f"evaluation game {game_id!r} is in the memory bank")
        hits = self.retriever.top_k(task, self.top_k)
        texts, stats = [], {"retrieved": [], "unmapped": 0, "ground_changed": 0, "ground_dropped": 0,
                            "memory_actions": 0}
        for m, score in hits:
            mtask, steps, unmapped = self._repair(m)
            stats["unmapped"] += unmapped
            if self.ground != "none":
                present = present_entities(first_obs, admissible or [])
                kept = []
                for st in steps:
                    g = ground_action(st["action"], present, self._start_visible)
                    if g is None:
                        stats["ground_dropped"] += 1
                        continue
                    stats["ground_changed"] += g != st["action"]
                    kept.append({**st, "action": g})
                steps = kept
            stats["memory_actions"] += len(steps)
            stats["retrieved"].append({"id": m.id, "score": score})
            texts.append(render_memory(mtask, steps, m.script, self.fmt))
        return MemoryContext(text="\n\n".join(texts), memory_ids=[m.id for m, _ in hits],
                             intervention=self.intervention, stats=stats)
