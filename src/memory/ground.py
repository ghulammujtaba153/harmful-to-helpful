"""Deterministic state grounder (docs/method.md §3, intervention I4).

Memory actions name entities from the game they were recorded in. For each action, every
entity that is not present in the current game is replaced by the present entity of the
same type with the lowest instance number; if the type is absent, the action is dropped.
No LLM call.

v1 ("deterministic") treats every unlisted type as absent. Grounding runs on the first
observation, which lists furniture but no small objects, so v1 drops every take/move/heat/...
step (results/e3_medium.md). v2 ("visible") passes `start_visible`: the types listed in the
first observations of the train memory bank. Only those can be judged absent; an entity of
any other type is unseen, not absent, and is kept as it is.
The LLM grounder (ablation A2) lives elsewhere.
"""
from __future__ import annotations

import re

from drift.mfr import MENTION

ENT = re.compile(r"([a-z][a-z\-]*(?: [a-z][a-z\-]*)*?) (\d+)")


def present_entities(text: str, admissible: list[str]) -> dict[str, list[int]]:
    """type -> sorted instance numbers visible now (observation mentions + admissible)."""
    found: dict[str, set[int]] = {}
    for m in MENTION.finditer(text.lower()):
        typ, num = m.group(1).rsplit(" ", 1)
        found.setdefault(typ, set()).add(int(num))
    types = set(found)
    from drift.mfr import abstract
    for cmd in admissible:
        _, fills = abstract(cmd, types)
        for f, num in zip(fills, re.findall(r"\b(\d+)\b", cmd)):
            found.setdefault(f, set()).add(int(num))
    return {t: sorted(v) for t, v in found.items()}


def start_visible_types(first_observations) -> set[str]:
    """Entity types that first observations list at all (v2 grounder; train memories only)."""
    return {t for obs in first_observations for t in present_entities(obs, [])}


def ground_action(action: str, present: dict[str, list[int]],
                  start_visible: set[str] | None = None) -> str | None:
    """`start_visible=None` is the v1 grounder; a set of types gives v2 (module docstring)."""
    from drift.mfr import abstract
    tpl, fills = abstract(action, set(present) | (start_visible or set()))
    if not fills:
        return action
    nums = re.findall(r"\b(\d+)\b", action)
    out = []
    for typ, num in zip(fills, nums):
        if typ not in present:
            if start_visible is None or typ in start_visible:
                return None
            out.append(f"{typ} {num}")          # not seen yet: no evidence either way
            continue
        n = int(num)
        out.append(f"{typ} {n if n in present[typ] else present[typ][0]}")
    return tpl.format(*out)


def ground_actions(actions: list[str], text: str, admissible: list[str]) -> tuple[list[str], dict]:
    present = present_entities(text, admissible)
    kept, changed, dropped = [], 0, 0
    for a in actions:
        g = ground_action(a, present)
        if g is None:
            dropped += 1
            continue
        changed += g != a
        kept.append(g)
    return kept, {"changed": changed, "dropped": dropped, "kept": len(kept)}
