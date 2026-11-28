"""Optional local model through Ollama (free, no account). The system runs without it."""
from __future__ import annotations

import json
import os
import urllib.request


class Ollama:
    def __init__(self, model: str | None = None, host: str | None = None):
        self.model = model or os.environ.get("PROOFFOLIO_MODEL", "qwen3:4b")
        self.host = host or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.host = self.host.replace("//0.0.0.0", "//127.0.0.1")   # a listen address is not a connect address

    def available(self) -> bool:
        try:
            with urllib.request.urlopen(self.host + "/api/tags", timeout=3) as r:
                names = [m["name"] for m in json.load(r).get("models", [])]
            return any(n == self.model or n.startswith(self.model + ":") for n in names)
        except Exception:
            return False

    def _call(self, prompt: str, as_json: bool, max_tokens: int = 500) -> str:
        opts = {"temperature": 0, "seed": 0, "num_ctx": int(os.environ.get("PROOFFOLIO_NUM_CTX", "4096")),
                "num_predict": max_tokens}
        if os.environ.get("PROOFFOLIO_NUM_GPU") is not None:      # "0" forces CPU
            opts["num_gpu"] = int(os.environ["PROOFFOLIO_NUM_GPU"])
        body = {"model": self.model, "prompt": prompt, "stream": False, "think": False, "options": opts,
                "keep_alive": "10m"}
        if as_json:
            body["format"] = "json"
        req = urllib.request.Request(self.host + "/api/generate", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r).get("response", "")

    def text(self, prompt: str) -> str:
        return self._call(prompt, False, 120).strip()

    def json(self, prompt: str):
        return json.loads(self._call(prompt, True))


def get_llm(want: bool = True):
    if not want:
        return None
    m = Ollama()
    return m if m.available() else None
