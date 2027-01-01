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
import multiprocessing as mp
import queue
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent.agent import (FEWSHOT_BLOCK_HASH, FORMATS_PROMPT_HASH, PROMPT_HASH, SCIWORLD_PROMPT_HASH,
                         run_episode)


def fewshot_file(cfg: dict, root: str | Path = ".") -> Path | None:
    p = cfg["env"].get("fewshot")
    return (Path(root) / p) if p else None


def load_fewshot(cfg: dict, root: str | Path = ".") -> dict[str, str] | None:
    """env.fewshot (D3): JSON file of one fixed example per task type; formats view only."""
    p = fewshot_file(cfg, root)
    if p is None:
        return None
    if cfg["env"].get("action_view") != "formats":
        raise ValueError("env.fewshot is only defined for env.action_view: formats")
    with open(p, encoding="utf-8") as f:
        return json.load(f)["examples"]


def render_fewshot(examples: dict[str, str] | None, g) -> dict[str, str] | None:
    """Few-shot examples are written in the canonical wording; under drift they are shown in
    the env's grammar (they document the current interface, like the command formats):
    '> action' lines by the exact map, all other lines by entity renaming."""
    if examples is None:
        return None
    from drift.grammar import IDENTITY, translate
    out = {}
    for t, text in examples.items():
        lines = []
        for line in text.split("\n"):
            if line.startswith("> "):
                a = translate(line[2:], IDENTITY, g)
                if a is None:
                    raise ValueError(f"few-shot {t}: cannot render {line!r} in {g.name}")
                lines.append("> " + a)
            else:
                lines.append(g.render_text(line))
        out[t] = "\n".join(lines)
    return out


def prompt_hash(cfg: dict, root: str | Path | None = None) -> str:
    if cfg["env"].get("type") == "scienceworld":
        return SCIWORLD_PROMPT_HASH
    if cfg["env"].get("action_view") != "formats":
        return PROMPT_HASH
    p = fewshot_file(cfg, root if root is not None else cfg.get("_code_root", "."))
    if p is None:
        return FORMATS_PROMPT_HASH
    file_hash = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    return hashlib.sha256(f"{FORMATS_PROMPT_HASH}|{FEWSHOT_BLOCK_HASH}|{file_hash}".encode()).hexdigest()[:12]


def command_formats(cfg: dict) -> list[str] | None:
    """env.action_view: formats -> the env grammar's command templates (X, Y slots)."""
    if cfg["env"].get("action_view", "admissible") != "formats":
        return None
    g = env_grammar(cfg)
    return [t.format(a="X", b="Y") for tid, t in g.templates.items() if tid != "help"]
from agent.envs import make_env
from agent.llm import LLMClient
from drift.env import DriftEnv
from memory.factory import build_conditions, check_plan_no_leak, env_grammar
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
    for p in ("alfworld", "textworld", "scienceworld", "py4j", "requests", "huggingface_hub", "pyyaml"):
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
        "prompt_hash": prompt_hash(cfg),
        "gpu": _cmd(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
    }
    if cfg["model"].get("server") == "ollama":
        meta["ollama_version"] = _cmd(["ollama", "--version"])
        meta["model_modelfile_head"] = (_cmd(["ollama", "show", "--modelfile", cfg["model"]["name"]]) or "")[:2000]
    return meta


_W: dict = {}  # per-process worker state: env, LLM client, conditions


def _init_worker(url_queue, cfg: dict) -> None:
    """Runs once in each worker: take one LLM server URL and build this worker's own env
    (wrapped in the drifted grammar, if any) and memory conditions."""
    url = url_queue.get()
    env_cfg, model_cfg = cfg["env"], cfg["model"]
    env = make_env(env_cfg)
    g = env_grammar(cfg)
    if g.name != "none":
        env = DriftEnv(env, g)
    _W.update(
        url=url,
        env=env,
        max_steps=env_cfg.get("max_steps", 50),
        log_admissible=bool(env_cfg.get("log_admissible", False)),
        command_formats=command_formats(cfg),
        fewshot=render_fewshot(load_fewshot(cfg, cfg.get("_code_root", ".")), g),
        llm=LLMClient(url, model_cfg["name"], temperature=model_cfg.get("temperature", 1.0),
                      top_p=model_cfg.get("top_p", 1.0), max_tokens=model_cfg.get("max_tokens", 256),
                      stop=model_cfg.get("stop", ["\nObservation:"]),
                      reasoning_effort=model_cfg.get("reasoning_effort")),
        conditions=build_conditions(cfg, base_url=url, root=Path(cfg.get("_code_root", "."))),
    )


def _play(ep: dict) -> dict:
    out = run_episode(_W["env"], ep["game"], _W["llm"], max_steps=_W["max_steps"],
                      seed=episode_seed(ep["seed"], ep["episode_id"]), condition=_W["conditions"][ep["condition"]],
                      log_admissible=_W["log_admissible"], command_formats=_W["command_formats"], fewshot=_W["fewshot"])
    out["worker"] = _W["url"]
    return out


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
    cfg = {**cfg, "_code_root": str(code_root)}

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

    m = cfg["model"]
    # one worker per LLM server (on Kaggle: one Ollama per T4). With more than one, each
    # worker is a separate process: TextWorld is not thread-safe. The parent hands out
    # episodes and does all the writing, so the bookkeeping stays single-threaded.
    urls = m.get("base_urls") or [m["base_url"]]

    plan = build_plan(cfg, make_env(cfg["env"]))
    n_mem = check_plan_no_leak(cfg, plan, code_root)
    if n_mem:
        log.info("memory bank: %d memories, no evaluation game in it", n_mem)
    plan_ids = {p["episode_id"] for p in plan}
    done = results.done_ids() & plan_ids
    todo = iter([p for p in plan if p["episode_id"] not in done])
    log.info("%s: %d planned, %d done, %d to run, %d worker(s)", run_name, len(plan), len(done),
             len(plan) - len(done), len(urls))

    st = {"started": 0, "ran": 0, "consecutive_errors": 0, "abort": None}
    status = None

    def next_episode():
        if st["abort"] is not None:
            return None
        if max_episodes is not None and st["started"] >= max_episodes:
            return None
        if time.monotonic() - t_start > budget_s:
            log.warning("time budget reached; stopping cleanly")
            return None
        ep = next(todo, None)
        if ep is not None:
            st["started"] += 1
        return ep

    def on_error(ep: dict, e: BaseException) -> None:
        st["consecutive_errors"] += 1
        errors.append({**ep, "error": repr(e), "utc": datetime.now(timezone.utc).isoformat()})
        log.error("episode %s failed (%d in a row): %r", ep["episode_id"], st["consecutive_errors"], e)
        if st["consecutive_errors"] >= MAX_CONSECUTIVE_ERRORS:
            st["abort"] = e

    def on_done(ep: dict, out: dict) -> None:
        st["consecutive_errors"] = 0
        transcript = out.pop("transcript")
        rec = {**ep, **out, "model": m["name"], "git_sha": sha, "prompt_hash": prompt_hash(cfg),
               "finished_utc": datetime.now(timezone.utc).isoformat()}
        traj.append({"episode_id": ep["episode_id"], "transcript": transcript})
        results.append(rec)
        st["ran"] += 1
        log.info("[%d new] %s success=%s steps=%d invalid=%d worker=%s", st["ran"], ep["episode_id"],
                 rec["success"], rec["steps"], rec["invalid_actions"], rec.get("worker"))
        sync.maybe_push()

    init_args = ({**cfg, "_code_root": str(code_root)},)
    try:
        if len(urls) == 1:
            q = queue.Queue()
            q.put(urls[0])
            _init_worker(q, *init_args)
            while (ep := next_episode()) is not None:
                try:
                    out = _play(ep)
                except Exception as e:  # noqa: BLE001 - logged, retried on the next session
                    on_error(ep, e)
                    continue
                on_done(ep, out)
        else:
            ctx = mp.get_context("spawn")
            url_q = ctx.Queue()
            for u in urls:
                url_q.put(u)
            with ProcessPoolExecutor(len(urls), mp_context=ctx, initializer=_init_worker,
                                     initargs=(url_q, *init_args)) as pool:
                inflight: dict = {}

                def fill() -> None:
                    while len(inflight) < len(urls) and (ep := next_episode()) is not None:
                        inflight[pool.submit(_play, ep)] = ep

                fill()
                while inflight:
                    finished_now, _ = wait(inflight, return_when=FIRST_COMPLETED)
                    for f in finished_now:
                        ep = inflight.pop(f)
                        try:
                            out = f.result()
                        except BrokenProcessPool as e:  # a worker process died: stop the run
                            log.error("worker process died: %r", e)
                            st["abort"] = e
                        except Exception as e:  # noqa: BLE001
                            on_error(ep, e)
                        else:
                            on_done(ep, out)
                    if st["abort"] is None:
                        fill()
        if st["abort"] is not None:
            raise RuntimeError("run aborted: worker crash or too many consecutive episode errors") from st["abort"]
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
