import math

from scripts.analyze import analyse, holm, mcnemar_exact, wilson


def test_wilson_known_value():
    lo, hi = wilson(10, 20)
    assert round(100 * lo, 1) == 29.9 and round(100 * hi, 1) == 70.1     # Phase 0 numbers


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert math.isclose(mcnemar_exact(0, 6), 2 / 64)
    assert mcnemar_exact(5, 5) == 1.0


def test_holm():
    assert holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_analyse_pairs():
    rows = []
    for i in range(10):
        for c, s in (("no_memory", i < 6), ("raw", i < 2)):
            rows.append({"split": "u", "game": f"test/pick_and_place_simple-{i}", "seed": 0, "condition": c,
                         "success": s, "steps": 10, "invalid_actions": 1, "prompt_tokens": 100})
    res = analyse(rows, [("raw", "no_memory")])
    p = res["pairs"][0]
    assert p["a_only"] == 0 and p["b_only"] == 4 and math.isclose(p["diff"], -0.4)
    assert res["conditions"]["raw"]["k"] == 2
