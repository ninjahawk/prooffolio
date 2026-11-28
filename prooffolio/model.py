"""Typed decisions. Every value the system decides is one of these enums, never free text."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from enum import Enum


class ClaimType(str, Enum):
    CODE = "code"
    RESULT = "result"
    SKILL = "skill"
    COLLABORATION = "collaboration"


class Verdict(str, Enum):
    EARNED = "EARNED"              # every checkable part of the claim has evidence in the repo
    CLAIMED_ONLY = "CLAIMED_ONLY"  # nothing against it, but something is not backed by evidence
    CONTRADICTED = "CONTRADICTED"  # the repo contains evidence against it


class Route(str, Enum):
    PUBLISH = "publish"            # eligible for one-click human approval
    ASK = "ask-the-student"        # goes to the escalation queue with a specific question
    BLOCK = "block"                # cannot be published in this wording


# Confidence thresholds (Decision 3). Kept here so they are inspectable and testable.
PUBLISH_THRESHOLD = 0.80


@dataclass
class Evidence:
    check: str      # which deterministic check produced this
    status: str     # supports | contradicts | missing | info
    strength: str   # strong | weak | ""
    detail: str     # human-readable sentence
    pointer: dict = field(default_factory=dict)  # commit / path / line / blob hash


@dataclass
class KnowledgeGap:
    skill: str
    task: str
    source: str     # "rule" or "llm:<model>"; LLM text is always labeled


@dataclass
class Decision:
    claim_id: str
    text: str
    repo: str
    rev: str
    student: str
    claim_type: ClaimType
    type_rule: str
    verdict: Verdict
    confidence: float
    confidence_parts: dict
    route: Route
    question: str
    suggestions: list
    evidence: list
    gaps: list
    origin: str = "student"        # who wrote the claim text: student | agent:rule | agent:llm:<model>
    attested_by: str = ""          # set when a human vouches for a CLAIMED_ONLY claim
    status: str = "open"           # open | approved | published | withdrawn | undone

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("claim_type", "verdict", "route"):
            d[k] = getattr(self, k).value
        return d

    @staticmethod
    def from_dict(d: dict) -> "Decision":
        d = dict(d)
        d["claim_type"] = ClaimType(d["claim_type"])
        d["verdict"] = Verdict(d["verdict"])
        d["route"] = Route(d["route"])
        d["evidence"] = [Evidence(**e) for e in d["evidence"]]
        d["gaps"] = [KnowledgeGap(**g) for g in d["gaps"]]
        return Decision(**d)

    def digest(self) -> str:
        """Hash of what a human approves. If the claim or its evidence changes, old approvals stop matching."""
        core = {
            "text": self.text, "repo": self.repo, "rev": self.rev, "verdict": self.verdict.value,
            "route": self.route.value, "attested_by": self.attested_by,
            "evidence": [[e.check, e.status, e.detail] for e in self.evidence],
        }
        return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]
