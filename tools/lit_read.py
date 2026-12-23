"""Print the main body of a cached full text for reading: from the first heading after the
title up to References, skipping Related Work sections.

    python tools/lit_read.py 2612.11614 [--skip "Related"] [--start 0] [--chars 40000]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FT = Path(__file__).resolve().parents[1] / "lit" / "cache" / "fulltext"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("key"); p.add_argument("--skip", default="Related")
    p.add_argument("--start", type=int, default=0); p.add_argument("--chars", type=int, default=40000)
    p.add_argument("--appendix", action="store_true", help="read the appendix instead")
    a = p.parse_args()
    text = (FT / f"{a.key}.txt").read_text(encoding="utf-8").partition("\n")[2]
    m = re.search(r"\n(### )?References\s*\n", text)
    body, rest = (text[:m.start()], text[m.end():]) if m else (text, "")
    if a.appendix:
        n = rest.find("Appendix")
        body = rest[n:] if n >= 0 else rest
    parts = re.split(r"(?=\n### )", body)
    out = []
    skipping = False
    for part in parts:
        head = part.strip().split("\n", 1)[0]
        if head.startswith("### "):
            if re.match(r"### (\d+(\.\d+)*\s+)?" + a.skip, head):
                skipping = True
            elif re.match(r"### \d+(\s|$)", head) or re.match(r"### [A-Z]\.?\d*\s", head):
                skipping = False
        if not skipping:
            out.append(part)
    s = re.sub(r"\n{2,}", "\n", "".join(out))
    print(s[a.start:a.start + a.chars])
    print(f"\n[shown {a.start}-{min(len(s), a.start + a.chars)} of {len(s)} chars]")


if __name__ == "__main__":
    main()
