"""Kill-and-resume must give the same final results as one uninterrupted run."""
import copy

import pytest

from runner.main import build_plan, run
from agent.envs import MockEnv
from tests.mock_llm import MockLLMServer

VOLATILE = {"wall_time_s", "finished_utc"}


def make_cfg(base_url, remote, run_name):
    return {
        "run_name": run_name,
        "model": {"name": "mock", "base_url": base_url, "server": "mock", "temperature": 1.0},
        "env": {"type": "mock", "n_games": 12, "max_steps": 15},
        "splits": {"dev": {"n": 6}, "test": {"n": 4}},
        "conditions": ["no_memory"],
        "seeds": [0, 1],
        "checkpoint": {"backend": "local", "local_root": str(remote), "upload_interval_s": 0},
    }


def stable(records):
    rows = [{k: v for k, v in r.items() if k not in VOLATILE} for r in records]
    return sorted(rows, key=lambda r: r["episode_id"])


def read_results(remote, run_name):
    from runner.checkpoint import ResultsLog
    return ResultsLog(remote / "runs" / run_name / "results.jsonl").records()


@pytest.fixture(scope="module")
def llm():
    with MockLLMServer(invalid_rate=0.15) as s:
        yield s


def test_kill_and_resume_matches_uninterrupted(tmp_path, llm):
    # A: one uninterrupted session
    remote_a = tmp_path / "remote_a"
    cfg_a = make_cfg(llm.base_url, remote_a, "resume_test")
    assert run(cfg_a, tmp_path / "local_a") == "COMPLETE 20/20"

    # B: killed twice, each time on a fresh machine (empty local dir), like Kaggle
    remote_b = tmp_path / "remote_b"
    cfg_b = make_cfg(llm.base_url, remote_b, "resume_test")
    assert run(copy.deepcopy(cfg_b), tmp_path / "local_b1", max_episodes=7) == "PARTIAL 7/20"

    # simulate a crash mid-write: half a JSON line at the end of the remote log
    with open(remote_b / "runs" / "resume_test" / "results.jsonl", "a") as f:
        f.write('{"episode_id": "dev|half')

    assert run(copy.deepcopy(cfg_b), tmp_path / "local_b2", max_episodes=5) == "PARTIAL 12/20"
    assert run(copy.deepcopy(cfg_b), tmp_path / "local_b3") == "COMPLETE 20/20"

    a, b = stable(read_results(remote_a, "resume_test")), stable(read_results(remote_b, "resume_test"))
    assert len(b) == 20, "no duplicates, no gaps"
    assert a == b
    assert any(r["success"] for r in a) and not all(r["success"] for r in a), "mock should mix outcomes"
    assert any(r["invalid_actions"] > 0 for r in a)


def test_rerun_of_complete_run_does_nothing(tmp_path, llm):
    remote = tmp_path / "remote"
    cfg = make_cfg(llm.base_url, remote, "noop")
    run(cfg, tmp_path / "l1")
    before = read_results(remote, "noop")
    assert run(cfg, tmp_path / "l2") == "COMPLETE 20/20"
    assert read_results(remote, "noop") == before


def test_time_budget_stops_cleanly(tmp_path, llm):
    remote = tmp_path / "remote"
    status = run(make_cfg(llm.base_url, remote, "budget"), tmp_path / "l", budget_s=0)
    assert status == "PARTIAL 0/20"
    assert (remote / "runs" / "budget" / "STATUS.txt").read_text().strip() == "PARTIAL 0/20"


def test_plan_pairs_conditions_and_is_stratified():
    cfg = {"splits": {"dev": {"n": 6}}, "conditions": ["no_memory", "other"], "seeds": [0]}
    plan = build_plan(cfg, MockEnv(n_games=12))
    games = [p["game"] for p in plan]
    assert games[0] == games[1], "conditions of one game are adjacent"
    types = {g.split("/")[1].rsplit("-", 1)[0] for g in games}
    assert len(types) == 6, "first 6 games cover all 6 task types"


def test_two_workers_match_one_worker(tmp_path, llm):
    """Parallel workers (one per GPU on Kaggle) give the same episodes as one worker, incl. resume."""
    ref = tmp_path / "ref"
    run(make_cfg(llm.base_url, ref, "par"), tmp_path / "l_ref")
    remote = tmp_path / "remote"
    cfg = make_cfg(llm.base_url, remote, "par")
    cfg["model"]["base_urls"] = [llm.base_url, llm.base_url]
    assert run(copy.deepcopy(cfg), tmp_path / "l1", max_episodes=9) == "PARTIAL 9/20"
    assert run(copy.deepcopy(cfg), tmp_path / "l2") == "COMPLETE 20/20"
    got, want = read_results(remote, "par"), read_results(ref, "par")
    assert len(got) == 20 and stable(got) == stable(want)


def test_worker_crash_stops_the_run(tmp_path, llm, monkeypatch):
    cfg = make_cfg(llm.base_url, tmp_path / "remote", "crash")
    cfg["model"]["base_urls"] = [llm.base_url, llm.base_url]
    import runner.main as rm
    real = rm.make_env
    calls = {"n": 0}

    def flaky(c):
        calls["n"] += 1
        if calls["n"] == 3:  # 1 = plan, 2/3 = workers
            raise OSError("env failed to start")
        return real(c)

    monkeypatch.setattr(rm, "make_env", flaky)
    with pytest.raises(RuntimeError, match="run aborted"):
        run(cfg, tmp_path / "l")
    assert (tmp_path / "remote" / "runs" / "crash" / "STATUS.txt").read_text().startswith("PARTIAL")
