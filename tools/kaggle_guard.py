"""Refuse to push a kernel that is already running or queued (one writer per checkpoint).

    python tools/kaggle_guard.py saminaakbar/memp-runner          # exit 1 if busy
    python tools/kaggle_guard.py saminaakbar/memp-runner --idle   # print idle|busy
"""
from __future__ import annotations

import argparse
import subprocess
import sys

BUSY = ("running", "queued", "new", "pending")


def classify(status_output: str, returncode: int) -> str:
    """'busy', 'idle' or 'missing' from `kaggle kernels status` output."""
    text = status_output.lower()
    if returncode != 0:
        # First push of this kernel. Newer CLIs report a missing kernel as a denied
        # 'kernels.get' ("Either no notebook has this slug or ..."), not as a 404.
        if any(s in text for s in ("404", "not found", "no notebook has this slug", "'kernels.get' was denied")):
            return "missing"
        raise RuntimeError(f"cannot read kernel status: {status_output.strip()}")
    # e.g. 'saminaakbar/memp-runner has status "KernelWorkerStatus.RUNNING"'
    status = text.rsplit("status", 1)[-1]
    return "busy" if any(b in status for b in BUSY) else "idle"


def kernel_status(kernel: str) -> str:
    p = subprocess.run(["kaggle", "kernels", "status", kernel], capture_output=True, text=True)
    return classify(p.stdout + p.stderr, p.returncode)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kernel")
    ap.add_argument("--idle", action="store_true", help="print state instead of failing")
    a = ap.parse_args(argv)
    state = kernel_status(a.kernel)
    if a.idle:
        print("busy" if state == "busy" else "idle")
        return 0
    if state == "busy":
        print(f"{a.kernel} is running or queued; refusing to push a second writer.", file=sys.stderr)
        return 1
    print(f"{a.kernel}: {state}, ok to push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
