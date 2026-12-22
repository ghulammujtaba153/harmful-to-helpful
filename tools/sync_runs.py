"""GitHub-side checkpoint sync (the Kaggle notebook has no HF token).

    # merge the kernel's last output (/kaggle/working/runs/*) into the HF archive
    python tools/sync_runs.py collect --config configs/x.yaml --kernel saminaakbar/memp-runner

    # pack the run's finished episodes for the next Kaggle session
    python tools/sync_runs.py pull --config configs/x.yaml --dest build/seed

    # print the run's STATUS.txt from the archive (MISSING if none)
    python tools/sync_runs.py status --config configs/x.yaml

The archive is the config's `checkpoint` backend (HF, token from HF_API_TOKEN).
A failed archive read stops the job, so a run is never restarted from scratch.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from runner.checkpoint import JsonlLog, make_backend, merge_run_dirs  # noqa: E402


def collect_dir(output_root: Path, archive, work: Path) -> dict[str, int]:
    """Merge every runs/<name>/ under output_root into the archive. Returns new episodes per run."""
    added: dict[str, int] = {}
    runs = sorted(p for p in (Path(output_root) / "runs").glob("*") if p.is_dir())
    for out_dir in runs:
        name = out_dir.name
        base, merged = work / "base" / name, work / "merged" / name
        base.mkdir(parents=True, exist_ok=True)
        archive.download(name, base)  # raises on failure: never upload over an unread archive
        n = merge_run_dirs(base, out_dir, merged)
        status_changed = (merged / "STATUS.txt").exists() and (
            not (base / "STATUS.txt").exists()
            or (merged / "STATUS.txt").read_text() != (base / "STATUS.txt").read_text()
        )
        if n or status_changed:
            archive.upload(name, merged)
        added[name] = n
    return added


def pull_seed(cfg: dict, archive, dest: Path) -> int:
    """Copy only results.jsonl (all resume needs) into dest/runs/<run>/. Returns episodes packed."""
    run = cfg["run_name"]
    with tempfile.TemporaryDirectory() as tmp:
        archive.download(run, Path(tmp))
        target = Path(dest) / "runs" / run
        target.mkdir(parents=True, exist_ok=True)
        src = Path(tmp) / "results.jsonl"
        if src.exists():
            shutil.copy(src, target / "results.jsonl")
    return len(JsonlLog(Path(dest) / "runs" / run / "results.jsonl").records())


def remote_status(cfg: dict, archive) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        archive.download(cfg["run_name"], Path(tmp))
        f = Path(tmp) / "STATUS.txt"
        return f.read_text().strip() if f.exists() else "MISSING"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["collect", "pull", "status"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--kernel", help="collect: <owner>/<slug>")
    ap.add_argument("--dest", default="build/seed", help="pull: where to put runs/<run>/")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
    archive = make_backend(cfg["checkpoint"])

    if a.cmd == "pull":
        print(f"packed {pull_seed(cfg, archive, Path(a.dest))} finished episodes of {cfg['run_name']}")
    elif a.cmd == "status":
        print(remote_status(cfg, archive))
    else:
        if not a.kernel:
            ap.error("collect needs --kernel")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            p = subprocess.run(["kaggle", "kernels", "output", a.kernel, "-p", str(out)],
                               capture_output=True, text=True)
            if p.returncode != 0:
                print(f"no kernel output to collect: {(p.stdout + p.stderr).strip()[:300]}")
                return 0
            for name, n in collect_dir(out, archive, Path(tmp) / "work").items():
                print(f"{name}: {n} new episodes archived")
            if not (out / "runs").exists():
                print("kernel output has no runs/ folder; nothing to archive")
    return 0


if __name__ == "__main__":
    sys.exit(main())
