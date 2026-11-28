"""The published portfolio: its own small git repo. One publish = one commit, so every publish can be reverted."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

BADGE = {"EARNED": "VERIFIED", "CLAIMED_ONLY": "SELF-ATTESTED"}


class Portfolio:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.dir.mkdir(parents=True, exist_ok=True)
        if not (self.dir / ".git").exists():
            self._git("init", "-q", "-b", "main")
            self._write({})
            self._git("add", "-A")
            self._git("commit", "-q", "-m", "empty portfolio")
        elif not (self.dir / "portfolio.json").exists():
            self._write({})

    def _git(self, *args) -> str:
        r = subprocess.run(["git", "-c", "user.name=ProofFolio", "-c", "user.email=prooffolio@localhost",
                            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                           cwd=self.dir, capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(f"portfolio git {args[0]} failed: {r.stderr.decode('utf-8', 'replace')[-300:]}")
        return r.stdout.decode("utf-8", "replace").strip()

    def entries(self) -> dict:
        return json.loads((self.dir / "portfolio.json").read_text(encoding="utf-8"))

    def _write(self, entries: dict):
        (self.dir / "portfolio.json").write_text(json.dumps(entries, indent=2, sort_keys=True), encoding="utf-8")
        lines = ["# Portfolio", "", "Every line below was checked against the repository it cites. VERIFIED means the "
                 "evidence is in git. SELF-ATTESTED means the student vouches for it and the repo does not show it (a course file may be pinned by hash).", ""]
        for e in entries.values():
            lines.append(f"- **[{e['badge']}]** {e['text']}")
            lines.append(f"  - source: {e['repo']} @ `{e['rev'][:10]}` | approved by {e['approved_by']}")
            for p in e["evidence"][:4]:
                lines.append(f"  - {p}")
        (self.dir / "PORTFOLIO.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def publish(self, decision, approved_by: str) -> str:
        entries = self.entries()
        entries[decision.claim_id] = {
            "text": decision.text, "badge": "SELF-ATTESTED" if decision.attested_by else BADGE[decision.verdict.value],
            "repo": decision.repo, "rev": decision.rev, "approved_by": approved_by, "digest": decision.digest(),
            "evidence": [e.detail for e in decision.evidence if e.status == "supports" and e.strength == "strong"]
            + sorted({f"course file {e.pointer['path']} sha256 {e.pointer['sha256']} (authorship attested by the student, "
                      "not verified)" for e in decision.evidence if e.check == "course-file" and decision.attested_by}),
        }
        self._write(entries)
        self._git("add", "-A")
        self._git("commit", "-q", "-m", f"publish {decision.claim_id}: {decision.text[:60]}")
        return self._git("rev-parse", "HEAD")

    def undo(self, commit: str) -> str:
        """Reverts one publish with a new commit. History is kept; nothing is erased."""
        self._git("revert", "--no-edit", commit)
        return self._git("rev-parse", "HEAD")
