"""Pack src/ + configs/ into one Kaggle notebook plus kernel-metadata.json.

    python tools/build_kernel.py --config configs/phase0_baseline.yaml --out build/kernel
    kaggle kernels push -p build/kernel --accelerator NvidiaTeslaT4

One kernel per Kaggle account (default slug `memp-runner`), reused by every run, so
"refuse to push while running" also means one writer per checkpoint.

The notebook holds no token and never talks to Hugging Face: Kaggle gives no secrets
to API-pushed versions. Earlier results are packed in (`--seed-dir`, from
`tools/sync_runs.py pull`), and new results stay in /kaggle/working/runs for the
GitHub Action to archive (`tools/sync_runs.py collect`).
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PACKED = ["src", "configs", "data", "requirements-kaggle.txt"]  # data/: memory banks, MFR maps
SKIP_PARTS = {"__pycache__", ".pytest_cache"}
DEFAULT_OWNER = "saminaakbar"
DEFAULT_SLUG = "memp-runner"
RUNNER_VERSION = "0.6.1"
SCIWORLD_VERSION = "1.2.3"
# Big or temporary files go to /tmp; Kaggle keeps /kaggle/working as the notebook output,
# so only results, logs and STATUS.txt belong there.
TMP = "/tmp/memp"
WORK = "/kaggle/working"


def git_sha() -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                      stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain", "--", *PACKED], cwd=ROOT, text=True)
        return sha + ("-dirty" if dirty.strip() else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def pack(sha: str, seed_dir: Path | None = None) -> str:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if seed_dir is not None and Path(seed_dir).exists():
            for f in sorted(x for x in Path(seed_dir).rglob("*") if x.is_file()):
                z.write(f, "seed/" + f.relative_to(seed_dir).as_posix())
        for item in PACKED:
            p = ROOT / item
            files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
            for f in files:
                if SKIP_PARTS & set(f.parts) or f.suffix == ".pyc" or f.name.startswith(".env"):
                    continue
                z.write(f, f.relative_to(ROOT).as_posix())
        z.writestr("GIT_SHA", sha + "\n")
    return base64.b64encode(buf.getvalue()).decode()


def _code(src: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": src.strip("\n").splitlines(keepends=True)}


def _md(src: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": src.strip("\n").splitlines(keepends=True)}


def notebook(cfg: dict, config_rel: str, payload: str, sha: str) -> dict:
    model = cfg["model"]
    cells = [
        _md(f"# memp runner v{RUNNER_VERSION}: `{cfg['run_name']}`\n\nconfig `{config_rel}`, git `{sha}`. "
            "Built by `tools/build_kernel.py`; do not edit by hand."),
        _code(f'''
import base64, io, os, zipfile
for d in ("{TMP}/code", "{TMP}/pip_cache", "{WORK}/runs"):
    os.makedirs(d, exist_ok=True)
os.environ.update(PIP_CACHE_DIR="{TMP}/pip_cache", TMPDIR="/tmp")
CODE = "{TMP}/code"
PAYLOAD = "{payload}"
zipfile.ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))).extractall(CODE)
os.chdir(CODE)
print(open("GIT_SHA").read())
seed = f"seed/runs/{cfg['run_name']}/results.jsonl"
print("resuming from", sum(1 for _ in open(seed)) if os.path.exists(seed) else 0, "finished episodes")
'''),
        _code('''
!pip install -q -r requirements-kaggle.txt
!nvidia-smi
'''),
    ]
    if cfg["env"].get("type") == "alfworld":
        cells.append(_code(f'''
import os, subprocess, sys
os.environ["ALFWORLD_DATA"] = "{TMP}/alfworld_data"
# text-only data: skips the 178 MB MaskRCNN detector that alfworld-download also fetches
subprocess.run([sys.executable, "-m", "agent.alfworld_data", "--data-dir", os.environ["ALFWORLD_DATA"]],
               check=True, env=dict(os.environ, PYTHONPATH="src"))
'''))
    if cfg["env"].get("type") == "scienceworld":
        cells.append(_code(f'''
import shutil, subprocess, sys
# ScienceWorld runs on the JVM (py4j); install Java only if the image has none
if shutil.which("java") is None:
    subprocess.run("apt-get update -qq && apt-get install -y -qq default-jre-headless", shell=True, check=True)
subprocess.run(["java", "-version"])
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "scienceworld=={SCIWORLD_VERSION}"], check=True)
'''))
    if model.get("server") == "ollama":
        ctx = int(model.get("num_ctx", 16384))
        urls = model.get("base_urls") or [model["base_url"]]
        hosts = [u.split("//", 1)[1].split("/", 1)[0] for u in urls]  # e.g. 127.0.0.1:11435
        emb = (cfg.get("memory") or {}).get("embedder") or {}
        pulls = [model["name"]] + ([emb["model"]] if emb.get("type") == "ollama" else [])
        cells.append(_code(f'''
import os, subprocess, time, requests
# the Ollama installer needs zstd to unpack its archive
subprocess.run("apt-get update -qq && apt-get install -y -qq zstd", shell=True, check=True)
subprocess.run("curl -fsSL https://ollama.com/install.sh | sh", shell=True, check=True)
os.makedirs("{TMP}/ollama_models", exist_ok=True)
os.environ["OLLAMA_MODELS"] = "{TMP}/ollama_models"  # one model store shared by every server
HOSTS = {hosts!r}  # one Ollama server per GPU
servers = []
for gpu, host in enumerate(HOSTS):
    env = dict(os.environ, OLLAMA_HOST=host, CUDA_VISIBLE_DEVICES=str(gpu), OLLAMA_CONTEXT_LENGTH="{ctx}",
               OLLAMA_NUM_PARALLEL="1", OLLAMA_KEEP_ALIVE="24h")
    servers.append(subprocess.Popen(["ollama", "serve"], env=env, stdout=open(f"{WORK}/ollama_gpu{{gpu}}.log", "w"),
                                    stderr=subprocess.STDOUT))
for host in HOSTS:
    for _ in range(60):
        try:
            requests.get(f"http://{{host}}/api/version", timeout=2); break
        except Exception:
            time.sleep(2)
    else:
        raise SystemExit(f"ollama on {{host}} did not start; see {WORK}/ollama_gpu*.log")
for name in {pulls!r}:
    subprocess.run(["ollama", "pull", name], check=True, env=dict(os.environ, OLLAMA_HOST=HOSTS[0]))
# load the model on every GPU now, so the first episodes don't pay for it
for host in HOSTS:
    requests.post(f"http://{{host}}/api/generate", json={{"model": "{model["name"]}", "prompt": "hi",
                  "options": {{"num_predict": 1}}}}, timeout=600).raise_for_status()
    for emb in {pulls[1:]!r}:  # retrieval embedder: load it next to the agent model
        requests.post(f"http://{{host}}/api/embed", json={{"model": emb, "input": ["hi"]}},
                      timeout=600).raise_for_status()
subprocess.run(["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv"])
'''))
    cells.append(_code(f'''
import os, subprocess, sys
env = dict(os.environ, PYTHONPATH="src", PYTHONUNBUFFERED="1")
rc = subprocess.run([sys.executable, "-m", "runner.main", "--config", "{config_rel}",
                     "--runs-root", "{WORK}/runs", "--checkpoint-backend", "bundle",
                     "--seed-root", "seed"], env=env).returncode
print(open("{WORK}/runs/{cfg["run_name"]}/STATUS.txt").read())
subprocess.run(["du", "-sh", "{WORK}"])
if rc != 0:
    raise SystemExit(f"runner exited with code {{rc}}")
'''))
    return {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def kernel_id(cfg: dict) -> str:
    k = cfg.get("kaggle", {})
    return f"{k.get('owner', DEFAULT_OWNER)}/{k.get('kernel_slug', DEFAULT_SLUG)}"


def build(config: str, out: str, seed_dir: str | None = None) -> Path:
    config_path = (ROOT / config).resolve() if not Path(config).is_absolute() else Path(config)
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config_rel = config_path.relative_to(ROOT).as_posix()
    sha = git_sha()
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    nb = notebook(cfg, config_rel, pack(sha, Path(seed_dir) if seed_dir else None), sha)
    (out_dir / "runner.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    kid = kernel_id(cfg)
    meta = {
        "id": kid,
        "title": kid.split("/")[1],
        "code_file": "runner.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_dir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", default="build/kernel")
    ap.add_argument("--seed-dir", default=None, help="folder from `sync_runs.py pull` (runs/<run>/results.jsonl)")
    ap.add_argument("--print-kernel-id", action="store_true")
    a = ap.parse_args(argv)
    if a.print_kernel_id:
        print(kernel_id(yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))))
        return 0
    d = build(a.config, a.out, a.seed_dir)
    print(f"built {d / 'runner.ipynb'} for {kernel_id(yaml.safe_load(Path(a.config).read_text(encoding='utf-8')))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
