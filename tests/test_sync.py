"""GitHub-side sync: Kaggle output -> archive -> packed seed -> next Kaggle session."""
import copy
import json
import shutil

import pytest

from runner.checkpoint import LocalBackend, ResultsLog, merge_run_dirs
from runner.main import run
from tests.mock_llm import MockLLMServer
from tests.test_resume import make_cfg, stable
from tools.sync_runs import collect_dir, pull_seed, remote_status


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_merge_is_union_and_idempotent(tmp_path):
    write(tmp_path / "a" / "results.jsonl", [{"episode_id": "1"}, {"episode_id": "2"}])
    write(tmp_path / "b" / "results.jsonl", [{"episode_id": "2"}, {"episode_id": "3"}])
    assert merge_run_dirs(tmp_path / "a", tmp_path / "b", tmp_path / "m") == 1
    assert ResultsLog(tmp_path / "m" / "results.jsonl").done_ids() == {"1", "2", "3"}
    assert merge_run_dirs(tmp_path / "m", tmp_path / "b", tmp_path / "m2") == 0


def test_collect_refuses_when_archive_unreadable(tmp_path):
    class Broken(LocalBackend):
        def download(self, *a):
            raise ConnectionError("down")
    write(tmp_path / "out" / "runs" / "r" / "results.jsonl", [{"episode_id": "1"}])
    with pytest.raises(ConnectionError):
        collect_dir(tmp_path / "out", Broken(tmp_path / "remote"), tmp_path / "w")


@pytest.fixture(scope="module")
def llm():
    with MockLLMServer(invalid_rate=0.15) as s:
        yield s


def test_kaggle_cycle_matches_uninterrupted(tmp_path, llm):
    """Two Kaggle sessions with no HF access, joined only by collect + pull, equal one straight run."""
    ref = tmp_path / "ref_remote"
    run(make_cfg(llm.base_url, ref, "cyc"), tmp_path / "ref_local")

    archive_root = tmp_path / "archive"
    archive = LocalBackend(archive_root)
    cfg = make_cfg(llm.base_url, archive_root, "cyc")
    bundle = lambda seed: {"backend": "bundle", "seed_root": str(seed)}  # noqa: E731

    for session, limit in enumerate([8, 7, None]):
        seed = tmp_path / f"seed{session}"
        pull_seed(cfg, archive, seed)                                   # GitHub: pack
        work = tmp_path / f"kaggle{session}"                             # fresh Kaggle machine
        run(copy.deepcopy(cfg), work / "runs", max_episodes=limit, checkpoint=bundle(seed))
        collect_dir(work, archive, tmp_path / f"w{session}")            # GitHub: archive output

    assert remote_status(cfg, archive) == "COMPLETE 20/20"
    got = ResultsLog(archive_root / "runs" / "cyc" / "results.jsonl").records()
    want = ResultsLog(ref / "runs" / "cyc" / "results.jsonl").records()
    assert len(got) == 20 and stable(got) == stable(want)
    # collecting the same output again adds nothing
    assert collect_dir(tmp_path / "kaggle2", archive, tmp_path / "w_again") == {"cyc": 0}
