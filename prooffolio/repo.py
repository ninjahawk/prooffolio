"""Read-only access to a student's repository.

The agent can only *read* git objects. It never checks files out, never runs the repo's code,
and every git subcommand outside ALLOWED is refused and written to the action log.
"""
from __future__ import annotations

import os
import re
import subprocess
from functools import cached_property
from pathlib import Path

ALLOWED = frozenset({"log", "show", "ls-tree", "cat-file", "rev-parse", "grep", "rev-list"})
URL_RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")

DOC_EXT = {".md", ".rst", ".txt", ".tex", ".bib", ".pdf", ".adoc"}
DOC_NAMES = re.compile(r"(^|/)(readme|license|licence|changelog|contributing|notice|authors|claude|agents)[^/]*$", re.I)
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+$|_test\.[A-Za-z]+$|\.(test|spec)\.[A-Za-z]+$", re.I)
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".zip", ".pdf", ".bin", ".ico", ".woff", ".woff2", ".pt", ".gz"}


BLOB_RE = re.compile(r"[A-Za-z0-9+/=]{120,}")


class PermissionDenied(Exception):
    pass


class RepoError(Exception):
    pass


def home() -> Path:
    return Path(os.environ.get("PROOFFOLIO_HOME", Path.home() / ".prooffolio"))


def is_doc(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return Path(path).suffix.lower() in DOC_EXT or bool(DOC_NAMES.search(path)) or name.startswith(".git")


def is_test(path: str) -> bool:
    return bool(TEST_RE.search(path))


def _run(cmd, timeout=120):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    return subprocess.run(cmd, capture_output=True, env=env, timeout=timeout)


class ReadOnlyRepo:
    def __init__(self, git_dir: Path, source: str, rev: str | None = None, ledger=None):
        self.git_dir = str(git_dir)
        self.source = source
        self.ledger = ledger
        self.rev = self.git("rev-parse", "--verify", (rev or "HEAD") + "^{commit}").strip()

    # ---- opening -------------------------------------------------------------------------
    @classmethod
    def open(cls, source: str, rev: str | None = None, ledger=None, refresh: bool = False) -> "ReadOnlyRepo":
        source = source.strip()
        m = URL_RE.match(source)
        if m:
            dest = home() / "repos" / f"{m.group(1)}__{m.group(2)}.git"
            if refresh and dest.exists():
                _run(["git", "--git-dir", str(dest), "fetch", "--quiet", "origin", "+refs/heads/*:refs/heads/*"], 600)
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                # Bare clone: objects only. No working tree, no hooks run, nothing from the repo executes.
                r = _run(["git", "clone", "--bare", "--quiet", f"https://github.com/{m.group(1)}/{m.group(2)}.git",
                          str(dest)], 900)
                if r.returncode != 0:
                    raise RepoError("could not clone (is the repo public?): " + r.stderr.decode("utf-8", "replace")[-300:])
            return cls(dest, f"https://github.com/{m.group(1)}/{m.group(2)}", rev, ledger)
        p = Path(source)
        if p.is_dir():
            gd = p / ".git" if (p / ".git").exists() else p
            return cls(gd, str(p), rev, ledger)
        raise RepoError("source must be a public https://github.com/<owner>/<repo> URL or a local git folder")

    # ---- the only door to git ------------------------------------------------------------
    def git(self, *args: str, ok_codes=(0,)) -> str:
        if not args or args[0] not in ALLOWED:
            if self.ledger is not None:
                self.ledger.append("agent", "permission.denied", {"git": list(args), "allowed": sorted(ALLOWED)})
            raise PermissionDenied(f"git {args[0] if args else ''} is not a read-only operation")
        r = _run(["git", "-c", "core.quotepath=off", "--git-dir", self.git_dir, *args])
        if r.returncode not in ok_codes:
            raise RepoError(f"git {' '.join(args[:3])}: {r.stderr.decode('utf-8', 'replace')[-300:]}")
        return r.stdout.decode("utf-8", "replace")

    # ---- cached views --------------------------------------------------------------------
    @cached_property
    def commits(self) -> list:
        out = self.git("log", "--date=short", "--format=%H%x1f%an%x1f%ae%x1f%ad%x1f%s%x1f%b%x1e", self.rev)
        rows = []
        for rec in out.split("\x1e"):
            f = rec.strip("\n").split("\x1f")
            if len(f) >= 5:
                rows.append({"sha": f[0], "author": f[1], "email": f[2], "date": f[3], "subject": f[4],
                             "body": f[5] if len(f) > 5 else ""})
        return rows

    @cached_property
    def files(self) -> list:
        return [p for p in self.git("ls-tree", "-r", "--name-only", "-z", self.rev).split("\0") if p]

    @cached_property
    def history(self) -> dict:
        """path -> list of (sha, status letter), newest first. Includes paths that no longer exist."""
        out = self.git("log", "--name-status", "--no-renames", "--format=%x1e%H", self.rev)
        hist: dict = {}
        for rec in out.split("\x1e"):
            lines = [l for l in rec.split("\n") if l.strip()]
            if not lines:
                continue
            sha = lines[0].strip()
            for l in lines[1:]:
                parts = l.split("\t")
                if len(parts) >= 2:
                    hist.setdefault(parts[-1], []).append((sha, parts[0][:1]))
        return hist

    @cached_property
    def _identity(self) -> dict:
        """lower-cased author name -> one display name per person. Two names are the same person when
        they share a name (ignoring case) or an email address."""
        group: dict = {}          # key (name or email) -> group id
        members: dict = {}        # group id -> {display name: commits}
        for c in self.commits:
            keys = [c["author"].lower(), "<" + c["email"].lower() + ">"]
            gids = {group[k] for k in keys if k in group}
            gid = min(gids) if gids else len(members) + 1000 * len(group)
            members.setdefault(gid, {})
            for other in gids - {gid}:
                for n, k in members.pop(other).items():
                    members[gid][n] = members[gid].get(n, 0) + k
                for k2, v in list(group.items()):
                    if v == other:
                        group[k2] = gid
            for k in keys:
                group[k] = gid
            members[gid][c["author"]] = members[gid].get(c["author"], 0) + 1
        out = {}
        for names in members.values():
            display = max(names, key=lambda n: (names[n], len(n)))
            for n in names:
                out[n.lower()] = display
        return out

    @cached_property
    def authors(self) -> dict:
        """display name -> commit count, one entry per person. Co-authored-by trailers count as people."""
        counts: dict = {}
        for c in self.commits:
            who = self._identity[c["author"].lower()]
            counts[who] = counts.get(who, 0) + 1
            for name in re.findall(r"(?im)^co-authored-by:\s*([^<\n]+)", c["body"]):
                counts.setdefault(self._identity.get(name.strip().lower(), name.strip()), 0)
        return dict(sorted(counts.items(), key=lambda kv: -kv[1]))

    @cached_property
    def default_student(self) -> str:
        return next(iter(self.authors), "")

    @cached_property
    def third_party_dirs(self) -> dict:
        """dir -> license file, for folders that carry their own license (vendored code)."""
        dirs = {f.split("/")[0] for f in self.files if "/" in f}
        out = {}
        for f in self.files:
            base = f.rsplit("/", 1)[-1]
            m = re.match(r"(?i)^(?:licen[sc]e|copying|notice)[._-](.+?)(?:\.(?:md|txt))?$", base)
            if "/" not in f and m and m.group(1) in dirs:
                out[m.group(1)] = f
            elif "/" in f and re.match(r"(?i)^(licen[sc]e|copying)(\.(md|txt))?$", base):
                out[f.rsplit("/", 1)[0]] = f
        return out

    # ---- queries -------------------------------------------------------------------------
    def commit(self, prefix: str):
        hits = [c for c in self.commits if c["sha"].startswith(prefix.lower())]
        return hits[0] if len(hits) == 1 else None

    def is_student(self, author: str, student: str) -> bool:
        ident = self._identity
        return ident.get(author.lower(), author).lower() == ident.get(student.lower(), student).lower()

    def student_commits(self, path: str, student: str) -> list:
        by = {c["sha"]: c for c in self.commits}
        return [sha for sha, _ in self.history.get(path, []) if self.is_student(by[sha]["author"], student)]

    def path_authors(self, path: str) -> list:
        by = {c["sha"]: c for c in self.commits}
        return sorted({self._identity[by[sha]["author"].lower()] for sha, _ in self.history.get(path, [])})

    def deleted_in(self, path: str):
        h = self.history.get(path)
        if h and path not in self.files and h[0][1] == "D":
            return h[0][0]
        return None

    def blob(self, path: str) -> str:
        return self.git("rev-parse", f"{self.rev}:{path}").strip()

    def read(self, path: str, limit: int = 20000) -> str:
        return self.git("show", f"{self.rev}:{path}")[:limit]

    def resolve_path(self, ref: str) -> list:
        ref = ref.strip("./").replace("\\", "/")
        if ref in self.files:
            return [ref]
        return [f for f in self.files if f.endswith("/" + ref)]

    def grep(self, pattern: str, fixed: bool = False, icase: bool = True, paths=None, per_file: int = 5) -> list:
        """Search file contents at the pinned commit. Returns [(path, line_no, text)]."""
        args = ["grep", "-n", "-I", "-z", "-m", str(per_file), "-F" if fixed else "-E"]
        if icase:
            args.append("-i")
        args += ["-e", pattern, self.rev]
        keep = None
        if paths is not None:
            if not paths:
                return []
            if len(paths) <= 20:
                args += ["--"] + [":(literal)" + p for p in paths]
            else:               # long lists would overflow the command line: filter afterwards
                keep = set(paths)
        out = self.git(*args, ok_codes=(0, 1))
        hits = []
        for line in out.split("\n"):
            parts = line.split("\0")
            if len(parts) >= 3:
                path = parts[0].split(":", 1)[1] if ":" in parts[0] else parts[0]
                if keep is not None and path not in keep:
                    continue
                if len(parts[2]) > 200 and " " not in parts[2][:200]:
                    continue                      # one long unbroken line: embedded data, not text
                if BLOB_RE.search(parts[2]):
                    continue                      # base64 payload (a notebook image output): letters, not words
                hits.append((path, int(parts[1]) if parts[1].isdigit() else 0, parts[2][:240].strip()))
        return hits

    @cached_property
    def code_files(self) -> list:
        return [f for f in self.files if not is_doc(f) and Path(f).suffix.lower() not in BINARY_EXT]

    @cached_property
    def test_files(self) -> list:
        return [f for f in self.files if is_test(f)]
