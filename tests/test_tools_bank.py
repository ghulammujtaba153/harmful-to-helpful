import json

from tests.test_memory_bank import scripted_run


def test_build_bank_and_maps(tmp_path):
    import tools.build_bank as bb
    import tools.build_mfr_maps as bm
    res, trajs = scripted_run(n=6)
    for t in trajs:
        for s in t["transcript"]:
            s["admissible_list"] = [s["action"], "look", "inventory"]
    rd = tmp_path / "run"
    rd.mkdir()
    (rd / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in res))
    (rd / "trajectories.jsonl").write_text("".join(json.dumps(t) + "\n" for t in trajs))
    bank = tmp_path / "bank.jsonl"
    assert bb.main(["--run-dir", str(rd), "--out", str(bank)]) == 0
    assert "admissible_list" not in bank.read_text()
    assert bm.main(["--run-dir", str(rd), "--bank", str(bank), "--out-dir", str(tmp_path / "maps")]) == 0
    rep = json.loads((tmp_path / "maps" / "report_s0.json").read_text())
    assert set(rep) == {"legacy", "low", "medium", "high"}
    assert rep["legacy"]["precision"] == 1.0
