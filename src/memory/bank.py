"""Procedural memory bank, following Memp (arXiv 2508.06433, §4.2).

- **Build:** successful episodes from TRAIN games only (`build_from_run`). Each memory keeps
  the task, the first observation, the steps (think / action / observation, rejected steps
  removed) and the **grammar it was written in** (needed for repair).
- **Formats** (Memp): `trajectory` (verbatim steps), `script` (an LLM-written abstract
  procedure, `add_scripts`), `proceduralization` (script + trajectory).
- **Retrieve:** Memp "Key=Query": cosine similarity between task descriptions, top-k.
- **Leakage:** a bank refuses non-train games, and `check_no_leak` fails if an evaluation
  game is in the bank.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

from drift.grammar import IDENTITY, Grammar, translate
from memory.embed import cosine

FORMATS = ("trajectory", "script", "proceduralization")
TRAIN_PREFIX = "train/"


class LeakageError(RuntimeError):
    pass


def game_key(game_id: str) -> str:
    """Split-independent part of a game id ('valid_seen/pick.../trial_x' -> 'pick.../trial_x')."""
    return game_id.split("/", 1)[1] if "/" in game_id else game_id


@dataclass
class Memory:
    id: str
    source_game: str
    task: str
    first_obs: str
    steps: list[dict]                       # {"think", "action", "obs"}, actions in `grammar`
    grammar: str = IDENTITY.to_json()       # Grammar JSON the actions/observations are written in
    script: str | None = None
    meta: dict = field(default_factory=dict)

    @property
    def g(self) -> Grammar:
        return Grammar.from_json(self.grammar)


def _think(raw: str) -> str:
    m = re.search(r"^\s*think\s*:\s*(.+)$", raw or "", re.IGNORECASE | re.MULTILINE)
    return m.group(1).strip() if m else ""


class MemoryBank:
    def __init__(self, memories: list[Memory] | None = None):
        self.memories: list[Memory] = []
        for m in memories or []:
            self.add(m)

    def add(self, m: Memory) -> None:
        if not m.source_game.startswith(TRAIN_PREFIX):
            raise LeakageError(f"memory {m.id} comes from non-train game {m.source_game!r}")
        self.memories.append(m)

    def __len__(self):
        return len(self.memories)

    @property
    def source_keys(self) -> set[str]:
        return {game_key(m.source_game) for m in self.memories}

    def check_no_leak(self, eval_games) -> None:
        bad = sorted(g for g in eval_games if game_key(g) in self.source_keys)
        if bad:
            raise LeakageError(f"{len(bad)} evaluation games are in the memory bank, e.g. {bad[:3]}")

    # -- io -------------------------------------------------------------------------------
    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            for m in self.memories:
                f.write(json.dumps(asdict(m), ensure_ascii=False) + "\n")

    @classmethod
    def load(cls, path: str) -> "MemoryBank":
        with open(path, encoding="utf-8") as f:
            return cls([Memory(**json.loads(l)) for l in f if l.strip()])

    # -- grammar --------------------------------------------------------------------------
    def rendered_in(self, g: Grammar) -> "MemoryBank":
        """Same memories rewritten into grammar `g` by the exact map. Used to make the
        legacy-grammar bank (real drift anchor) from canonical trajectories."""
        out = []
        for m in self.memories:
            src = m.g
            steps = []
            for s in m.steps:
                a = translate(s["action"], src, g)
                if a is None:
                    raise ValueError(f"{m.id}: cannot render {s['action']!r} in {g.name}")
                steps.append({**s, "action": a, "obs": g.render_text(src.canonical_text(s["obs"]))})
            out.append(Memory(m.id, m.source_game, g.render_text(src.canonical_text(m.task)),
                              g.render_text(src.canonical_text(m.first_obs)), steps,
                              g.to_json(), m.script, dict(m.meta, rendered_from=src.name)))
        return MemoryBank(out)


def build_from_run(results: list[dict], trajectories: list[dict], grammar: Grammar = IDENTITY,
                   condition: str = "no_memory", per_game: int = 1) -> MemoryBank:
    """Successful TRAIN episodes of one condition -> memories (shortest first per game)."""
    traj = {t["episode_id"]: t["transcript"] for t in trajectories}
    wins = sorted((r for r in results if r.get("success") and r.get("condition") == condition
                   and r["game"].startswith(TRAIN_PREFIX) and r["episode_id"] in traj),
                  key=lambda r: (r["game"], r["steps"], r["episode_id"]))
    taken: dict[str, int] = {}
    bank = MemoryBank()
    for r in wins:
        if taken.get(r["game"], 0) >= per_game:
            continue
        tr = traj[r["episode_id"]]
        steps = [{"think": _think(s.get("raw", "")), "action": s["action"], "obs": s["next_obs"]}
                 for s in tr if not s.get("rejected")]
        n = taken[r["game"]] = taken.get(r["game"], 0) + 1
        bank.add(Memory(f"{r['game']}#{n}", r["game"], r.get("task", ""), tr[0]["obs"] if tr else "",
                        steps, grammar.to_json(),
                        meta={"episode_id": r["episode_id"], "model": r.get("model"),
                              "steps": r["steps"], "rejected_removed": len(tr) - len(steps)}))
    return bank


SCRIPT_PROMPT = """Below is a successful attempt at a task in a text-based environment.
Write a short, general procedure (3-8 numbered steps) for solving tasks of this kind.
Use the same command wording as the attempt. Do not mention object numbers.

Task: {task}
{steps}

Procedure:"""


def add_scripts(bank: MemoryBank, llm, seed: int = 0) -> dict:
    """Memp 'script' format: one LLM call per memory. Returns the build cost."""
    cost = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    for i, m in enumerate(bank.memories):
        steps = "\n".join(f"> {s['action']}\n{s['obs']}" for s in m.steps)
        r = llm.chat([{"role": "user", "content": SCRIPT_PROMPT.format(task=m.task, steps=steps)}],
                     seed=seed + i)
        m.script = r.text.strip()
        m.meta["script_tokens"] = [r.prompt_tokens, r.completion_tokens]
        cost["calls"] += 1
        cost["prompt_tokens"] += r.prompt_tokens
        cost["completion_tokens"] += r.completion_tokens
    return cost


def render_memory(task: str, steps: list[dict], script: str | None, fmt: str) -> str:
    traj = "\n".join(line for block in (
        ([f"Think: {s['think']}"] if s.get("think") else []) + [f"> {s['action']}", s["obs"]]
        for s in steps) for line in block)
    if fmt == "trajectory":
        return f"Task: {task}\n{traj}"
    if fmt == "script":
        if not script:
            raise ValueError("script format needs add_scripts() first")
        return f"Procedure for a similar task ({task}):\n{script}"
    if fmt == "proceduralization":
        if not script:
            raise ValueError("proceduralization format needs add_scripts() first")
        return f"Procedure for a similar task:\n{script}\n\nExample:\nTask: {task}\n{traj}"
    raise ValueError(f"unknown memory format {fmt!r}")


class Retriever:
    """Memp Key=Query: embed task descriptions once, cosine top-k at query time."""

    def __init__(self, bank: MemoryBank, embedder):
        self.bank, self.embedder = bank, embedder
        self.keys = embedder.embed([m.task for m in bank.memories]) if len(bank) else []

    def top_k(self, task: str, k: int = 1) -> list[tuple[Memory, float]]:
        if not self.keys:
            return []
        q = self.embedder.embed([task])[0]
        scored = sorted(((cosine(q, v), m.id, m) for v, m in zip(self.keys, self.bank.memories)),
                        key=lambda x: (-x[0], x[1]))
        return [(m, round(s, 4)) for s, _, m in scored[:k]]
