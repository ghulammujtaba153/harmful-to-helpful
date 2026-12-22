"""Print the run's STATUS.txt from the HF checkpoint repo (MISSING if none)."""
import argparse
import os
import sys

import yaml


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(open(a.config, encoding="utf-8"))
    from huggingface_hub import hf_hub_download

    try:
        p = hf_hub_download(cfg["checkpoint"]["repo_id"], f"runs/{cfg['run_name']}/STATUS.txt",
                            repo_type="dataset", token=os.environ.get("HF_API_TOKEN") or os.environ.get("HF_TOKEN"))
        print(open(p).read().strip())
    except Exception:  # noqa: BLE001
        print("MISSING")
    return 0


if __name__ == "__main__":
    sys.exit(main())
