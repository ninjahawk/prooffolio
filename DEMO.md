# Demo script (3 minutes)

Setup before recording: `python -m prooffolio serve` in a fresh folder (delete `workspace/` first), browser at
http://127.0.0.1:8765, window at 1280 px wide. Type your name in the "your name" box once. For the "judge picks a
repo" moment, have a second small public repository ready that you did not prepare claims for
(`https://github.com/karpathy/micrograd` works and takes about 7 seconds).

Everything below was run end to end by `python demo.py`; its output is in `docs/demo-transcript.txt`.

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the empty page. | "A portfolio is a list of claims nobody checks. ProofFolio checks each one against the repository, and nothing gets published without me." |
| 0:15 | Paste `https://github.com/karpathy/micrograd`, press Analyze. | "This repository was not prepared. The agent has read-only access: a bare clone, seven git read commands, no code is run. It drafts claims from the README and from git history." |
| 0:30 | Open "All claims". Point at the three badges on one card: type, verdict, route. Open its evidence. | "Three typed decisions per claim. The type is a rule. The verdict comes from deterministic checks: this file exists at this commit with this hash, and this author committed to it. The route comes from a score with a fixed threshold, and every term of the score is listed." |
| 0:50 | Paste `https://github.com/ninjahawk/VirtualPC`, Analyze. In the claim box enter, one at a time: `Fixed the stack pointer overflow in commit 4be7a91c` then `Trained the Pong network using PyTorch` | "Now my own repository, with two lies. The commit does not exist: contradicted, blocked. Nothing imports PyTorch: contradicted, blocked, and it gives me a learning task for the skill I claimed without showing." |
| 1:15 | Enter `Built a two-pass assembler with labels`. Open the Escalation queue. | "This one is true, but it names no file. Wording alone never gets published. It goes to the queue with a question and a candidate." |
| 1:30 | Click "Point to evidence", type `assemble`. | "I point to the function. The claim is re-checked from scratch and is now earned. If I had pointed to something made up, it would be blocked." |
| 1:45 | On that claim click "Agent: publish without me". Show the red error. | "The agent cannot publish. The attempt is denied and logged." |
| 1:55 | Click "Approve and publish". Open "Published portfolio". | "I approve it under my name. One publish is one git commit, marked VERIFIED with its evidence." |
| 2:10 | Enter `The CPU class in cpu.py is a 64-bit CPU` (put backticks around CPU). Approve and publish it. | "Here is where it fails. This is false: it is an 8-bit CPU. The checks confirmed the file, the class and the author, and they cannot read meaning. I approved it by mistake." |
| 2:30 | In the portfolio click "Undo publish", reason: `false: the CPU is 8-bit`. | "Undo is a revert commit. The mistake and the correction both stay in history, and the old approval is dead." |
| 2:40 | Open "Action log". Scroll: decisions, denials, approval, publish, undo. Point at "log chain intact". | "Every step is in an append-only log where each entry carries the hash of the one before. Edit any line and the chain check names the entry." |
| 2:50 | Show the results table in the README. | "On 74 labeled claims: 96 percent precision on EARNED, all 32 seeded false claims stopped. The same task given to a language model alone: 63 percent, and 12 false claims published. The adversarial failures are in EVAL.md." |

Optional 15 seconds if there is room (after 1:55): put `examples/course` in the "course files folder" box before
Analyze, enter ``Implemented `verlet_step` in hw3/pendulum.py``, and say: "This file is homework, not in the repo. A
folder has no history, so it can never be VERIFIED. I can attest it, and it is published as SELF-ATTESTED with the
file hash pinned."

If the recording runs long, drop the micrograd step and say "it runs on any public repository URL" while typing the
VirtualPC one.
