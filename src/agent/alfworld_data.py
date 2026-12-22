"""Download only what text-only ALFWorld needs (no MaskRCNN detector, no BUTLER checkpoints).

Same files as `alfworld-download` 0.4.2, minus mrcnn_alfred_objects_sep13_004.pth (178 MB),
which is only used by the visual agents.

    python -m agent.alfworld_data --data-dir /tmp/alfworld_data
"""
from __future__ import annotations

import argparse
import os
import shutil
import tempfile
import zipfile

import requests

ZIPS = [
    "https://github.com/alfworld/alfworld/releases/download/0.2.2/json_2.1.1_json.zip",
    "https://github.com/alfworld/alfworld/releases/download/0.2.2/json_2.1.1_pddl.zip",
    "https://github.com/alfworld/alfworld/releases/download/0.4.0/json_2.1.2_tw-pddl.zip",
]


def fetch(url: str, data_dir: str) -> None:
    with tempfile.TemporaryDirectory(dir=tempfile.gettempdir()) as tmp:
        path = os.path.join(tmp, url.rsplit("/", 1)[-1])
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
        with zipfile.ZipFile(path) as z:
            z.extractall(data_dir)
    print(f"extracted {url.rsplit('/', 1)[-1]}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.environ.get("ALFWORLD_DATA", "/tmp/alfworld_data"))
    a = ap.parse_args(argv)
    os.makedirs(a.data_dir, exist_ok=True)
    for url in ZIPS:
        fetch(url, a.data_dir)
    from alfworld.info import ALFRED_PDDL_PATH, ALFRED_TWL2_PATH

    logic = os.path.join(a.data_dir, "logic")
    os.makedirs(logic, exist_ok=True)
    shutil.copy(ALFRED_PDDL_PATH, os.path.join(logic, "alfred.pddl"))
    shutil.copy(ALFRED_TWL2_PATH, os.path.join(logic, "alfred.twl2"))
    print("ALFWorld text data ready in", a.data_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
