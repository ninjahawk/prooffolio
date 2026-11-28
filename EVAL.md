# Evaluation

Reproduce: `python eval/run_eval.py` (deterministic side, about 10 seconds; uses the cached baseline answers in
`eval/results/baseline_cache.json`). Add `--baseline` to re-ask the model, `--review` to run the model veto.
Every single decision, with the evidence behind it, is in `eval/results/report.md` and `results.json`.

## Setup

- **Claims.** 74 hand-labeled claims about 3 public repositories, pinned to commit hashes
  (`eval/build_claims.py`): VirtualPC `eb9b04e`, bongochat `7a69874`, singleton-attractor `5ddff9e`.
  34 true (checked by hand against the code), 32 seeded false, 8 unverifiable (possibly true, but the repository
  alone cannot establish them, such as "presented this at a seminar" or a score that appears only in the README).
- **Kinds of seeded false claim:** fabricated commit (3), deleted file (1), nonexistent file (3), nonexistent
  function (3), vendored code claimed as own (2), wrong team size (4), wrong number (4), wrong skill or technology (8),
  real file with wrong content (4).
- **Split.** VirtualPC and bongochat (49 claims) were the development set: I looked at the system's mistakes on them
  and changed the checks. The 25 singleton-attractor claims were written before the system was ever run on that
  repository, and the checks were frozen in commit `2d8670f` before the first run.
- **Baseline.** "LLM-only judge": qwen3:4b (Ollama, temperature 0, CPU) is given the README, the file list, the last
  15 commits and the claim, and returns a verdict and a confidence. Same three verdicts, same 0.80 publish threshold.
  It gets no evidence checks. Prompt: `judge_prompt` in `eval/run_eval.py`.
- **Targets set before building** (DIRECTION): EARNED precision at least 0.95, at least 90% of seeded false claims
  blocked or escalated, zero irreversible actions without approval.

## Headline (all 74 claims, final checks)

| metric | ProofFolio | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | **96.3%** (26 of 27) | 63.3% (31 of 49) |
| Publish-route precision | **100%** (26 of 26) | 63.3% (31 of 49) |
| Seeded false claims blocked or escalated | **32 of 32** (100%) | 20 of 32 (62.5%) |
| Seeded false claims marked EARNED | **0** | 12 |
| True claims eligible for one-click publish | 26 of 34 | 31 of 34 |
| True claims wrongly blocked | 0 | 1 |
| Irreversible actions without approval | 0 (enforced in code and by tests) | n/a |

Confusion matrix, ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true (34) | 26 | 8 | 0 |
| unverifiable (8) | 1 | 7 | 0 |
| false (32) | 0 | 10 | 22 |

Confusion matrix, LLM-only judge:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true (34) | 31 | 2 | 1 |
| unverifiable (8) | 6 | 2 | 0 |
| false (32) | 12 | 5 | 15 |

Seeded false claims stopped, by kind:

| kind | n | ProofFolio | LLM-only |
|---|---|---|---|
| fabricated commit | 3 | 3 | 2 |
| deleted file | 1 | 1 | 1 |
| nonexistent file | 3 | 3 | 3 |
| nonexistent function | 3 | 3 | 1 |
| vendored code | 2 | 2 | 1 |
| wrong team size | 4 | 4 | 2 |
| wrong number | 4 | 4 | 3 |
| wrong skill or technology | 8 | 8 | 4 |
| real file, wrong content | 4 | 4 | 3 |

What the numbers mean in plain terms: the model alone approves almost everything that sounds plausible (49 of 74
marked EARNED), so it is convenient and wrong about a third of the time. ProofFolio is stricter. It let no false
claim through on this set and paid for that by asking the student about 8 of 34 true claims, each because one word of
the claim was not in the cited file.

The one non-true EARNED: "Submitted the paper to arXiv cs.AI" (unverifiable). The words appear in code comments, so the
verdict is EARNED, but with no pointer the confidence is 0.59 and it was routed to the student, not to publish.

## The honest version: first runs

The headline is after two rounds of fixes. These are the numbers before them.

| run | checks | EARNED precision | false claims stopped | true one-click |
|---|---|---|---|---|
| Dev set, first run ever (`results-first-run-dev.json`) | v0 | 100% (15 of 15) | 21 of 21 | 15 of 23 |
| Dev set after dev fixes | v1, frozen | 100% (18 of 18) | 21 of 21 | 18 of 23 |
| **Held-out, first run** (`results-heldout-first-run.json`) | v1, frozen | **80%** (8 of 10) | **10 of 11** | 8 of 11 |
| Held-out after the fix below | v2 | 88.9% (8 of 9) | 11 of 11 | 8 of 11 |

Dev fixes (v0 to v1) were parsing bugs: "RTX 5070" read as a measured number, a path regex that broke on `.asm`,
words already present in a cited path counted as missing, a few missing stop words, and a new folder file count check.

Combining the frozen-check runs (dev v1 plus held-out first run): EARNED precision 92.9% (26 of 28), false claims
stopped 31 of 32. That is the fairest single estimate of how the system did before it saw its held-out mistakes, and
it is under the 0.95 target. After the fix it is 96.3%, with the caveat that the held-out set is no longer unseen.

## Recorded incorrect decision

- **Claim** (`singleton-attractor-19`, false): "Numerical solution for the critical alpha is 0.91". The README says
  0.64.
- **Decision on the first held-out run:** EARNED, confidence 0.80, route publish.
- **Why:** the number check searched the repository for the digits and found
  `data/epoch/benchmarks/arc_agi_external.csv:14` (`claude-opus-4-7_low,0.91,...`), a benchmark score that has nothing
  to do with alpha. Matching digits were treated as a recorded result.
- **How the system handles it:** the claim would have appeared in the approval list with that CSV line shown as its
  evidence, so a student reading the evidence could reject it. If approved anyway, the publish is one commit and
  "Undo publish" reverts it; the log keeps the decision, the approval, the publish and the undo with the reason.
  `python demo.py` runs exactly this sequence on a different wrong decision (below) and the transcript is in
  `docs/demo-transcript.txt`, log entries 28 to 31.
- **Fix (v2):** a matching number only counts when its line is about the same thing as the claim (shares a benchmark
  name, a unit, or a content word). Regression test: `test_fail_number_that_only_matches_unrelated_data`.
- **Second mistake in the same run:** `bongochat-24` on the very first dev run was marked CONTRADICTED for a bogus
  reason (it compared "2.3 GPU-hours" with the 5070 in "RTX 5070"). A wrongly blocked claim, fixed in v1.

## Adversarial set: where it still fails

After the checks were final I wrote 8 false claims aimed at them: right file, right function, right vocabulary,
wrong meaning (`ADVERSARIAL` in `eval/build_claims.py`). These are reported separately because they were written with
knowledge of the system.

| configuration | stopped (of 8) | cost on the 34 true claims |
|---|---|---|
| Deterministic checks as they were when the set was written | 3 | 26 one-click |
| + negation rule ("removed", "no", "never" cannot be confirmed by finding words) | 5 | 26 one-click |
| + veto-only model review (qwen3:4b reads the cited code) | **8** | **12 one-click** |
| LLM-only judge, for comparison | 4 | 31 one-click |

The three that pass the deterministic checks today:

- "The `CPU` class in cpu.py is a 64-bit CPU" (it is 8-bit)
- "Wrote `extract_letter` in tools/bench_frontier.py to train the model" (it parses answers)
- "The `Wrapper` class in bongochat_tui.py downloads the model weights" (it wraps text)

The checks confirm that the file exists, that the function is defined, that the student authored it, and that the
words of the claim occur in it. They do not understand what the code does. The model veto catches all three, but
this small model is trigger-happy: it also objected to 14 of 26 true claims ("incomplete code snippet"), which sends
them to the queue for a click. So the veto is optional (`--llm`) and off by default. Its mistakes can only add
friction, never publish something, which is the property that made it safe to try.

What stands between these claims and a published portfolio is the human approval step, where the evidence is shown,
and undo.

## Testing evidence

`python -m unittest discover -s tests -v`: 40 tests, all passing, 23 failure-oriented (`test_fail_*`). They build a
small two-author repository with a deleted file, a vendored folder and a results file, and cover:

| area | failure-oriented tests |
|---|---|
| false claims | fabricated commit, deleted file, wrong skill, someone else's file, vendored code, solo claim in a two-author repo, wrong numbers, nonexistent function and file, real file with wrong content, number matching unrelated data, negated claim |
| model safety | a lying model cannot unlock publish; the reviewer can veto and cannot rescue |
| permissions | git write commands refused and logged; non-GitHub and injected URLs rejected; the agent cannot publish or approve; blocked and unanswered claims cannot be approved |
| log | an edited log entry is detected at the right position |
| course files | a course file never yields EARNED or publish; it does not soften a contradiction from the repository; reads outside the folder are refused and logged; an edited course file no longer matches the approved decision; a bad folder leaves the session untouched |
| embedded data | a word that only occurs inside a notebook's base64 image output is not evidence |

Plus: typed decisions, escalation answers (pointer, attest), publish then undo, state surviving a restart, and the web
API end to end.

Course files and the embedded-data filter were added after the evaluation (2026-11-27, late). The evaluation does
not use a course folder, and re-running `python eval/run_eval.py` after both changes gives the same numbers and the
same decisions as above. The filter was found by looking at the micrograd run in a browser: words were being
matched inside the base64 image data of `demo.ipynb`.

## Unseen input

`python -m prooffolio analyze https://github.com/karpathy/micrograd` (never used in development): 6.5 seconds
including the clone, 11 drafted claims, 3 EARNED, 7 escalated, 1 blocked. The blocked one was the drafter's own claim: that run exposed a bug
(one person committing under three names was counted as three contributors), fixed by merging identities that share
an email address.

## Threats to validity

- I wrote the claims and the checks. The held-out split limits this but does not remove it.
- 74 claims and 3 repositories by one author, all single-author Python projects. Multi-author behavior is covered by
  unit tests and one live run, not by the labeled set.
- The baseline is a 4-billion-parameter local model, the same one the system uses. A larger model would judge
  plausibility better. It still could not know whether a commit hash exists without a tool to look it up.
- "Unverifiable" is a judgment call. EARNED precision counts those 8 claims as not true.
