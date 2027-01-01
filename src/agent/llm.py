"""Minimal client for any OpenAI-compatible chat endpoint (Ollama /v1, vLLM, mock)."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass

import requests

log = logging.getLogger(__name__)


@dataclass
class LLMReply:
    text: str
    prompt_tokens: int
    completion_tokens: int


class LLMClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = 1.0,
        top_p: float = 1.0,
        max_tokens: int = 256,
        timeout_s: float = 300,
        retries: int = 3,
        stop: list[str] | None = None,
        reasoning_effort: str | None = None,
    ):
        self.reasoning_effort = reasoning_effort   # "none" = thinking off (Ollama /v1); None = field not sent
        self.stop = stop
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.model, self.temperature, self.top_p = model, temperature, top_p
        self.max_tokens, self.timeout_s, self.retries = max_tokens, timeout_s, retries

    def chat(self, messages: list[dict], seed: int | None = None) -> LLMReply:
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
        }
        if seed is not None:
            body["seed"] = seed
        if self.reasoning_effort is not None:
            body["reasoning_effort"] = self.reasoning_effort
        if self.stop:
            body["stop"] = self.stop
        last: Exception | None = None
        for attempt in range(self.retries):
            try:
                r = requests.post(self.url, json=body, timeout=self.timeout_s)
                r.raise_for_status()
                data = r.json()
                usage = data.get("usage") or {}
                return LLMReply(
                    text=data["choices"][0]["message"]["content"] or "",
                    prompt_tokens=int(usage.get("prompt_tokens", 0)),
                    completion_tokens=int(usage.get("completion_tokens", 0)),
                )
            except (requests.RequestException, KeyError, ValueError) as e:
                last = e
                log.warning("LLM call failed (%s), attempt %d/%d", e, attempt + 1, self.retries)
                time.sleep(2**attempt)
        raise RuntimeError(f"LLM unreachable after {self.retries} attempts: {last}")
