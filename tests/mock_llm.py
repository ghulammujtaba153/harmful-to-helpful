"""Deterministic OpenAI-compatible mock LLM, so the whole loop runs with no GPU.

It reads the admissible commands from the prompt and picks one by hashing the
prompt and the request seed. With `invalid_rate` it sometimes answers with a
stale-syntax command ("put X in Y"), to exercise rejected-action counting.

    python tests/mock_llm.py --port 8765      # manual laptop runs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CMD_RE = re.compile(r"^- (.+)$", re.MULTILINE)


def choose(prompt: str, seed: int, invalid_rate: float = 0.1) -> str:
    h = int(hashlib.sha256(f"{seed}|{prompt}".encode()).hexdigest(), 16)
    cmds = CMD_RE.findall(prompt.split("Admissible commands:")[-1])
    if not cmds or (h % 1000) / 1000 < invalid_rate:
        return "Think: I will use the old syntax.\nAction: put apple 1 in countertop 1"
    # prefer goal-directed commands so some episodes succeed
    for verb in ("move", "take"):
        hits = [c for c in cmds if c.startswith(verb)]
        if hits and (h >> 10) % 3:
            return f"Think: progress.\nAction: {hits[0]}"
    return f"Think: explore.\nAction: {cmds[(h >> 20) % len(cmds)]}"


class _Handler(BaseHTTPRequestHandler):
    invalid_rate = 0.1

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = body["messages"][-1]["content"]
        text = choose(prompt, int(body.get("seed", 0)), self.invalid_rate)
        resp = {
            "choices": [{"message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": len(prompt) // 4, "completion_tokens": len(text) // 4},
        }
        data = json.dumps(resp).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):  # silence
        pass


class MockLLMServer:
    def __init__(self, port: int = 0, invalid_rate: float = 0.1):
        handler = type("H", (_Handler,), {"invalid_rate": invalid_rate})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
        self.base_url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"
        self._t = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    with MockLLMServer(a.port) as s:
        print(f"mock LLM at {s.base_url}  (Ctrl+C to stop)")
        threading.Event().wait()
