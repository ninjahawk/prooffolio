"""Append-only, hash-chained action log (JSONL). Every decision, approval, denial, publish and undo lands here."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

GENESIS = "0" * 64


def _hash(entry: dict) -> str:
    body = {k: entry[k] for k in ("seq", "ts", "actor", "action", "data", "prev")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def entries(self) -> list:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def append(self, actor: str, action: str, data: dict) -> dict:
        """actor is 'agent', 'system' or 'human:<name>'. The file is only ever opened in append mode."""
        with self._lock:
            es = self.entries()
            prev = es[-1]["hash"] if es else GENESIS
            e = {"seq": len(es) + 1, "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "actor": actor, "action": action,
                 "data": data, "prev": prev}
            e["hash"] = _hash(e)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(e, sort_keys=True, ensure_ascii=False) + "\n")
            return e

    def verify(self) -> dict:
        """Recomputes the chain. Any edited, removed or reordered entry breaks it at a known position."""
        prev = GENESIS
        try:
            es = self.entries()
        except json.JSONDecodeError as ex:
            return {"ok": False, "entries": 0, "broken_at": None, "reason": f"unreadable line: {ex}"}
        for i, e in enumerate(es, 1):
            if e.get("seq") != i:
                return {"ok": False, "entries": len(es), "broken_at": i, "reason": "sequence gap (entry removed or reordered)"}
            if e.get("prev") != prev:
                return {"ok": False, "entries": len(es), "broken_at": i, "reason": "previous-hash mismatch"}
            if e.get("hash") != _hash(e):
                return {"ok": False, "entries": len(es), "broken_at": i, "reason": "entry content was changed"}
            prev = e["hash"]
        return {"ok": True, "entries": len(es), "broken_at": None, "reason": "", "head": prev}
