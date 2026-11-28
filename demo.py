"""Scripted walk through the whole workflow, including a wrong decision and its undo.

    python demo.py [github-url]

Uses a fresh workspace (workspace-demo/) and prints every step. The same steps can be done by hand in the
web UI (python -m prooffolio serve). The transcript of one run is saved in docs/demo-transcript.txt.
"""
import os
import shutil
import stat
import sys
from pathlib import Path

from prooffolio.app import Session
from prooffolio.repo import PermissionDenied

URL = sys.argv[1] if len(sys.argv) > 1 else "https://github.com/ninjahawk/VirtualPC"
WS = Path("workspace-demo")


def show(d):
    print(f"   [{d.verdict.value}] confidence {d.confidence:.2f} -> {d.route.value} | {d.text}")
    for e in d.evidence:
        if e.status != "supports" or e.strength == "strong":
            print(f"        {dict(supports='+', contradicts='x', missing='?', info='i')[e.status]} {e.detail}")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    def force(fn, path, _):                 # git marks its object files read-only on Windows
        os.chmod(path, stat.S_IWRITE)
        fn(path)
    if WS.exists():
        shutil.rmtree(WS, onerror=force)
    s = Session(WS)

    print(f"1. The agent reads {URL} (read-only) and drafts claims from the README and git history")
    for d in s.analyze(URL):
        show(d)

    if "VirtualPC" not in URL:
        print("\n(The remaining steps use claims written for the VirtualPC repository.)")
        return

    print("\n2. The student adds their own claims. Three are false.")
    good = s.add_claim("Implemented an 8-bit ripple-carry adder, `add8`, in alu.py")
    fake = s.add_claim("Fixed the stack pointer overflow in commit 4be7a91c")
    skill = s.add_claim("Trained the Pong network using PyTorch")
    vague = s.add_claim("Built a two-pass assembler with labels")
    wrong = s.add_claim("The `CPU` class in cpu.py is a 64-bit CPU")
    for d in (good, fake, skill, vague, wrong):
        show(d)

    print("\n3. Permissions: the agent tries to publish on its own, and to approve its own work")
    for attempt in (lambda: s.publish(good.claim_id, "agent"), lambda: s.approve(good.claim_id, "agent"),
                    lambda: s.approve(fake.claim_id, "human:Nathan"), lambda: s.repo.git("push")):
        try:
            attempt()
        except PermissionDenied as ex:
            print(f"   DENIED and logged: {ex}")

    print("\n4. Escalation: the vague claim is in the queue. The student points to the function.")
    print(f"   question: {vague.question}")
    fixed = s.respond(vague.claim_id, "pointer", "assemble", "Nathan")
    show(fixed)

    print("\n5. Human approval, then publish (each publish is one commit in the portfolio repo)")
    for d in (good, fixed, wrong):
        s.approve(d.claim_id, "human:Nathan")
        print(f"   published {d.claim_id} as portfolio commit {s.publish(d.claim_id, 'agent')[:10]}")

    print("\n6. The wrong decision. ProofFolio marked this EARNED and it is false: the CPU is 8-bit.")
    print(f"   \"{wrong.text}\"")
    print("   The checks confirmed the file, the class, the authorship and the vocabulary. They cannot read meaning.")
    print("   The student approved it by mistake. A reviewer notices. Undo:")
    rev = s.undo(wrong.claim_id, "Nathan", "claim is false: the CPU is 8-bit, not 64-bit")
    print(f"   reverted with portfolio commit {rev[:10]}; portfolio now has {len(s.portfolio.entries())} entries")
    try:
        s.publish(wrong.claim_id, "agent")
    except PermissionDenied as ex:
        print(f"   re-publish attempt DENIED: {ex}")

    print("\n7. The action log (append-only, hash-chained)")
    for e in s.ledger.entries():
        print(f"   {e['seq']:>3} {e['actor']:<13} {e['action']:<18} {e['hash'][:12]}  "
              f"{str(e['data'].get('text') or e['data'].get('reason') or e['data'].get('attempted') or e['data'].get('source') or '')[:70]}")
    print(f"   chain check: {s.ledger.verify()}")
    print(f"\nPortfolio written to {s.portfolio.dir / 'PORTFOLIO.md'}")


if __name__ == "__main__":
    main()
