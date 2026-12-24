"""Embedders for memory retrieval (Memp 'Key=Query': cosine similarity of task descriptions).

The paper's embedding model is chosen in docs/models.md. `HashEmbedder` is a deterministic
bag-of-words baseline with no dependencies, used in tests and as a fallback. `OllamaEmbedder`
calls an embedding model served by the same Ollama servers as the agent model.
"""
from __future__ import annotations

import hashlib
import math
import re
import time

import requests


def _norm(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n else v


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))          # inputs are unit vectors


class HashEmbedder:
    name = "hash-bow-512"

    def __init__(self, dim: int = 512):
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.dim
            for w in re.findall(r"[a-z]+", t.lower()):
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1.0
            out.append(_norm(v))
        return out


class OllamaEmbedder:
    """`prefix` is prepended to every text (nomic-embed-text requires a task prefix; Memp's
    retrieval is task-to-task, so keys and queries get the same one)."""

    def __init__(self, base_url: str, model: str, prefix: str = "", timeout: float = 600,
                 batch: int = 16, retries: int = 3):
        self.url = base_url.rstrip("/").removesuffix("/v1") + "/api/embed"
        self.model, self.prefix, self.timeout, self.name = model, prefix, timeout, f"ollama:{model}"
        self.batch, self.retries = batch, retries

    def _post(self, texts: list[str]) -> list[list[float]]:
        last = None
        for attempt in range(self.retries):
            try:
                r = requests.post(self.url, json={"model": self.model, "input": [self.prefix + t for t in texts]},
                                  timeout=self.timeout)
                r.raise_for_status()
                return [_norm(v) for v in r.json()["embeddings"]]
            except requests.RequestException as e:   # first call may wait for the model to load
                last = e
                time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"embedding failed after {self.retries} tries") from last

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for i in range(0, len(texts), self.batch):
            out += self._post(texts[i:i + self.batch])
        return out


def make_embedder(cfg: dict | None):
    cfg = cfg or {"type": "hash"}
    if cfg.get("type", "hash") == "hash":
        return HashEmbedder(cfg.get("dim", 512))
    if cfg["type"] == "ollama":
        return OllamaEmbedder(cfg["base_url"], cfg["model"], prefix=cfg.get("prefix", ""))
    raise ValueError(f"unknown embedder {cfg['type']!r}")
