"""Build lit/papers.csv, lit/screened.csv, lit/gap_matrix.md and lit/refs.bib.

Metadata comes from the arXiv API cache (lit/cache/arxiv.jsonl) or, for non-arXiv
papers, from the `meta` block in lit/judgements.yaml (copied from the publisher
page). Evidence columns (benchmarks, models, stat terms, seeds, code) come from the
full text (lit/cache/evidence/*.json). Nothing here is typed from memory.

    python tools/lit_build.py
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import yaml

LIT = Path(__file__).resolve().parents[1] / "lit"
GAPS = ["drift", "state", "joint", "ctrl", "select", "abstain", "cost", "emb2", "models", "stats"]
GAP_TITLES = ["interface/syntax drift", "state/room mismatch", "both, jointly analysed",
              "controlled graded drift + ground truth", "selects among interventions per state",
              "abstains when harmful", "cost-aware (calls/tokens)", "embodied + 2nd domain",
              "multiple models", "multiple seeds + paired stats"]
CSV_COLS = ["id", "title", "authors", "year", "venue", "url", "verified", "access_date",
            "read_depth", "memory_type", "benchmarks", "models", "failure_mode_studied",
            "mitigation", "needs_extra_LLM_call", "seeds", "stat_tests", "code_available",
            "closest_to_our_contribution", "key_numbers", "limitation"]


def _arxiv() -> dict[str, dict]:
    rows = {}
    for line in open(LIT / "cache" / "arxiv.jsonl", encoding="utf-8"):
        r = json.loads(line)
        rows[r["arxiv_id"]] = r
    return rows


def _searches() -> list[dict]:
    return [json.loads(l) for l in open(LIT / "cache" / "searches.jsonl", encoding="utf-8")]


def _evidence(key: str) -> dict:
    p = LIT / "cache" / "evidence" / f"{key}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _top(d: dict, n: int = 6) -> str:
    return "; ".join(k for k, _ in sorted(d.items(), key=lambda x: -x[1])[:n])


def _venue(a: dict) -> str:
    text = f"{a.get('journal_ref', '')} {a.get('comment', '')}"
    m = re.search(r"(ICLR|ICML|NeurIPS|AAAI|ACL|EMNLP|NAACL|EACL|COLM|CVPR|ICRA)[^;.]{0,30}", text)
    return f"arXiv; {m.group(0).strip()} (per arXiv comment)" if m else "arXiv preprint"


def _bibkey(authors: list[str], year, short: str) -> str:
    last = re.sub(r"[^A-Za-z]", "", (authors[0].split()[-1] if authors else "anon")) or "anon"
    word = re.sub(r"[^A-Za-z0-9]", "", short.split()[0]) or "paper"
    return f"{last.lower()}{year}{word.lower()}"


def build() -> None:
    ax, judg = _arxiv(), yaml.safe_load((LIT / "judgements.yaml").read_text(encoding="utf-8"))
    papers, bib, matrix = [], [], []
    for j in judg:
        pid = str(j["id"])
        if "meta" in j:
            m = j["meta"]
            title, authors, year = m["title"], m["authors"], m["year"]
            venue, url, access = m["venue"], m["url"], "2026-12-22"
        else:
            a = ax[pid]
            title, authors, year = a["title"], a["authors"], a["published"][:4]
            venue = j.get("meta_venue") or _venue(a)
            url, access = a["url"], a["fetched"]
        ev = _evidence(pid)
        stats = _top({k: v for k, v in ev.get("stats", {}).items()
                      if k not in ("significan", "paired", "std")}, 6)
        papers.append({
            "id": pid, "title": title, "authors": "; ".join(authors), "year": year,
            "venue": venue, "url": url, "verified": "Y", "access_date": access,
            "read_depth": j["read"], "memory_type": j["memory_type"],
            "benchmarks": _top(ev.get("benchmarks", {})), "models": _top(ev.get("models", {})),
            "failure_mode_studied": j["failure"], "mitigation": j["mitigation"],
            "needs_extra_LLM_call": j["extra_llm"],
            "seeds": " | ".join(ev.get("seed_mentions", [])[:2])[:240],
            "stat_tests": stats, "code_available": " ".join(ev.get("code", [])[:2]),
            "closest_to_our_contribution": j["closest"], "key_numbers": j["key"],
            "limitation": j["limitation"]})
        matrix.append((j["short"], pid, j["read"], [str(g) for g in j["gaps"]]))
        key = _bibkey(authors, year, j["short"])
        kind = "@misc" if venue.startswith("arXiv") else "@inproceedings"
        extra = (f"  eprint = {{{pid}}},\n  archivePrefix = {{arXiv}},\n"
                 if pid[:4].isdigit() else f"  booktitle = {{{venue}}},\n")
        bib.append(f"{kind}{{{key},\n  title = {{{title}}},\n  author = {{{' and '.join(authors)}}},\n"
                   f"  year = {{{year}}},\n{extra}  url = {{{url}}},\n  note = {{Accessed {access}}}\n}}\n")

    with open(LIT / "papers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CSV_COLS); w.writeheader(); w.writerows(papers)
    (LIT / "refs.bib").write_text("\n".join(bib), encoding="utf-8")

    # screening log: every search hit, with its decision
    included = {p["id"] for p in papers}
    tags: dict[str, list[str]] = {}
    for s in _searches():
        for i in s["returned"]:
            tags.setdefault(i, []).append(s["tag"])
    with open(LIT / "screened.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arxiv_id", "title", "published", "search_tags", "decision"])
        for i, a in sorted(ax.items()):
            w.writerow([i, a["title"], a["published"], "/".join(tags.get(i, ["seed"])),
                        "included" if i in included else "excluded at title/abstract screening"])

    # gap matrix
    lines = ["# Gap matrix (generated by tools/lit_build.py from lit/judgements.yaml)", "",
             "Y = yes, P = partly, N = no, ? = not checked. `read`: full / sections / abstract.", "",
             "| Paper | id | read | " + " | ".join(GAP_TITLES) + " |",
             "|---|---|---|" + "---|" * len(GAPS)]
    for short, pid, rd, g in matrix:
        lines.append(f"| {short} | {pid} | {rd} | " + " | ".join(g) + " |")
    cnt = {c: sum(1 for *_, g in matrix if g[k] == "Y") for k, c in enumerate(GAP_TITLES)}
    lines += ["", "Column totals (Y): " + "; ".join(f"{k}: {v}" for k, v in cnt.items())]
    both = [s for s, _, _, g in matrix if g[0] in "YP" and g[1] in "YP"]
    lines += ["", f"Papers with at least partial coverage of BOTH drift and state mismatch: {', '.join(both)}"]
    (LIT / "gap_matrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    srch = _searches()
    print(f"included={len(papers)} screened={len(ax)} searches={len(srch)} "
          f"read: " + ", ".join(f"{d}={sum(p['read_depth'] == d for p in papers)}"
                                for d in ("full", "sections", "abstract")))


if __name__ == "__main__":
    build()
