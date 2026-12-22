"""Episode log and resumable checkpoint sync.

Layout of one run directory (local and on the checkpoint repo):
    runs/<run_name>/results.jsonl       one JSON line per finished episode
    runs/<run_name>/trajectories.jsonl  full step-by-step transcript per episode
    runs/<run_name>/errors.jsonl        episodes that crashed (retried on resume)
    runs/<run_name>/meta/session_*.json versions, hashes, hardware (one per session)
    runs/<run_name>/STATUS.txt          COMPLETE n/n  or  PARTIAL x/y

On Kaggle the notebook has no Hugging Face token (Kaggle gives no secrets to
versions pushed by the API). It uses `BundleBackend`: earlier results arrive
packed inside the notebook, and the new ones stay in /kaggle/working, from
where the GitHub Action merges them into the HF repo (`tools/sync_runs.py`).

Rules (RESEARCH_MASTER_PROMPT.md, Phase 0):
  * a half-written final line is tolerated (dropped, the episode is re-run);
  * pulling the checkpoint must succeed, otherwise the run stops: starting
    from an empty log and uploading it would overwrite finished work;
  * pushing retries with backoff and never raises.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable, Protocol

log = logging.getLogger(__name__)


class JsonlLog:
    """Append-only JSON-lines file that survives a crash mid-write."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._repair_tail()

    def _repair_tail(self) -> None:
        if not self.path.exists():
            return
        data = self.path.read_bytes()
        if not data or data.endswith(b"\n"):
            return
        cut = data.rfind(b"\n") + 1
        tail = data[cut:]
        try:
            json.loads(tail)
            fixed = data + b"\n"  # complete record, only the newline was lost
        except (json.JSONDecodeError, UnicodeDecodeError):
            log.warning("dropping half-written last line of %s", self.path)
            fixed = data[:cut]
        self.path.write_bytes(fixed)

    def records(self) -> list[dict]:
        if not self.path.exists():
            return []
        out = []
        with open(self.path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    log.warning("skipping corrupt line %d of %s", n, self.path)
        return out

    def append(self, record: dict) -> None:
        line = json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())


class ResultsLog(JsonlLog):
    def done_ids(self) -> set[str]:
        return {r["episode_id"] for r in self.records()}


# --------------------------------------------------------------------------- backends


class Backend(Protocol):
    def download(self, run_name: str, dest: Path) -> None: ...
    def upload(self, run_name: str, src: Path) -> None: ...


class LocalBackend:
    """A folder standing in for the checkpoint repo (tests, laptop runs)."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def download(self, run_name: str, dest: Path) -> None:
        src = self.root / "runs" / run_name
        if src.exists():
            shutil.copytree(src, dest, dirs_exist_ok=True)

    def upload(self, run_name: str, src: Path) -> None:
        dst = self.root / "runs" / run_name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, dirs_exist_ok=True)


class HFBackend:
    """Private Hugging Face dataset repo, e.g. Mujtabaai/memp-checkpoints."""

    def __init__(self, repo_id: str, token: str | None = None):
        self.repo_id = repo_id
        self.token = token or os.environ.get("HF_TOKEN") or os.environ.get("HF_API_TOKEN")
        if not self.token:
            raise RuntimeError("HF backend needs HF_TOKEN (Kaggle secret) or HF_API_TOKEN (.env)")

    def download(self, run_name: str, dest: Path) -> None:
        from huggingface_hub import snapshot_download

        with tempfile.TemporaryDirectory() as tmp:
            snapshot_download(
                self.repo_id,
                repo_type="dataset",
                allow_patterns=[f"runs/{run_name}/*", f"runs/{run_name}/**"],
                local_dir=tmp,
                token=self.token,
            )
            src = Path(tmp) / "runs" / run_name
            if src.exists():
                shutil.copytree(src, dest, dirs_exist_ok=True)

    def upload(self, run_name: str, src: Path) -> None:
        from huggingface_hub import upload_folder

        upload_folder(
            repo_id=self.repo_id,
            repo_type="dataset",
            folder_path=str(src),
            path_in_repo=f"runs/{run_name}",
            commit_message=f"checkpoint {run_name}",
            token=self.token,
        )


class BundleBackend:
    """Kaggle side: read the results packed into the notebook; uploading is GitHub's job."""

    def __init__(self, seed_root: str | Path):
        self.seed_root = Path(seed_root)

    def download(self, run_name: str, dest: Path) -> None:
        src = self.seed_root / "runs" / run_name
        if src.exists():
            shutil.copytree(src, dest, dirs_exist_ok=True)

    def upload(self, run_name: str, src: Path) -> None:
        log.info("results stay in %s; the GitHub Action uploads them to HF", src)


def make_backend(cfg: dict) -> Backend:
    kind = cfg.get("backend", "hf")
    if kind == "hf":
        return HFBackend(cfg["repo_id"])
    if kind == "local":
        return LocalBackend(cfg["local_root"])
    if kind == "bundle":
        return BundleBackend(cfg["seed_root"])
    raise ValueError(f"unknown checkpoint backend {kind!r}")


# --------------------------------------------------------------------------- merge


def _union(a: list[dict], b: list[dict], key) -> list[dict]:
    seen, out = set(), []
    for r in a + b:
        k = key(r)
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def merge_run_dirs(base: Path, new: Path, dest: Path) -> int:
    """Union of two copies of one run (archive + a Kaggle session's output) into dest.

    Episodes are keyed by episode_id, so merging the same output twice changes
    nothing. Returns the number of episodes in dest that were not in base.
    """
    base, new, dest = Path(base), Path(new), Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    eid = lambda r: r["episode_id"]  # noqa: E731
    files = {
        "results.jsonl": eid,
        "trajectories.jsonl": eid,
        "errors.jsonl": lambda r: (r.get("episode_id"), r.get("utc")),
    }
    added = 0
    for name, key in files.items():
        a, b = JsonlLog(base / name).records(), JsonlLog(new / name).records()
        merged = _union(a, b, key)
        if name == "results.jsonl":
            added = len(merged) - len(a)
        if merged:
            tmp = dest / (name + ".tmp")
            tmp.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in merged),
                           encoding="utf-8")
            tmp.replace(dest / name)
    for src in (base, new):
        if (src / "meta").is_dir():
            shutil.copytree(src / "meta", dest / "meta", dirs_exist_ok=True)
    # STATUS.txt: from whichever copy holds more finished episodes
    n_base, n_new = len(JsonlLog(base / "results.jsonl").records()), len(JsonlLog(new / "results.jsonl").records())
    status_src = new if n_new >= n_base else base
    if (status_src / "STATUS.txt").exists() and status_src != dest:
        shutil.copy(status_src / "STATUS.txt", dest / "STATUS.txt")
    return added


# --------------------------------------------------------------------------- sync


class CheckpointSync:
    def __init__(
        self,
        backend: Backend,
        run_name: str,
        run_dir: Path,
        interval_s: float = 600,
        retries: int = 5,
        base_delay_s: float = 2.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.backend, self.run_name, self.run_dir = backend, run_name, Path(run_dir)
        self.interval_s, self.retries, self.base_delay_s = interval_s, retries, base_delay_s
        self.sleep, self.clock = sleep, clock
        self._last_push = clock()

    def pull(self) -> None:
        """Fetch earlier progress. Raises if the checkpoint cannot be read."""
        self.run_dir.mkdir(parents=True, exist_ok=True)
        for attempt in range(self.retries):
            try:
                self.backend.download(self.run_name, self.run_dir)
                return
            except Exception as e:  # noqa: BLE001 - any failure is retried
                if attempt == self.retries - 1:
                    raise RuntimeError(
                        f"could not read checkpoint for {self.run_name}; refusing to start "
                        "from scratch, which would overwrite finished episodes"
                    ) from e
                delay = self.base_delay_s * 2**attempt
                log.warning("checkpoint pull failed (%s); retry in %.0fs", e, delay)
                self.sleep(delay)

    def push(self, reason: str) -> bool:
        """Upload the run directory. Never raises; returns success."""
        for attempt in range(self.retries):
            try:
                self.backend.upload(self.run_name, self.run_dir)
                self._last_push = self.clock()
                log.info("checkpoint pushed (%s)", reason)
                return True
            except Exception as e:  # noqa: BLE001
                delay = self.base_delay_s * 2**attempt
                log.warning("checkpoint push failed (%s, %s); retry in %.0fs", reason, e, delay)
                if attempt < self.retries - 1:
                    self.sleep(delay)
        log.error("checkpoint push gave up (%s); will try again later", reason)
        return False

    def maybe_push(self) -> bool:
        if self.clock() - self._last_push >= self.interval_s:
            return self.push("periodic")
        return False
