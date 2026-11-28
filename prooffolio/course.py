"""Course files: a second, weaker evidence source (homework, lab reports, notebooks in a local folder).

A folder on disk has no commit history, so nobody can check who wrote a file in it. The rule that follows:

    A course file can never make a claim EARNED, and it can never unlock publishing by itself.
    It can only turn "nothing backs this" into "this exact file (sha256) backs it, if the student
    vouches that the file is their own work". The claim then publishes marked SELF-ATTESTED with
    the file hash pinned; if the file changes, the old approval stops matching.

Access is read-only and limited to text files inside the folder. Nothing is executed (notebooks are
parsed as JSON, never run) and nothing is written.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .model import Evidence
from .repo import PermissionDenied, RepoError

TEXT_EXT = {".py", ".ipynb", ".md", ".txt", ".tex", ".rst", ".csv", ".tsv", ".json", ".yaml", ".yml", ".r", ".m",
            ".jl", ".java", ".c", ".h", ".cpp", ".hpp", ".cs", ".js", ".ts", ".go", ".rs", ".sql", ".html", ".sh",
            ".f90", ".nb", ".org"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".ipynb_checkpoints", ".idea", ".vscode"}
MAX_BYTES = 1_000_000
MAX_FILES = 500


class CourseFiles:
    def __init__(self, folder: str, ledger=None):
        root = Path(str(folder).strip().strip('"')).expanduser()
        if not root.is_dir():
            raise RepoError(f"course folder not found: {folder}")
        self.root = root.resolve()
        self.ledger = ledger
        self.files: dict = {}       # relative posix path -> sha256 of the bytes that were read
        self.skipped = 0
        self._text: dict = {}
        for base, dirs, names in os.walk(self.root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            for n in sorted(names):
                p = Path(base) / n
                try:
                    inside = p.resolve().is_relative_to(self.root)     # a link pointing out of the folder is not read
                    if (not inside or p.suffix.lower() not in TEXT_EXT or p.stat().st_size > MAX_BYTES
                            or len(self.files) >= MAX_FILES):
                        self.skipped += 1
                        continue
                    raw = p.read_bytes()
                except OSError:
                    self.skipped += 1
                    continue
                rel = p.relative_to(self.root).as_posix()
                self.files[rel] = hashlib.sha256(raw).hexdigest()
                self._text[rel] = self._decode(rel, raw)

    @staticmethod
    def _decode(rel: str, raw: bytes) -> str:
        text = raw.decode("utf-8", "replace")
        if rel.lower().endswith(".ipynb"):
            try:    # the cell sources only; outputs are not evidence of authorship and the notebook is never run
                cells = json.loads(text).get("cells", [])
                return "\n".join("".join(c.get("source", "")) if isinstance(c.get("source"), list)
                                 else str(c.get("source", "")) for c in cells)
            except (ValueError, AttributeError):
                return ""
        return text

    @property
    def manifest(self) -> str:
        """One hash over every file that was read: the log records exactly what the agent saw."""
        return hashlib.sha256("\n".join(f"{k}:{v}" for k, v in sorted(self.files.items())).encode()).hexdigest()

    def read(self, rel: str) -> str:
        rel = rel.replace("\\", "/")
        if rel not in self.files:
            why = f"course-file access is limited to the {len(self.files)} text files indexed inside the course folder"
            if self.ledger is not None:
                self.ledger.append("agent", "permission.denied", {"attempted": f"read course file {rel}", "reason": why})
            raise PermissionDenied(why)
        return self._text[rel]

    def find_path(self, ref: str):
        clean = ref.strip("./").replace("\\", "/").lower()
        if not clean:
            return None
        for rel in self.files:
            low = rel.lower()
            if low == clean or low.endswith("/" + clean):
                return rel
        return None

    def grep(self, word: str, only: str | None = None):
        """First line containing the word (case-insensitive, whole token start). Returns (rel, line_no, line) or None."""
        pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(word), re.I)
        for rel in ([only] if only else self.files):
            for i, line in enumerate(self._text.get(rel, "").split("\n"), 1):
                if pat.search(line):
                    return rel, i, line.strip()[:80]
        return None


ATTEST = "Authorship unverified: a course folder has no commit history."


def _ev(detail, rel, sha, line=None):
    ptr = {"path": rel, "sha256": sha, "source": "course-files"}
    if line:
        ptr["line"] = line
    return Evidence("course-file", "missing", "", detail, ptr)


def apply_course(course: CourseFiles, ev: list) -> list:
    """Re-reads the unbacked parts of a decision against the course folder.

    Only ever rewrites one non-supporting item into another non-supporting item with a pinned file hash, so the
    verdict can move from CONTRADICTED ("no such file") to CLAIMED_ONLY, never to EARNED.
    """
    out = []
    cited = []
    for e in ev:
        new = e
        if e.check == "path" and e.status in ("contradicts", "missing") and "was deleted" not in e.detail:
            rel = course.find_path(e.pointer.get("path", ""))
            if rel:
                sha = course.files[rel]
                n = course.read(rel).count("\n") + 1
                new = _ev(f"{rel} is not in the repository; it is in the course folder ({n} lines, sha256 {sha[:12]}). "
                          + ATTEST, rel, sha)
                cited.append(rel)
        out.append(new)
    final = []
    for e in out:
        new = e
        if e.check == "symbol" and e.status == "contradicts" and e.pointer.get("symbol"):
            name = e.pointer["symbol"]
            # If the claim names a repository file, the symbol has to be there: a course file does not excuse it.
            names_repo_file = any(x.check == "path" for x in out)
            hit = next((h for h in (course.grep(name, r) for r in cited) if h), None)
            if hit is None and not names_repo_file:
                hit = course.grep(name)
            if hit:
                sha = course.files[hit[0]]
                new = _ev(f"`{name}` is not in the repository; it appears in course file {hit[0]}:{hit[1]} "
                          f"(sha256 {sha[:12]}): \"{hit[2]}\". " + ATTEST, hit[0], sha, hit[1])
        elif (e.check == "term" and e.status == "missing" and "'" in e.detail
              and ("only in prose" in e.detail or "nothing in the repository" in e.detail)):
            word = e.detail.split("'")[1]
            hit = course.grep(word)
            if hit:
                sha = course.files[hit[0]]
                new = _ev(f"'{word}' is not backed by the repository; it appears in course file {hit[0]}:{hit[1]} "
                          f"(sha256 {sha[:12]}): \"{hit[2]}\". " + ATTEST, hit[0], sha, hit[1])
        final.append(new)
    return final
