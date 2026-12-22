"""Literature helper: query the arXiv API and cache the raw metadata.

Used in Phase 1 to verify citations (title, authors, date, abstract come from
arXiv itself, never from memory) and to record search hit counts.

    python tools/lit_arxiv.py ids 2508.06433 2604.27003 ...
    python tools/lit_arxiv.py search 'abs:"procedural memory" AND abs:agent' --max 50 --tag S1

Results are appended to lit/cache/arxiv.jsonl (one record per paper, newest
fetch wins) and searches to lit/cache/searches.jsonl (query, date, total hits,
returned ids).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

API = "https://export.arxiv.org/api/query"
NS = {"a": "http://www.w3.org/2005/Atom", "os": "http://a9.com/-/spec/opensearch/1.1/",
      "arxiv": "http://arxiv.org/schemas/atom"}
CACHE = Path(__file__).resolve().parents[1] / "lit" / "cache"


def _get(params: dict) -> ET.Element:
    for attempt in range(4):
        try:
            r = requests.get(API, params=params, timeout=60,
                             headers={"User-Agent": "lit-review-script/0.1"})
            if r.status_code == 200:
                return ET.fromstring(r.text)
        except requests.RequestException:
            pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"arXiv API failed for {params}")


def _entries(root: ET.Element) -> list[dict]:
    out = []
    for e in root.findall("a:entry", NS):
        abs_url = e.findtext("a:id", "", NS)
        if "/abs/" not in abs_url:
            continue
        aid = abs_url.rsplit("/abs/", 1)[1]
        out.append({
            "arxiv_id": aid.split("v")[0] if "v" in aid else aid,
            "version": aid,
            "url": f"https://arxiv.org/abs/{aid.split('v')[0]}",
            "title": " ".join(e.findtext("a:title", "", NS).split()),
            "authors": [a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)],
            "published": e.findtext("a:published", "", NS)[:10],
            "updated": e.findtext("a:updated", "", NS)[:10],
            "abstract": " ".join(e.findtext("a:summary", "", NS).split()),
            "categories": [c.get("term") for c in e.findall("a:category", NS)],
            "comment": " ".join((e.findtext("arxiv:comment", "", NS) or "").split()),
            "journal_ref": e.findtext("arxiv:journal_ref", "", NS) or "",
            "fetched": dt.date.today().isoformat(),
        })
    return out


def _append(name: str, rows: list[dict]) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / name, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def by_ids(ids: list[str]) -> list[dict]:
    rows = []
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        rows += _entries(_get({"id_list": ",".join(chunk), "max_results": len(chunk)}))
        time.sleep(3)
    _append("arxiv.jsonl", rows)
    found = {r["arxiv_id"] for r in rows}
    for i in ids:
        if i not in found:
            print(f"NOT FOUND: {i}")
    return rows


def search(query: str, max_results: int, tag: str) -> list[dict]:
    root = _get({"search_query": query, "max_results": max_results,
                 "sortBy": "relevance"})
    total = int(root.findtext("os:totalResults", "0", NS))
    rows = _entries(root)
    _append("arxiv.jsonl", rows)
    _append("searches.jsonl", [{"tag": tag, "source": "arXiv API", "query": query,
                                "date": dt.date.today().isoformat(), "total_hits": total,
                                "returned": [r["arxiv_id"] for r in rows]}])
    print(f"[{tag}] total_hits={total} returned={len(rows)}")
    return rows


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ids"); a.add_argument("ids", nargs="+")
    s = sub.add_parser("search"); s.add_argument("query")
    s.add_argument("--max", type=int, default=50); s.add_argument("--tag", default="")
    s.add_argument("--quiet", action="store_true")
    args = p.parse_args()
    rows = by_ids(args.ids) if args.cmd == "ids" else search(args.query, args.max, args.tag)
    if args.cmd == "ids" or not args.quiet:
        for r in rows:
            print(f"{r['arxiv_id']} | {r['published']} | {r['title']} | "
                  f"{', '.join(r['authors'][:3])}{' et al.' if len(r['authors']) > 3 else ''}"
                  f"{' | ' + r['comment'][:80] if r['comment'] else ''}")


if __name__ == "__main__":
    main()
