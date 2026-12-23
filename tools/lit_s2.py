"""Semantic Scholar keyword search (covers ACL Anthology, OpenReview venues and journals).

    python tools/lit_s2.py "query" --tag T1
Appends to lit/cache/searches.jsonl (source "Semantic Scholar") and lit/cache/s2.jsonl.
"""
import argparse, datetime as dt, json, sys, time
from pathlib import Path
import requests

CACHE = Path(__file__).resolve().parents[1] / "lit" / "cache"
URL = "https://api.semanticscholar.org/graph/v1/paper/search"
FIELDS = "title,year,venue,externalIds,url,publicationDate"

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(); p.add_argument("query"); p.add_argument("--tag", default="")
    p.add_argument("--limit", type=int, default=40); a = p.parse_args()
    for attempt in range(5):
        r = requests.get(URL, params={"query": a.query, "limit": a.limit, "fields": FIELDS,
                                      "year": "2023-2026"}, timeout=60,
                         headers={"User-Agent": "lit-review-script/0.1"})
        if r.status_code == 200: break
        time.sleep(10 * (attempt + 1))
    else:
        raise SystemExit(f"S2 failed: {r.status_code}")
    d = r.json(); rows = d.get("data", [])
    with open(CACHE / "s2.jsonl", "a", encoding="utf-8") as f:
        for x in rows: f.write(json.dumps({**x, "fetched": dt.date.today().isoformat()}) + "\n")
    with open(CACHE / "searches.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"tag": a.tag, "source": "Semantic Scholar", "query": a.query,
                            "date": dt.date.today().isoformat(), "total_hits": d.get("total", 0),
                            "returned": [(x.get("externalIds") or {}).get("ArXiv") or x["paperId"] for x in rows]}) + "\n")
    print(f"[{a.tag}] total={d.get('total')} returned={len(rows)}")
    for x in rows:
        ax = (x.get("externalIds") or {}).get("ArXiv", "")
        print(f"  {x.get('year')} | {ax or '-'} | {(x.get('venue') or '')[:30]} | {x['title'][:110]}")

if __name__ == "__main__":
    main()
