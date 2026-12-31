"""End-to-end: runner + drift + memory bank + all conditions on MockEnv / mock LLM."""
import json

import pytest

from drift.grammar import IDENTITY, make_grammar
from drift.mfr import align, learn_new, old_stats
from memory.bank import LeakageError, build_from_run
from runner.main import run
from tests.mock_llm import MockLLMServer
from tests.test_memory_bank import scripted_run

CONDS = ["no_memory", "raw", "exact", "mfr", "ground", "mfr_ground", "ground_v2", "mfr_ground_v2"]


@pytest.fixture(scope="module")
def llm():
    with MockLLMServer(invalid_rate=0.1) as s:
        yield s


def files(tmp_path, level, distinct=True):
    res, trajs = scripted_run(n=6)
    if distinct:        # mock game ids repeat across splits; make the bank's train games unique
        for r in res:
            r["game"] += "-mem"
    bank = build_from_run(res, trajs)
    bp = tmp_path / "bank.jsonl"
    bank.save(str(bp))
    g = make_grammar(level, 0)
    logs = [(g.render_text(s["obs"]), [g.render(a) for a in [s["action"]]]) for t in trajs for s in t["transcript"]]
    acts = [s["action"] for m in bank.memories for s in m.steps]
    mp = tmp_path / "map.json"
    mp.write_text(align(old_stats(acts, IDENTITY), learn_new(logs), IDENTITY).to_json())
    return bp, mp


def cfg_for(tmp_path, llm, level, bp, mp):
    return {
        "run_name": f"mem_{level}",
        "model": {"name": "mock", "base_url": llm.base_url, "server": "mock"},
        "env": {"type": "mock", "n_games": 18, "max_steps": 8, "log_admissible": True},
        "drift": {"env": level, "seed": 0},
        "memory": {"bank": str(bp), "format": "trajectory", "top_k": 1, "embedder": {"type": "hash"}},
        "mfr": {"map": str(mp)},
        "splits": {"dev": {"source": "dev", "n": 6}},
        "conditions": CONDS,
        "seeds": [0],
        "checkpoint": {"backend": "local", "local_root": str(tmp_path / "remote"), "upload_interval_s": 0},
    }


@pytest.mark.parametrize("level", ["none", "medium"])
def test_all_conditions_run(tmp_path, llm, level):
    bp, mp = files(tmp_path, level)
    assert run(cfg_for(tmp_path, llm, level, bp, mp), tmp_path / "local") == "COMPLETE 48/48"
    rows = [json.loads(l) for l in open(tmp_path / "remote/runs" / f"mem_{level}" / "results.jsonl")]
    by = {r["condition"]: r for r in rows}
    assert by["no_memory"]["memory_ids"] == [] and by["raw"]["memory_ids"]
    assert by["mfr_ground"]["intervention"] == "repair=mfr,ground=deterministic"
    assert by["ground_v2"]["intervention"] == "repair=none,ground=visible"
    assert by["mfr_ground_v2"]["intervention"] == "repair=mfr,ground=visible"
    assert all("memory_stats" in r for r in rows)
    tr = [json.loads(l) for l in open(tmp_path / "remote/runs" / f"mem_{level}" / "trajectories.jsonl")]
    assert "admissible_list" in tr[0]["transcript"][0]
    if level == "medium":   # the agent sees the drifted grammar
        g = make_grammar("medium", 0)
        assert any(a != g.parse(a) for a in tr[0]["transcript"][0]["admissible_list"])


def test_leak_stops_run_before_any_episode(tmp_path, llm):
    bp, mp = files(tmp_path, "none", distinct=False)
    with pytest.raises(LeakageError):
        run(cfg_for(tmp_path, llm, "none", bp, mp), tmp_path / "local")
    assert not (tmp_path / "remote/runs/mem_none/results.jsonl").exists()
