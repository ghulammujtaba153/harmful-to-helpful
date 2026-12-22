"""Resumable experiment runner.

    PYTHONPATH=src python -m runner.main --config configs/phase0_baseline.yaml

Plan = seeds x splits x games x conditions, with the conditions of one game
next to each other, so a run cut short still holds paired episodes.
On start the run's checkpoint is pulled and finished episodes are skipped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent.agent import PROMPT_HASH, run_episode
from agent.envs import make_env
from agent.llm import LLMClient
from memory import make_condition
from runner.checkpoint import CheckpointSync, JsonlLog, ResultsLog, make_backend

log = logging.getLogger("runner")

DEFAULT_BUDGET_S = 11 * 3600 + 15 * 60  # stop at 11h15m, before Kaggle's 12h limit
MAX_CONSECUTIVE_ERRORS = 3


def load_config(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for key in ("run_name", "model", "env", "splits", "conditions", "seeds", "checkpoint"):
        if key not in cfg:
            raise ValueError(f"config {path} is missing {key!r}")
    return cfg


def episode_id(split: str, game: str, condition: str, seed: int) -> str:
    return f"{split}|{game}|{condition}|s{seed}"


def episode_seed(seed: int, eid: str) -> int:
    """Stable per-episode seed, so resumed episodes sample exactly like fresh ones."""
    return int(hashlib.sha256(f"{seed}|{eid}".encode()).hexdigest(), 16) % 2**31


def build_plan(cfg: dict, env) -> list[dict]:
    plan = []
    for seed in cfg["seeds"]:
        for split, scfg in cfg["splits"].items():
            scfg = scfg or {}
            games = env.list_games(
                scfg.get("source", split), n=scfg.get("n"), stratify=scfg.get("stratify", True),
                offset=scfg.get("offset", 0),
            )
            for game in games:
                for cond in cfg["conditions"]:
                    plan.append({"split": split, "game": game, "condition": cond, "seed": seed,
                                 "episode_id": episode_id(split, game, cond, seed)})
    ids = [p["episode_id"] for p in plan]
    if len(ids) != len(set(ids)):
        raise ValueError("plan has duplicate episode ids")
    return plan


def git_sha(code_root: Path) -> str:
    if os.environ.get("GIT_SHA"):
        return os.environ["GIT_SHA"]
    f = code_root / "GIT_SHA"
    if f.exists():
        return f.read_text().strip()
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=code_root, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _cmd(args: list[str]) -> str | None:
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=30).strip()
    except Exception:  # noqa: BLE001
        return None


def collect_meta(cfg: dict, sha: str) -> dict:
    """Everything Phase 4 §6.10 asks to log for reproducibility."""
    from importlib import metadata

    pkgs = {}
    for p in ("alfworld", "textworld", "requests", "huggingface_hub", "pyyaml"):
        try:
            pkgs[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    meta = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": sha,
        "config": cfg,
        "python": sys.version,
        "platform": platform.platform(),
        "packages": pkgs,
        "prompt_hash": PROMPT_HASH,
        "gpu": _cmd(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
    }
    if cfg["model"].get("server") == "ollama":
        meta["ollama_version"] = _cmd(["ollama", "--version"])
        meta["model_modelfile_head"] = (_cmd(["ollama", "show", "--modelfile", cfg["model"]["name"]]) or "")[:2000]
    return meta


def write_status(run_dir: Path, done: int, total: int) -> str:
    status = f"COMPLETE {done}/{total}" if done >= total else f"PARTIAL {done}/{total}"
    (run_dir / "STATUS.txt").write_text(status + "\n")
    return status


def run(cfg: dict, runs_root: Path, max_episodes: int | None = None, budget_s: float | None = None,
        code_root: Path | None = None, checkpoint: dict | None = None) -> str:
    """`checkpoint` overrides cfg["checkpoint"] (Kaggle uses {"backend": "bundle", ...})."""
    t_start = time.monotonic()
    budget_s = budget_s if budget_s is not None else cfg.get("time_budget_s", DEFAULT_BUDGET_S)
    run_name = cfg["run_name"]
    run_dir = Path(runs_root) / run_name
    code_root = code_root or Path(__file__).resolve().parents[2]

    ck = checkpoint or cfg["checkpoint"]
    sync = CheckpointSync(make_backend(ck), run_name, run_dir, interval_s=ck.get("upload_interval_s", 600))
    sync.pull()

    results = ResultsLog(run_dir / "results.jsonl")
    traj = JsonlLog(run_dir / "trajectories.jsonl")
    errors = JsonlLog(run_dir / "errors.jsonl")
    sha = git_sha(code_root)
    meta_dir = run_dir / "meta"
    meta_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (meta_dir / f"session_{stamp}.json").write_text(json.dumps(collect_meta(cfg, sha), indent=2, default=str))

    env = make_env(cfg["env"])
    m = cfg["model"]
    llm = LLMClient(m["base_url"], m["name"], temperature=m.get("temperature", 1.0),
                    top_p=m.get("top_p", 1.0), max_tokens=m.get("max_tokens", 256),
                    stop=m.get("stop", ["\nObservation:"]))
    conditions = {c: make_condition(c) for c in cfg["conditions"]}

    plan = build_plan(cfg, env)
    done = results.done_ids()
    todo = [p for p in plan if p["episode_id"] not in done]
    log.info("%s: %d planned, %d done, %d to run", run_name, len(plan), len(plan) - len(todo), len(todo))

    ran = consecutive_errors = 0
    status = None
    try:
        for ep in todo:
            if max_episodes is not None and ran >= max_episodes:
                break
            if time.monotonic() - t_start > budget_s:
                log.warning("time budget reached; stopping cleanly")
                break
            eid = ep["episode_id"]
            try:
                out = run_episode(env, ep["game"], llm, max_steps=cfg["env"].get("max_steps", 50),
                                  seed=episode_seed(ep["seed"], eid), condition=conditions[ep["condition"]])
            except Exception as e:  # noqa: BLE001 - logged, retried on the next session
                consecutive_errors += 1
                errors.append({**ep, "error": repr(e), "utc": datetime.now(timezone.utc).isoformat()})
                log.exception("episode %s failed (%d in a row)", eid, consecutive_errors)
                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    raise RuntimeError("too many consecutive episode errors; aborting") from e
                continue
            consecutive_errors = 0
            transcript = out.pop("transcript")
            rec = {**ep, **out, "model": m["name"], "git_sha": sha, "prompt_hash": PROMPT_HASH,
                   "finished_utc": datetime.now(timezone.utc).isoformat()}
            traj.append({"episode_id": eid, "transcript": transcript})
            results.append(rec)
            ran += 1
            log.info("[%d/%d] %s success=%s steps=%d invalid=%d", len(done) + ran, len(plan), eid,
                     rec["success"], rec["steps"], rec["invalid_actions"])
            sync.maybe_push()
    finally:
        finished = len(results.done_ids() & {p["episode_id"] for p in plan})
        status = write_status(run_dir, finished, len(plan))
        log.info("status: %s", status)
        sync.push("final")
    return status


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--runs-root", default="runs")
    ap.add_argument("--max-episodes", type=int, default=None)
    ap.add_argument("--budget-s", type=float, default=None)
    ap.add_argument("--checkpoint-backend", choices=["hf", "local", "bundle"], default=None,
                    help="override the config's backend (Kaggle notebook: bundle)")
    ap.add_argument("--seed-root", default="seed", help="bundle backend: folder holding runs/<run_name>/")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config)
    ck = None
    if args.checkpoint_backend:
        ck = {**cfg["checkpoint"], "backend": args.checkpoint_backend, "seed_root": args.seed_root}
    status = run(cfg, Path(args.runs_root), args.max_episodes, args.budget_s, checkpoint=ck)
    print(status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
