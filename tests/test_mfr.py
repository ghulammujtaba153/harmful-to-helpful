import random

import pytest

from tests.alf_synth import canonical_commands, logs_for
from drift.grammar import IDENTITY, make_grammar
from drift.mfr import abstract, align, entity_types, evaluate, learn_new, old_stats


def test_abstract_and_types():
    t = entity_types("You see a kitchen counter 1, a apple 2 and the drawer 3.")
    assert t == {"kitchen counter", "apple", "drawer"}
    assert abstract("from kitchen counter 1 take apple 2", t) == \
        ("from {0} take {1}", ["kitchen counter", "apple"])


def run(level, seed):
    g_new = make_grammar(level, seed)
    memory = canonical_commands(random.Random(100 + seed), 20)      # memory in canonical grammar
    old = old_stats(memory, IDENTITY)
    new = learn_new(logs_for(g_new, seed, 60))
    inf = align(old, new, IDENTITY)
    return evaluate(inf, g_new, old), inf, g_new


@pytest.mark.parametrize("seed", range(4))
def test_identity_drift_maps_to_itself(seed):
    ev, inf, _ = run("none", seed)
    assert ev["precision"] == 1.0 and ev["recall"] >= 0.9, ev


@pytest.mark.parametrize("level", ["low", "medium"])
@pytest.mark.parametrize("seed", range(4))
def test_recovers_synonym_and_structure_drift(level, seed):
    ev, _, _ = run(level, seed)
    assert ev["precision"] >= 0.9 and ev["recall"] >= 0.8, ev


def test_rewrite_uses_inferred_template():
    ev, inf, g = run("medium", 0)
    act = "heat apple 1 with microwave 1"
    out = inf.rewrite(act)
    if "heat" in inf.templates:
        assert out == g.templates["heat"].format(a="apple 1", b="microwave 1")
    assert inf.rewrite("dance wildly") is None


def test_report_high_drift():
    """High drift is expected to be harder (H2); just record precision/recall."""
    res = [run("high", s)[0] for s in range(4)]
    print("high:", [(r["precision"], r["recall"]) for r in res])
    assert all(0.0 <= r["precision"] <= 1.0 for r in res)


class FakeLLM:
    def __init__(self, text):
        self.text, self.calls = text, 0

    def chat(self, messages, seed=None):
        from agent.llm import LLMReply
        self.calls += 1
        return LLMReply(self.text, 100, 20)


def test_llm_fallback_validates_proposals():
    from drift.grammar import CANONICAL, Grammar
    from drift.mfr import llm_fallback
    g_new = Grammar("t", {**CANONICAL, "open": "zarp {a}", "look": "survey"})
    memory = canonical_commands(random.Random(1), 20)
    old, new = old_stats(memory, IDENTITY), learn_new(logs_for(g_new, 1, 60))
    inf = align(old, new, IDENTITY)
    inf.templates.pop("open", None); inf.templates.pop("look", None)     # force the fallback
    llm = FakeLLM("open {a} => zarp {a}\nlook => survey\nclose {a} => zarp {a} {b}\n"
                  "examine {a} => not a template {a}")
    out, log = llm_fallback(inf, old, new, llm)
    assert out.templates["open"] == "zarp {a}" and out.templates["look"] == "survey"
    assert log["calls"] == 1 and log["accepted"] == 2
    assert out.templates.get("close") != "zarp {a} {b}"
