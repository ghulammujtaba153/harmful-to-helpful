"""Build the fixed few-shot examples for diagnostic D3 (one per ALFWorld task type).

Rule (preregistration deviations log, 2026-12-25): from the E1 bank (train games only,
current wording), take for each task type the successful trajectory of median length
(lower median; ties broken by memory id). Rendered as a ReAct-style transcript: first
observation, then Think / > action / observation lines. The output file is frozen by hash
in tests/test_frozen.py.

    .venv/Scripts/python -m tools.build_fewshot --bank data/banks/alf_train_v1.jsonl \
        --out data/fewshot/alf_fewshot_v1.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from drift.grammar import IDENTITY
from memory.bank import MemoryBank

ALF_TYPES = ("pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep",
             "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place")


def task_type(game_id: str) -> str:
    """'valid_unseen/pick_and_place_simple-Mug-None-Shelf-1/trial_x' -> 'pick_and_place_simple'."""
    parts = game_id.split("/")
    name = parts[1] if len(parts) > 1 else parts[0]
    return name.split("-")[0]


def render_example(m) -> str:
    lines = [m.first_obs]
    for s in m.steps:
        if s.get("think"):
            lines.append(f"Think: {s['think']}")
        lines += [f"> {s['action']}", s["obs"]]
    return "\n".join(lines)


def build(bank: MemoryBank) -> dict:
    out = {"rule": "median-length successful train trajectory per task type (lower median, ties by id)",
           "examples": {}, "sources": {}}
    for t in ALF_TYPES:
        ms = sorted((m for m in bank.memories if task_type(m.source_game) == t),
                    key=lambda m: (len(m.steps), m.id))
        if not ms:
            raise ValueError(f"no memory of type {t}")
        for m in ms:
            if not m.source_game.startswith("train/"):
                raise ValueError(f"few-shot source must be a train game: {m.source_game}")
            if m.g.name != IDENTITY.name:
                raise ValueError("few-shot examples must be in the current wording")
        m = ms[(len(ms) - 1) // 2]
        out["examples"][t] = render_example(m)
        out["sources"][t] = {"id": m.id, "steps": len(m.steps)}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = build(MemoryBank.load(a.bank))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    for t, s in res["sources"].items():
        print(t, s)


if __name__ == "__main__":
    main()
