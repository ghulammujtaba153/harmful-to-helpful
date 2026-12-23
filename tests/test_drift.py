import itertools

import pytest

from agent.envs import MockEnv
from drift.env import DriftEnv
from drift.grammar import CANONICAL, F3_ENTITIES, IDENTITY, Grammar, make_grammar, translate

OBJS = ["apple 1", "butterknife 2", "cd 1", "soapbottle 3"]
RECS = sorted(f"{t} {i}" for t in F3_ENTITIES for i in (1, 2))


def all_commands():
    out = []
    for tid, tpl in CANONICAL.items():
        if "{b}" in tpl:
            out += [tpl.format(a=a, b=b) for a in OBJS for b in RECS[:12]]
        elif "{a}" in tpl:
            out += [tpl.format(a=x) for x in OBJS + RECS]
        else:
            out.append(tpl)
    return out


GRAMMARS = [make_grammar(l, s) for l in ("none", "legacy", "low", "medium", "high") for s in range(4)]


@pytest.mark.parametrize("g", GRAMMARS, ids=lambda g: g.name)
def test_round_trip_and_unique(g):
    cmds = all_commands()
    rendered = [g.render(c) for c in cmds]
    assert len(set(rendered)) == len(cmds), "two canonical commands render the same"
    for c, r in zip(cmds, rendered):
        assert g.parse(r) == c, (c, r)


def test_identity_is_noop():
    for c in all_commands():
        assert IDENTITY.render(c) == c and IDENTITY.parse(c) == c


def test_levels_deterministic_and_graded():
    assert make_grammar("high", 3).to_json() == make_grammar("high", 3).to_json()
    assert make_grammar("high", 3).to_json() != make_grammar("high", 4).to_json()
    changed = {l: sum(make_grammar(l, 0).templates[k] != v for k, v in CANONICAL.items())
               for l in ("low", "medium", "high")}
    assert 0 < changed["low"] < changed["medium"] <= changed["high"]
    assert make_grammar("high", 0).entity_map and not make_grammar("medium", 0).entity_map


def test_canonical_is_invalid_under_drift():
    g = make_grammar("medium", 0)
    assert g.parse("go to countertop 1") is None or g.templates["goto"] == CANONICAL["goto"]


def test_json_round_trip():
    g = make_grammar("high", 1)
    assert Grammar.from_json(g.to_json()).to_json() == g.to_json()


def test_legacy_translation():
    leg = make_grammar("legacy")
    assert translate("put apple 1 in/on countertop 1", leg, IDENTITY) == "move apple 1 to countertop 1"
    assert translate("move apple 1 to countertop 1", IDENTITY, leg) == "put apple 1 in/on countertop 1"
    g = make_grammar("high", 0)
    for c in all_commands():
        assert translate(translate(c, IDENTITY, g), g, IDENTITY) == c


def test_entity_rename_in_text():
    g = Grammar("t", entity_map={"countertop": "worktop", "drawer": "pullout"})
    assert g.render_text("On the countertop 1, a drawer 2 and drawers.") == \
        "On the worktop 1, a pullout 2 and drawers."


def test_driftenv_plays_mock_game_in_drifted_grammar():
    g = Grammar("t", {**CANONICAL, "goto": "walk to {a}", "take": "from {b} take {a}"})
    base, env = MockEnv(n_games=4), None
    env = DriftEnv(MockEnv(n_games=4), g)
    game = base.list_games("dev")[0]
    o_base, o = base.reset(game), env.reset(game)
    assert [g.render(c) for c in o_base.admissible] == o.admissible
    for cmd in o.admissible:
        assert g.parse(cmd) is not None
    canon_only = [c for c in o_base.admissible if g.render(c) != c]
    if canon_only:   # the old wording is rejected in the drifted world
        assert env.step(canon_only[0]).rejected


@pytest.mark.parametrize("seed", range(3))
def test_scripted_win_under_high_drift(seed):
    """Solve each mock game in canonical terms, but act only through the drifted grammar."""
    g = make_grammar("high", seed)
    for game in MockEnv(n_games=6).list_games("dev"):
        ref, env = MockEnv(n_games=6), DriftEnv(MockEnv(n_games=6), g)
        ref.reset(game); env.reset(game)
        plan = [f"go to {ref._src}", f"take {ref._obj} from {ref._src}",
                f"go to {ref._dst}", f"move {ref._obj} to {ref._dst}"]
        for canon in plan:
            o = env.step(g.render(canon))
            assert not o.rejected, (g.name, canon, g.render(canon))
        assert o.won
