"""E5 model screen: decision rule, thinking switch, and the three configs."""
import json
from pathlib import Path

import pytest

from agent.llm import LLMClient
from runner.main import load_config
from scripts.screen_models import screen

ROOT = Path(__file__).resolve().parents[1]
GOOD = "Think: look around.\nAction: look"


def rows(k, n=60):
    return [{"success": i < k} for i in range(n)]


@pytest.mark.parametrize("k,accept", [(8, False), (9, True), (45, True), (46, False)])
def test_success_range(k, accept):
    assert screen(rows(k), [{"transcript": [{"raw": GOOD}] * 10}])["accept"] is accept


def test_format_and_completeness():
    bad = [{"transcript": [{"raw": GOOD}] * 8 + [{"raw": ""}, {"raw": "go to desk 1"}]}]
    out = screen(rows(30), bad)
    assert out["format"] == 0.8 and out["empty"] == 1 and not out["accept"]
    assert not screen(rows(30, 59), [{"transcript": [{"raw": GOOD}]}])["accept"]


def test_reasoning_effort_is_sent_only_when_set(monkeypatch):
    sent = []

    class R:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "x"}}]}

    monkeypatch.setattr("agent.llm.requests.post", lambda url, json, timeout: sent.append(json) or R())
    LLMClient("http://x/v1", "m").chat([])
    LLMClient("http://x/v1", "m", reasoning_effort="none").chat([])
    assert "reasoning_effort" not in sent[0] and sent[1]["reasoning_effort"] == "none"


def test_screen_configs_play_only_unused_train_games():
    cfgs = [load_config(p) for p in sorted((ROOT / "configs").glob("alf_screen_*.yaml"))]
    assert len(cfgs) == 3 and len({c["run_name"] for c in cfgs}) == 3
    for c in cfgs:
        assert c["splits"] == {"screen": {"source": "train", "n": 60, "offset": 500, "stratify": True}}
        assert c["conditions"] == ["no_memory"] and "memory" not in c and "drift" not in c
        assert (c["model"].get("reasoning_effort") == "none") == c["model"]["name"].startswith(("gemma4", "qwen3:"))
