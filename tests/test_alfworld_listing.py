"""AlfWorldEnv game listing on a fake data tree (TextWorld itself is not needed)."""
import glob as globmod
import time

from agent.envs import AlfWorldEnv

TYPES = ["pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep",
         "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place"]


def fake_tree(root, split="train", per_type=300, folder="json_2.1.1"):
    for t in TYPES:
        for i in range(per_type):
            d = root / folder / split / f"{t}-Obj-None-Recep-{i}" / f"trial_T2019_{i:04d}"
            d.mkdir(parents=True)
            (d / "game.tw-pddl").write_text("{}")


def test_listing_is_stratified_and_fast(tmp_path, monkeypatch):
    fake_tree(tmp_path)
    calls = {"n": 0}
    real_iglob = globmod.iglob

    def counting_iglob(*a, **k):
        calls["n"] += 1
        return real_iglob(*a, **k)

    monkeypatch.setattr("agent.envs.glob.iglob", counting_iglob)
    env = AlfWorldEnv(data_dir=str(tmp_path))
    t0 = time.monotonic()
    games = env.list_games("train", n=12)
    assert time.monotonic() - t0 < 5
    # one root lookup + one listing (glob.glob uses iglob); before the fix this was one per game
    assert calls["n"] == 2, "data root must be found once, not once per game"
    assert len(games) == 12 and len({g.split("/")[1].rsplit("-Obj", 1)[0] for g in games}) == 6
    assert all(g.startswith("train/") and "/trial_" in g for g in games)
    assert len(env.list_games("train")) == 6 * 300


def test_finds_games_under_json_2_1_2(tmp_path):
    fake_tree(tmp_path, per_type=2, folder="json_2.1.2")
    assert len(AlfWorldEnv(data_dir=str(tmp_path)).list_games("train")) == 12
