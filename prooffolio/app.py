"""Workflow state: analyze -> escalate -> approve -> publish -> undo. Every step is permission-checked and logged."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .course import CourseFiles
from .decide import decide, detect_tech
from .extract import TECH
from .ledger import Ledger
from .model import Decision, Route, Verdict
from .portfolio import Portfolio
from .repo import PermissionDenied, ReadOnlyRepo


# ---------------------------------------------------------------- claim drafting
def _readme(repo) -> str:
    for f in repo.files:
        if "/" not in f and f.lower().startswith("readme"):
            return repo.read(f, 30000)
    return ""


def _plain(md: str) -> str:
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    md = re.sub(r"<[^>]+>", " ", md)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    return md.replace("**", "").replace("__", "")


def draft_rule(repo, student) -> list:
    """Drafts claims without a model: what the README says, plus a few facts read straight from git."""
    out = []
    verbs = re.compile(r"\b(implements?|built|builds?|supports?|trains?|trained|runs?|written|derived|includes?|"
                       r"provides?|measured|loads?|executes?|simulates?|computes?|generates?)\b", re.I)
    for line in _plain(_readme(repo)).split("\n"):
        line = line.strip().lstrip("-*#>| ").strip()
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z`])", line):
            sent = sent.strip()
            if 35 <= len(sent) <= 230 and "|" not in sent and (verbs.search(sent) or "`" in sent) and not sent.endswith(":"):
                out.append((sent, "agent:rule(readme)"))
    out = out[:8]
    n_mine = sum(1 for c in repo.commits if repo.is_student(c["author"], student))
    if len(repo.authors) == 1:
        out.append((f"Sole author of this repository ({n_mine} commits)", "agent:rule(git)"))
    else:
        out.append((f"Authored {n_mine} commits in a repository with {len(repo.authors)} contributors", "agent:rule(git)"))
    if repo.test_files:
        out.append((f"Wrote tests in `{repo.test_files[0]}`", "agent:rule(git)"))
    for name in list(TECH)[18:]:
        hits = [h for h in detect_tech(repo, name) if repo.student_commits(h[0], student)]
        if hits and sum(1 for o in out if o[1] == "agent:rule(git)") < 5:
            out.append((f"Used {name} in `{hits[0][0]}`", "agent:rule(git)"))
    return out


def draft_llm(repo, student, llm) -> list:
    tree = "\n".join(repo.files[:70])
    prompt = (f"You help a student write portfolio claims about their own repository.\nFILES:\n{tree}\n\nREADME:\n"
              f"{_plain(_readme(repo))[:4500]}\n\nWrite 8 short first-person-implied portfolio claims (max 25 words each) "
              "about what the student built, measured or knows. Where possible name the file in backticks. "
              'Reply as JSON: {"claims": ["...", "..."]}')
    try:
        claims = llm.json(prompt).get("claims", [])
    except Exception:
        return []
    return [(c.strip(), f"agent:llm:{llm.model}") for c in claims if isinstance(c, str) and 15 < len(c) < 300][:10]


# ---------------------------------------------------------------- session
class Session:
    def __init__(self, workspace, llm=None):
        self.ws = Path(workspace)
        self.ws.mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.ws / "ledger.jsonl")
        self.portfolio = Portfolio(self.ws / "portfolio")
        self.llm = llm
        self.repo = None
        self.course = None
        self.claims: dict = {}
        self.meta = {"source": "", "rev": "", "student": "", "publishes": {}, "course": ""}
        sp = self.ws / "state.json"
        if sp.exists():
            st = json.loads(sp.read_text(encoding="utf-8"))
            self.meta = st["meta"]
            self.claims = {k: Decision.from_dict(v) for k, v in st["claims"].items()}
            if self.meta["source"]:
                try:
                    self.repo = ReadOnlyRepo.open(self.meta["source"], self.meta["rev"], self.ledger)
                except Exception:
                    self.repo = None
            if self.meta.get("course"):
                try:
                    self.course = CourseFiles(self.meta["course"], self.ledger)
                except Exception:
                    self.course = None

    def _save(self):
        (self.ws / "state.json").write_text(json.dumps(
            {"meta": self.meta, "claims": {k: v.to_dict() for k, v in self.claims.items()}}, indent=1), encoding="utf-8")

    def _log_decision(self, d: Decision, actor="agent"):
        self.ledger.append(actor, "decision", {
            "claim_id": d.claim_id, "text": d.text, "origin": d.origin, "claim_type": d.claim_type.value,
            "type_rule": d.type_rule, "verdict": d.verdict.value, "confidence": d.confidence, "route": d.route.value,
            "digest": d.digest(), "evidence": [f"{e.status}: {e.detail}" for e in d.evidence]})

    def _deny(self, actor, what, why):
        self.ledger.append(actor, "permission.denied", {"attempted": what, "reason": why})
        raise PermissionDenied(why)

    # ---- steps ---------------------------------------------------------------------------
    def analyze(self, source: str, student: str | None = None, rev: str | None = None, draft: bool = True,
                course: str | None = None) -> list:
        new_course = CourseFiles(course, self.ledger) if course and course.strip() else None   # fail before any state changes
        self.repo = ReadOnlyRepo.open(source, rev, self.ledger)
        self.course = new_course
        student = student or self.repo.default_student
        self.meta.update(source=self.repo.source, rev=self.repo.rev, student=student,
                         course=str(self.course.root) if self.course else "")
        self.claims = {}
        self.ledger.append("agent", "repo.read", {"source": self.repo.source, "rev": self.repo.rev, "student": student,
                                                  "access": "read-only bare clone; no code executed",
                                                  "commits": len(self.repo.commits), "files": len(self.repo.files)})
        if self.course is not None:
            self.ledger.append("agent", "course.read", {
                "folder": str(self.course.root), "files": len(self.course.files), "skipped": self.course.skipped,
                "manifest_sha256": self.course.manifest,
                "access": "read-only, text files inside the folder only; nothing executed",
                "weight": "no commit history: can back a self-attested claim, never an EARNED one"})
        if draft:
            drafts = draft_rule(self.repo, student)
            if self.llm is not None:
                drafts += draft_llm(self.repo, student, self.llm)
            for text, origin in drafts:
                self.add_claim(text, origin, save=False)
        self._save()
        return list(self.claims.values())

    def add_claim(self, text: str, origin: str = "student", save: bool = True) -> Decision:
        if self.repo is None:
            raise ValueError("analyze a repository first")
        d = decide(self.repo, text, self.meta["student"], self.llm, origin, course=self.course)
        self.claims[d.claim_id] = d
        self._log_decision(d)
        if save:
            self._save()
        return d

    def respond(self, claim_id: str, kind: str, value: str, human: str) -> Decision:
        """The student's answer to an escalation: pointer | reword | attest | withdraw."""
        d = self.claims[claim_id]
        actor = f"human:{human}"
        if not human.strip():
            self._deny("agent", f"respond:{kind}", "only a named human can answer an escalation")
        if kind == "withdraw":
            d.status = "withdrawn"
            self.ledger.append(actor, "claim.withdrawn", {"claim_id": claim_id})
        elif kind == "attest":
            if d.route == Route.BLOCK:
                self._deny(actor, "attest", "a claim the repository contradicts cannot be attested; reword it")
            d.attested_by = human
            self.ledger.append(actor, "claim.attested", {"claim_id": claim_id, "digest": d.digest(),
                                                         "note": "will be published marked SELF-ATTESTED"})
        elif kind in ("pointer", "reword"):
            v = value.strip()
            if kind == "pointer":
                if re.fullmatch(r"[A-Za-z_]\w*", v) and not re.fullmatch(r"[0-9a-f]{7,40}", v):
                    v = f"`{v}`"
                new_text = f"{d.text.rstrip('.')} (see {v})"
            else:
                new_text = v
            del self.claims[claim_id]
            new = decide(self.repo, new_text, self.meta["student"], self.llm, d.origin, course=self.course)
            self.claims[new.claim_id] = new
            self.ledger.append(actor, "claim.amended", {"old": claim_id, "new": new.claim_id, "kind": kind, "value": value})
            self._log_decision(new)
            d = new
        else:
            raise ValueError("kind must be pointer, reword, attest or withdraw")
        self._save()
        return d

    def approve(self, claim_id: str, actor: str) -> dict:
        d = self.claims[claim_id]
        if not actor.startswith("human:") or len(actor) <= 6:
            self._deny(actor, f"approve {claim_id}", "only a named human can approve publishing")
        if d.route == Route.BLOCK:
            self._deny(actor, f"approve {claim_id}", "blocked claims cannot be approved (the repository contradicts them)")
        if d.route == Route.ASK and not d.attested_by:
            self._deny(actor, f"approve {claim_id}", "this claim is in the escalation queue: answer it or attest it first")
        if d.status not in ("open", "undone"):
            self._deny(actor, f"approve {claim_id}", f"claim is {d.status}")
        d.status = "approved"
        e = self.ledger.append(actor, "approval", {"claim_id": claim_id, "digest": d.digest(), "text": d.text})
        self._save()
        return e

    def publish(self, claim_id: str, actor: str = "agent") -> str:
        """The agent may call this, but it only succeeds when the log holds a human approval of exactly this decision."""
        d = self.claims[claim_id]
        es = self.ledger.entries()
        last_undo = max([e["seq"] for e in es if e["action"] == "undo" and e["data"]["claim_id"] == claim_id], default=0)
        ok = [e for e in es if e["action"] == "approval" and e["data"]["claim_id"] == claim_id
              and e["data"]["digest"] == d.digest() and e["seq"] > last_undo and e["actor"].startswith("human:")]
        if not ok or d.status != "approved":
            self._deny(actor, f"publish {claim_id}", "no human approval on record for this exact claim and evidence")
        commit = self.portfolio.publish(d, ok[-1]["actor"][6:])
        d.status = "published"
        self.meta["publishes"][claim_id] = commit
        self.ledger.append(actor, "publish", {"claim_id": claim_id, "portfolio_commit": commit,
                                              "approval_seq": ok[-1]["seq"], "reversible": True})
        self._save()
        return commit

    def undo(self, claim_id: str, human: str, reason: str) -> str:
        d = self.claims[claim_id]
        if d.status != "published":
            raise ValueError("only a published claim can be undone")
        if not human.strip():
            self._deny("agent", f"undo {claim_id}", "only a named human can undo a publish")
        new = self.portfolio.undo(self.meta["publishes"][claim_id])
        d.status = "undone"
        self.ledger.append(f"human:{human}", "undo", {"claim_id": claim_id, "reverted_commit": self.meta["publishes"][claim_id],
                                                      "revert_commit": new, "reason": reason})
        self._save()
        return new

    def view(self) -> dict:
        order = {Route.ASK: 0, Route.PUBLISH: 1, Route.BLOCK: 2}
        cl = sorted(self.claims.values(), key=lambda d: (order[d.route], -d.confidence))
        return {"meta": self.meta, "course_files": len(self.course.files) if self.course else 0, "claims": [c.to_dict() for c in cl], "portfolio": self.portfolio.entries(),
                "ledger": self.ledger.entries()[-200:], "chain": self.ledger.verify(),
                "llm": self.llm.model if self.llm else None,
                "counts": {v.value: sum(1 for c in cl if c.verdict == v) for v in Verdict}}
