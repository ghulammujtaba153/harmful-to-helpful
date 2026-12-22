import json

import pytest

from runner.checkpoint import CheckpointSync, LocalBackend, ResultsLog


def test_half_written_last_line_is_dropped(tmp_path):
    p = tmp_path / "results.jsonl"
    p.write_text('{"episode_id": "a"}\n{"episode_id": "b", "succ')
    log = ResultsLog(p)
    assert log.done_ids() == {"a"}
    log.append({"episode_id": "c"})
    assert [r["episode_id"] for r in log.records()] == ["a", "c"]


def test_complete_line_missing_newline_is_kept(tmp_path):
    p = tmp_path / "results.jsonl"
    p.write_text('{"episode_id": "a"}\n{"episode_id": "b"}')
    log = ResultsLog(p)
    log.append({"episode_id": "c"})
    assert [r["episode_id"] for r in log.records()] == ["a", "b", "c"]


def test_corrupt_middle_line_is_skipped(tmp_path):
    p = tmp_path / "results.jsonl"
    p.write_text('{"episode_id": "a"}\nnot json\n{"episode_id": "b"}\n')
    assert ResultsLog(p).done_ids() == {"a", "b"}


class FlakyBackend(LocalBackend):
    def __init__(self, root, fail_times):
        super().__init__(root)
        self.fail_times, self.calls = fail_times, 0

    def upload(self, run_name, src):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ConnectionError("network down")
        super().upload(run_name, src)

    def download(self, run_name, dest):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise ConnectionError("network down")
        super().download(run_name, dest)


def test_push_retries_then_succeeds(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "x.txt").write_text("1")
    be = FlakyBackend(tmp_path / "remote", fail_times=2)
    sync = CheckpointSync(be, "r", run_dir, retries=5, sleep=lambda s: None)
    assert sync.push("test") is True
    assert (tmp_path / "remote" / "runs" / "r" / "x.txt").read_text() == "1"


def test_push_never_raises(tmp_path):
    be = FlakyBackend(tmp_path / "remote", fail_times=99)
    sync = CheckpointSync(be, "r", tmp_path / "run", retries=3, sleep=lambda s: None)
    (tmp_path / "run").mkdir()
    assert sync.push("test") is False


def test_pull_failure_stops_the_run(tmp_path):
    be = FlakyBackend(tmp_path / "remote", fail_times=99)
    sync = CheckpointSync(be, "r", tmp_path / "run", retries=3, sleep=lambda s: None)
    with pytest.raises(RuntimeError, match="refusing to start"):
        sync.pull()


def test_periodic_push_interval(tmp_path):
    now = [0.0]
    (tmp_path / "run").mkdir()
    sync = CheckpointSync(LocalBackend(tmp_path / "remote"), "r", tmp_path / "run",
                          interval_s=600, clock=lambda: now[0])
    now[0] = 599
    assert sync.maybe_push() is False
    now[0] = 601
    assert sync.maybe_push() is True
    assert sync.maybe_push() is False
