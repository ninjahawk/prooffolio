# ProofFolio

**Portfolio claims, checked against what the repository actually shows.**

A student points ProofFolio at a public GitHub repository. An agent drafts portfolio claims ("implemented an RK4
integrator", "wrote tests for X"), and the student can type their own. Every claim then goes through four typed
decisions. A claim is published only if a human approves it, every publish can be undone, and every step is in an
append-only, hash-chained log.

Track: Learning & Proof (StudentChakra "Agents that act. Systems that answer.").

Demo video (2 min 53 s, one real run of the whole workflow including a wrong publish and its undo):
[docs/prooffolio-demo.mp4](docs/prooffolio-demo.mp4). Script: [DEMO.md](DEMO.md).

## Run it (3 commands)

```bash
git clone https://github.com/ninjahawk/prooffolio && cd prooffolio
python -m prooffolio serve
# open http://127.0.0.1:8765 and paste any public GitHub URL
```

Needs Python 3.10+ and git 2.38+. Nothing to install: the whole system is the Python standard library plus the git
command line. No API keys, no accounts.

Other entry points:

```bash
python -m prooffolio check https://github.com/karpathy/micrograd "Wrote the neural net library in Rust"
python demo.py                               # scripted full workflow, including a wrong decision and its undo
python -m unittest discover -s tests -v      # 40 tests, 23 of them failure-oriented
python eval/run_eval.py                      # reproduces EVAL.md (the deterministic side takes about 10 seconds)
python -m prooffolio serve --llm             # optional: local model via Ollama (ollama pull qwen3:4b)
```

## The problem

Portfolios and resumes are written in the student's own words, and nobody checks them against the work. AI writing
tools make this worse: they produce confident claims from a README, including things the code never did. A reviewer
cannot tell "implemented X" from "the README mentions X". ProofFolio makes the difference visible: each line of the
portfolio is either **VERIFIED** (the evidence is in git, with a commit and a file hash), or **SELF-ATTESTED**
(the student vouches for it and the portfolio says so), or it is not published.

## Decision map

| # | Decision (type) | Values | Made by | Why this mechanism |
|---|---|---|---|---|
| 1 | `ClaimType` | code, result, skill, collaboration | **Rules** (regex and word lists, `extract.py`) | The type only selects which checks apply. Rules are instant, never drift, and the rule that fired is shown to the user. |
| 2 | `EvidenceVerdict` | EARNED, CLAIMED_ONLY, CONTRADICTED | **Deterministic checks** against git objects (`decide.py`) | Whether a commit exists, who authored a file, whether a function is defined: these have exact answers. When a model guessed them, 37% of what it marked EARNED was not true (see EVAL.md). |
| 3 | `Confidence -> Route` | publish, ask-the-student, block | **Structured score** with fixed thresholds | Additive score from the evidence (base 0.50, verified pointer +0.30, extra pointers +0.07 each, wording found +0.03 each, unbacked part -0.12 each; any contradiction sets 0.05). Publish needs EARNED and at least 0.80. Every term of the sum is shown. |
| 4 | `KnowledgeGap` | skill + learning task | **Rule template**, optionally reworded by an **LLM** | Suggesting a practice task is open-ended language work, and a wrong suggestion is harmless. Model text is always labeled with the model name. |
| + | Claim drafting | list of claims | **Rules** (README sentences, git facts), optionally an **LLM** | Drafting prose is what a model is good at. Whatever it drafts goes through decisions 1 to 3 like any other claim. |
| + | Second opinion | veto or no objection | **LLM, veto only** | Reading whether code does what a sentence says needs language understanding. The model can push a claim down to the escalation queue. It cannot push one up. |

**The invariant:** no model output can make a claim eligible to publish. The model is only ever given the power to
add friction. Two tests enforce this with a model that lies (`test_fail_model_output_cannot_unlock_publish`,
`test_model_review_can_veto_but_never_unlock`).

What the checks look at (decision 2):

| Part of the claim | Check | EARNED needs | CONTRADICTED when |
|---|---|---|---|
| a commit hash | look it up in history | it exists and the student authored it | it does not exist, or someone else authored it |
| a file path | tree at the pinned commit, plus history | it exists (blob hash recorded) and the student has commits touching it | it never existed, or only other people touched it. Deleted files and vendored folders (own license file) are escalated |
| a function or class | search for its definition | defined in a file the student committed to | the name appears nowhere in the code |
| a technology | imports, file types, config files | used in a file the student committed to | the claim says the work uses it and nothing in the repo does |
| "tests" | test files and what they reference | a test file references the subject | the repository has no test files |
| team size, "sole author" | distinct people in git history (names merged by email) | the count matches | the count does not match |
| a number | commit counts, folder counts, lines that mention the same benchmark | recorded in a data or code file, on a line about the same thing | the repo reports a different figure for the same benchmark. A number that only appears in the README is self-reported and escalated |
| the remaining words | search in the cited files | every content word appears in the cited code | (never; a missing word escalates) |
| "removed", "never", "no" | none possible | (never; escalated) | |

A claim that cites no file, function, commit or countable fact can never reach "publish" on wording alone. It goes to
the queue with the question "which file shows this?" and a list of candidates.

## Accountability layer

- **Data sources and state.** Input: one public GitHub repository, cloned bare (objects only) into
  `~/.prooffolio/repos`, pinned to a commit hash that is stored with every decision. State: `workspace/state.json`
  (claims and decisions), `workspace/ledger.jsonl` (action log), `workspace/portfolio/` (a git repository holding the
  published portfolio).
- **Permissions.** The agent reaches the student's repository through one function that allows seven read-only git
  subcommands. Anything else raises `PermissionDenied` and is logged. No working tree is checked out and no code from
  the repository is ever run. Only `https://github.com/<owner>/<repo>` URLs or local folders are accepted. Approving
  and undoing require a named human. The agent can call publish, but publish succeeds only if the log holds a human
  approval for exactly this claim and evidence (matched by digest), newer than any undo.
- **Course files (optional second source).** A local folder of homework, lab reports or notebooks can be given
  next to the repository (`--course <folder>` or the field in the UI). It is read-only, limited to text files inside
  the folder, and nothing in it is run. A folder has no commit history, so nobody can check who wrote a file in it.
  The rule that follows: a course file can never make a claim EARNED and never unlocks publishing. It turns "no such
  file" into an escalation that names the exact file and its SHA-256; if the student attests the file is their own
  work, the claim publishes as SELF-ATTESTED with the hash pinned. A claim that names a repository file is still
  held to that file. The log records one manifest hash over every course file the agent read.
- **Confidence thresholds.** Publish needs verdict EARNED and confidence at least 0.80 (`model.PUBLISH_THRESHOLD`).
  CONTRADICTED is always blocked. Everything else is escalated.
- **Human escalation.** The escalation queue shows each open question with its evidence. The student can point to a
  file, function or commit (the claim is re-checked from scratch; a made-up pointer gets it blocked), reword it, attest
  it personally (published with a SELF-ATTESTED badge), or withdraw it. Blocked claims cannot be attested.
- **Recovery and undo.** Each publish is one commit in the portfolio repository. Undo is a `git revert` of that commit
  by a named human with a reason, so the mistake and its correction both stay in history. After an undo the old
  approval no longer counts.
- **Action log.** `ledger.jsonl` is opened in append mode only. Each entry carries the SHA-256 of the previous one.
  `python -m prooffolio log` recomputes the chain and reports the first entry that was edited, removed or reordered.
  The UI shows the chain status on every page.

## Results (details and every decision in [EVAL.md](EVAL.md))

74 labeled claims from 3 repositories (34 true, 32 seeded false, 8 unverifiable), against an LLM-only judge given
the README, file list and commit log:

| | ProofFolio | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | **96.3%** (26 of 27) | 63.3% (31 of 49) |
| Seeded false claims blocked or escalated | **32 of 32** | 20 of 32 |
| False claims that reached "publish" | **0** | 12 |
| True claims ready for one-click approval | 26 of 34 | 31 of 34 |

On the held-out repository, the first run made one wrong decision (a false number marked EARNED). It is documented
in EVAL.md with the fix. On 8 adversarial claims written to attack the checks, 3 still get through the deterministic
checks (5 did at first). The optional model veto stops all 8 but also questions 14 of 26 true claims, so it is off by
default. That weakness is real, and it is why approval is human and undo exists.

## What it does not do

- It does not read meaning. A false sentence that names a real file and uses the file's vocabulary can be marked
  EARNED ("The `CPU` class in cpu.py is a 64-bit CPU"). The optional model review catches some of these.
- It does not run code. A test count or a benchmark score is EARNED only if a committed file records it.
- Git authorship can be forged, and code pasted in from elsewhere looks like the student's own unless the folder
  carries its own license file.
- Course files prove that a file with these contents exists, not who wrote it. That is why they are attest-only.
  PDFs, Word files and images in a course folder are skipped (text files only).
- Approval is by typed name on a local page. There is no login. It is built for one student at their own machine.
- Word matching is English-only and literal, so true claims phrased in words the code does not use are escalated
  (8 of 34 in the evaluation). The cost is one click by the student.

## Layout

```
prooffolio/model.py      typed decisions and the publish threshold
prooffolio/repo.py       read-only repository access (the permission boundary)
prooffolio/extract.py    claim parsing and the ClaimType rules
prooffolio/decide.py     evidence checks, verdict, confidence, route, knowledge gaps, veto-only model review
prooffolio/course.py     course files: read-only second evidence source, attest-only
prooffolio/ledger.py     hash-chained action log
prooffolio/portfolio.py  publish and undo as git commits
prooffolio/app.py        workflow: draft, escalate, approve, publish, undo
prooffolio/server.py     local web UI (ui.html)
tests/                   40 tests on a generated two-author repository
examples/course/         a tiny course folder to try `--course` with
eval/                    labeled claims, runner, results
demo.py                  scripted end-to-end run; transcript in docs/demo-transcript.txt
```

## Development process and decisions

- Checks first, model last. The first version had no model at all; the model was added only where a wrong answer
  costs nothing (drafting, wording a practice task) or can only slow things down (the veto).
- Two repositories were used to build the checks. The claims for the third were written before the system was run on
  it, and the checks were frozen in a commit before that run. The error it found is reported, not hidden.
- Precision over convenience. When a word in the claim is missing from the cited file, the claim is escalated even if
  everything else checks out. This costs one click on some true claims and stopped every seeded false claim.
- Deleted files and vendored code are escalated, not blocked: the repository cannot prove the claim false, only that
  it cannot prove it true.
- Built with AI coding assistance. All numbers in this README and EVAL.md come from the scripts in `eval/` and can be
  regenerated.

Team: Nathan Langley (solo), B.S. Physics, UNC Greensboro. License: MIT.
