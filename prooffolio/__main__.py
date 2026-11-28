"""Command line: python -m prooffolio serve | check | analyze | log"""
from __future__ import annotations

import argparse
import json
import sys

from .app import Session
from .decide import decide
from .ledger import Ledger
from .llm import get_llm
from .repo import ReadOnlyRepo


def _print(d):
    print(f"\n[{d.verdict.value}] confidence {d.confidence:.2f} -> {d.route.value}   ({d.claim_type.value}: {d.type_rule})")
    print(f"  claim: {d.text}")
    for e in d.evidence:
        mark = {"supports": "+", "contradicts": "x", "missing": "?", "info": "i"}[e.status]
        print(f"   {mark} {e.detail}")
    if d.question:
        print(f"  -> {d.question}")
    for g in d.gaps:
        print(f"  gap [{g.source}] {g.skill}: {g.task}")


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="prooffolio", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="start the web UI")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--workspace", default="workspace")
    s.add_argument("--llm", action="store_true", help="use a local Ollama model for drafting and wording")
    c = sub.add_parser("check", help="check one or more claims against a repository")
    c.add_argument("source")
    c.add_argument("claims", nargs="+")
    c.add_argument("--student")
    c.add_argument("--course", help="local folder of course files (weaker evidence: attest-only)")
    c.add_argument("--json", action="store_true")
    a = sub.add_parser("analyze", help="draft claims from a repository and check each one")
    a.add_argument("source")
    a.add_argument("--student")
    a.add_argument("--course", help="local folder of course files (weaker evidence: attest-only)")
    a.add_argument("--workspace", default="workspace")
    a.add_argument("--llm", action="store_true")
    l = sub.add_parser("log", help="verify the hash chain of the action log")
    l.add_argument("--workspace", default="workspace")
    args = ap.parse_args(argv)

    if args.cmd == "serve":
        from .server import make_server
        sess = Session(args.workspace, get_llm(args.llm))
        srv = make_server(sess, args.port)
        print(f"ProofFolio is running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
        print(f"model: {sess.llm.model if sess.llm else 'none (rules only)'}; workspace: {sess.ws.resolve()}")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
    elif args.cmd == "check":
        repo = ReadOnlyRepo.open(args.source)
        course = None
        if args.course:
            from .course import CourseFiles
            course = CourseFiles(args.course)
        ds = [decide(repo, t, args.student, course=course) for t in args.claims]
        if args.json:
            print(json.dumps([d.to_dict() for d in ds], indent=1))
        else:
            print(f"{repo.source} @ {repo.rev[:10]}  student: {args.student or repo.default_student}")
            for d in ds:
                _print(d)
    elif args.cmd == "analyze":
        sess = Session(args.workspace, get_llm(args.llm))
        for d in sess.analyze(args.source, args.student, course=args.course):
            _print(d)
        v = sess.view()["counts"]
        print(f"\n{v}  (nothing was published: publishing needs a human approval in the UI)")
    elif args.cmd == "log":
        r = Ledger(f"{args.workspace}/ledger.jsonl").verify()
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
