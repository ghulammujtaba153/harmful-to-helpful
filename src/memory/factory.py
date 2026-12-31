"""Build an episode's environment grammar and memory conditions from a run config.

Config blocks (docs/method.md §6):

    drift:  {env: none|low|medium|high, seed: 0}      # grammar the agent sees and types
    memory: {bank: data/banks/x.jsonl, grammar: none|legacy, format: trajectory, top_k: 1,
             embedder: {type: hash} | {type: ollama, model: nomic-embed-text}}
    mfr:    {map: data/maps/x.json}                   # InferredMap, needed by mfr conditions
    conditions: [no_memory, raw, exact, mfr, ground_v2, mfr_ground_v2]   # ground, mfr_ground = v1

`memory.grammar: legacy` rewrites the (canonical) bank into the THOR/MemP wording: the real
drift anchor for the MATE reproduction check (env stays canonical).
"""
from __future__ import annotations

from pathlib import Path

from drift.grammar import IDENTITY, make_grammar
from drift.mfr import InferredMap
from memory import NoMemory
from memory.bank import MemoryBank, Retriever
from memory.conditions import MemoryCondition
from memory.embed import make_embedder

SPECS = {  # name -> (repair, ground)
    "raw": ("none", "none"),
    "exact": ("exact", "none"),
    "mfr": ("mfr", "none"),
    "ground": ("none", "deterministic"),
    "mfr_ground": ("mfr", "deterministic"),
    "ground_v2": ("none", "visible"),
    "mfr_ground_v2": ("mfr", "visible"),
}


def env_grammar(cfg: dict):
    d = cfg.get("drift") or {}
    level = d.get("env", "none")
    return IDENTITY if level == "none" else make_grammar(level, d.get("seed", 0))


def _path(p: str, root: Path | None) -> Path:
    q = Path(p)
    return q if q.is_absolute() or root is None else root / q


def load_bank(cfg: dict, root: Path | None = None) -> MemoryBank:
    mem = cfg["memory"]
    bank = MemoryBank.load(str(_path(mem["bank"], root)))
    g = mem.get("grammar", "none")
    return bank if g == "none" else bank.rendered_in(make_grammar(g))


def build_conditions(cfg: dict, base_url: str | None = None, root: Path | None = None) -> dict:
    names = list(cfg["conditions"])
    out = {}
    if "no_memory" in names:
        out["no_memory"] = NoMemory()
    mem_names = [n for n in names if n != "no_memory"]
    if not mem_names:
        return out
    unknown = [n for n in mem_names if n not in SPECS]
    if unknown:
        raise ValueError(f"unknown conditions {unknown}; known: no_memory, {', '.join(SPECS)}")
    mem = cfg["memory"]
    bank = load_bank(cfg, root)
    emb_cfg = dict(mem.get("embedder") or {"type": "hash"})
    if emb_cfg.get("type") == "ollama":
        emb_cfg.setdefault("base_url", base_url)
    retriever = Retriever(bank, make_embedder(emb_cfg))
    inferred = None
    if any(SPECS[n][0] == "mfr" for n in mem_names):
        inferred = InferredMap.from_json(_path(cfg["mfr"]["map"], root).read_text(encoding="utf-8"))
    g_env = env_grammar(cfg)
    for n in mem_names:
        repair, ground = SPECS[n]
        out[n] = MemoryCondition(n, bank, retriever, fmt=mem.get("format", "trajectory"),
                                 top_k=mem.get("top_k", 1), repair=repair, ground=ground,
                                 g_env=g_env, inferred_map=inferred)
    return out


def check_plan_no_leak(cfg: dict, plan: list[dict], root: Path | None = None) -> int:
    """Fail before any GPU time is spent if an evaluation game is in the memory bank."""
    if not any(c != "no_memory" for c in cfg["conditions"]):
        return 0
    bank = load_bank(cfg, root)
    bank.check_no_leak({p["game"] for p in plan if p["condition"] != "no_memory"})
    return len(bank)
