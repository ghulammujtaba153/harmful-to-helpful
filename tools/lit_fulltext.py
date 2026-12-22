"""Fetch a paper's full text (arXiv HTML, else PDF) and extract evidence for lit/papers.csv.

    python tools/lit_fulltext.py 2612.11614 2611.22525 ...
    python tools/lit_fulltext.py --url https://aclanthology.org/2026.findings-emnlp.859.pdf --key effectmem

Full texts are cached in lit/cache/fulltext/ (gitignored: copyrighted text is
not redistributed). For each paper it writes lit/cache/evidence/<key>.json:
benchmarks / models / statistics terms found in the text (with counts), seed
mentions, code links, and the text of the conclusion / limitation sections,
so every csv cell can be traced to the paper.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1] / "lit" / "cache"
FT, EV = ROOT / "fulltext", ROOT / "evidence"

BENCH = ["ALFWorld", "WebShop", "ScienceWorld", "AppWorld", "BFCL", "WebArena", "Mind2Web",
         "OSWorld", "TravelPlanner", "BabyAI", "HotpotQA", "GAIA", "SWE-bench", "tau-bench",
         "τ-bench", "Minecraft", "TextCraft", "AndroidWorld", "VisualWebArena", "Jericho",
         "LoCoMo", "LongMemEval", "MiniWoB", "WebVoyager", "TheAgentCompany", "Terminal-Bench",
         "BrowseComp", "NQ", "SciWorld", "Crafter", "InterCode", "ToolBench", "AgentBench"]
MODELS = ["GPT-4o", "GPT-4", "GPT-5", "GPT-3.5", "o3", "o4-mini", "Claude", "Gemini", "Qwen",
          "Llama", "LLaMA", "DeepSeek", "Mistral", "Phi-", "Gemma", "GLM", "Kimi"]
STATS = ["t-test", "Wilcoxon", "bootstrap", "McNemar", "p <", "p<", "p-value", "p =",
         "confidence interval", "95% CI", "standard deviation", "std", "±", "Holm",
         "Bonferroni", "significan", "paired", "permutation test"]
SECTION_KEYS = ["conclusion", "limitation", "future work", "discussion"]


class _Text(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "math"}

    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("\n\n### ")
        if tag in ("p", "div", "li", "tr", "br", "section"):
            self.out.append("\n")
        if tag == "math":
            alt = dict(attrs).get("alttext")
            if alt:
                self.out.append(f" {alt} ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


def _clean(t: str) -> str:
    t = re.sub(r"[ \t\u00a0]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def _http(url: str) -> requests.Response | None:
    for a in range(3):
        try:
            r = requests.get(url, timeout=90, headers={"User-Agent": "lit-review-script/0.1"})
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(4 * (a + 1))
    return None


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)


def fetch(key: str, url: str | None = None) -> tuple[str, str]:
    FT.mkdir(parents=True, exist_ok=True)
    cache = FT / f"{key}.txt"
    if cache.exists():
        src, _, text = cache.read_text(encoding="utf-8").partition("\n")
        return text, src
    urls = [url] if url else [f"https://arxiv.org/html/{key}", f"https://arxiv.org/pdf/{key}"]
    for u in urls:
        r = _http(u)
        if r is None:
            continue
        ctype = r.headers.get("content-type", "")
        if "pdf" in ctype or u.endswith(".pdf") or "/pdf/" in u:
            text = _pdf_text(r.content)
        else:
            p = _Text(); p.feed(r.text); text = "".join(p.out)
            if len(text) < 5000:   # arXiv HTML missing -> placeholder page
                continue
        text = _clean(text)
        cache.write_text(u + "\n" + text, encoding="utf-8")
        return text, u
    raise RuntimeError(f"no full text for {key}")


def _count(text: str, terms: list[str]) -> dict[str, int]:
    out = {}
    for t in terms:
        n = len(re.findall(re.escape(t), text)) if not t.isalpha() or len(t) < 4 else \
            len(re.findall(r"\b" + re.escape(t), text))
        if n:
            out[t] = n
    return out


def _sections(text: str) -> dict[str, str]:
    out = {}
    parts = re.split(r"\n### ", "\n" + text)
    for p in parts:
        head, _, body = p.partition("\n")
        h = head.strip().lower()
        if any(k in h for k in SECTION_KEYS) and len(body) > 200:
            out[head.strip()[:80]] = body.strip()[:3500]
    if not out:   # PDF text: find headings by regex
        for k in ("Conclusion", "Limitations"):
            m = re.search(rf"\n\s*(?:\d+\.?\s*)?{k}s?\s*\n(.{{200,3500}})", text, re.S)
            if m:
                out[k] = m.group(1).strip()
    return out


def evidence(key: str, url: str | None = None) -> dict:
    text, src = fetch(key, url)
    refs_at = max(text.rfind("\n### References"), text.rfind("\nReferences\n"))
    body = text[:refs_at] if refs_at > len(text) // 2 else text
    seeds = sorted({m.group(0)[:160] for m in re.finditer(
        r"[^.\n]{0,100}\b(?:random seeds?|seeds|runs? (?:with|over|across) \d+|averaged over \d+|"
        r"\d+ (?:independent )?runs)\b[^.\n]{0,60}", body)})[:6]
    code = sorted(set(re.findall(r"https?://(?:github\.com|huggingface\.co)/[\w\-./]+", text)))[:5]
    ev = {"key": key, "source": src, "chars": len(body),
          "benchmarks": _count(body, BENCH), "models": _count(body, MODELS),
          "stats": _count(body, STATS), "seed_mentions": seeds, "code": code,
          "sections": _sections(body)}
    EV.mkdir(parents=True, exist_ok=True)
    (EV / f"{key}.json").write_text(json.dumps(ev, ensure_ascii=False, indent=1), encoding="utf-8")
    return ev


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("keys", nargs="*")
    p.add_argument("--url"); p.add_argument("--key")
    p.add_argument("--show", type=int, default=1800, help="chars of each section to print")
    a = p.parse_args()
    jobs = [(a.key, a.url)] if a.url else [(k, None) for k in a.keys]
    for k, u in jobs:
        try:
            ev = evidence(k, u)
        except Exception as e:  # noqa: BLE001
            print(f"== {k}: FAILED {e}"); continue
        print(f"== {k}  ({ev['chars']} chars, {ev['source']})")
        print("bench:", ev["benchmarks"]); print("models:", ev["models"])
        print("stats:", ev["stats"]); print("seeds:", ev["seed_mentions"][:3]); print("code:", ev["code"][:2])
        for h, s in ev["sections"].items():
            print(f"-- {h}: {s[:a.show]}")
        print()
        time.sleep(2)


if __name__ == "__main__":
    main()
