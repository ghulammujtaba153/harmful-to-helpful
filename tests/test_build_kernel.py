import base64
import io
import json
import re
import zipfile
from pathlib import Path

import pytest

from tools.build_kernel import build
from tools.kaggle_guard import classify

ROOT = Path(__file__).resolve().parents[1]


def test_kernel_builds_and_unpacks(tmp_path):
    out = build(str(ROOT / "configs" / "phase0_baseline.yaml"), str(tmp_path / "k"))
    meta = json.loads((out / "kernel-metadata.json").read_text())
    assert meta["id"] == "saminaakbar/memp-runner"
    assert meta["enable_gpu"] and meta["enable_internet"] and meta["is_private"]
    nb = json.loads((out / "runner.ipynb").read_text())
    src = "".join("".join(c["source"]) for c in nb["cells"])
    payload = re.search(r'PAYLOAD = "([^"]+)"', src).group(1)
    names = zipfile.ZipFile(io.BytesIO(base64.b64decode(payload))).namelist()
    assert "src/runner/main.py" in names and "configs/phase0_baseline.yaml" in names and "GIT_SHA" in names
    assert not any(".env" in n or "__pycache__" in n for n in names)
    assert '"ollama", "pull"' in src and "agent.alfworld_data" in src
    assert "kaggle_secrets" not in src and "HF_TOKEN" not in src, "notebook must not need a token"
    assert '"--checkpoint-backend", "bundle"' in src
    assert "install -y -qq zstd" in src and src.index("zstd") < src.index("ollama.com/install.sh")
    # big files stay out of /kaggle/working (the notebook output)
    assert 'ALFWORLD_DATA"] = "/tmp/' in src and 'OLLAMA_MODELS"] = "/tmp/' in src and 'CODE = "/tmp/' in src
    # one Ollama server per T4
    assert "HOSTS = ['127.0.0.1:11434', '127.0.0.1:11435']" in src and "CUDA_VISIBLE_DEVICES=str(gpu)" in src


def test_notebook_holds_no_secret(tmp_path):
    env = ROOT / ".env"
    if not env.exists():
        pytest.skip("no local .env")
    secrets = [l.split("=", 1)[1].strip() for l in env.read_text().splitlines() if "=" in l]
    out = build(str(ROOT / "configs" / "phase0_baseline.yaml"), str(tmp_path / "k"))
    blob = (out / "runner.ipynb").read_text()
    nb = json.loads(blob)
    payload = re.search(r'PAYLOAD = "([^"]+)"', "".join("".join(c["source"]) for c in nb["cells"])).group(1)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(payload)))
    unpacked = "".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist())
    for s in secrets:
        if len(s) > 8:
            assert s not in blob and s not in unpacked


@pytest.mark.parametrize("out,rc,want", [
    ('saminaakbar/memp-runner has status "KernelWorkerStatus.RUNNING"', 0, "busy"),
    ('saminaakbar/memp-runner has status "KernelWorkerStatus.QUEUED"', 0, "busy"),
    ('saminaakbar/memp-runner has status "KernelWorkerStatus.COMPLETE"', 0, "idle"),
    ('saminaakbar/memp-runner has status "KernelWorkerStatus.ERROR"', 0, "idle"),
    ("404 Client Error: Not Found", 1, "missing"),
    ("Cannot access kernel 'saminaakbar/memp-runner' (Permission 'kernels.get' was denied). "
     "Either no notebook has this slug or your account may not see it.", 1, "missing"),
])
def test_guard_classify(out, rc, want):
    assert classify(out, rc) == want


def test_guard_unknown_error_raises():
    with pytest.raises(RuntimeError):
        classify("401 Unauthorized", 1)


def test_seed_results_are_packed(tmp_path):
    seed = tmp_path / "seed" / "runs" / "phase0_smoke_5"
    seed.mkdir(parents=True)
    (seed / "results.jsonl").write_bytes(b'{"episode_id": "x"}\n')
    out = build(str(ROOT / "configs" / "smoke_5.yaml"), str(tmp_path / "k"), str(tmp_path / "seed"))
    nb = json.loads((out / "runner.ipynb").read_text())
    payload = re.search(r'PAYLOAD = "([^"]+)"', "".join("".join(c["source"]) for c in nb["cells"])).group(1)
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(payload)))
    assert z.read("seed/runs/phase0_smoke_5/results.jsonl") == b'{"episode_id": "x"}\n'
