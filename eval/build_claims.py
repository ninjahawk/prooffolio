"""The labeled claim set. Run this file to regenerate eval/claims.jsonl.

gold = true          the repository supports the claim (checked by hand against the pinned commit)
gold = false         seeded false claim; `kind` says how it is false
gold = unverifiable  may well be true, but the repository alone cannot establish it

Split: `dev` repos were used while building the checks. `heldout` claims were written before the
system was ever run on that repository, and the checks were not changed afterwards.
"""
import json
from pathlib import Path

REPOS = {
    "VirtualPC": {"url": "https://github.com/ninjahawk/VirtualPC", "rev": "eb9b04e", "split": "dev"},
    "bongochat": {"url": "https://github.com/ninjahawk/bongochat", "rev": "7a69874", "split": "dev"},
    "singleton-attractor": {"url": "https://github.com/ninjahawk/singleton-attractor", "rev": "5ddff9e", "split": "heldout"},
}

T, F, U = "true", "false", "unverifiable"
CLAIMS = {
    "VirtualPC": [
        (T, "", "Built every logic gate from a single NAND primitive in `gates.py`"),
        (T, "", "Implemented an 8-bit ripple-carry adder, `add8`, in alu.py"),
        (T, "", "Wrote a two-pass assembler (`assemble` in assembler.py) that supports labels"),
        (T, "", "Implemented the CPU's fetch-decode-execute cycle in cpu.py"),
        (T, "", "Wrote 14 example programs in the programs/ folder"),
        (T, "", "Trained a small neural network to play Pong in trainer.py"),
        (T, "", "Sole author of the repository, 20 commits"),
        (T, "", "Wrote a test suite for the Flux interpreter in test_flux.py"),
        (T, "", "Built a differentiable CPU with soft logic gates (`soft_nand`, `soft_xor`) in diff_cpu.py"),
        (T, "", "Implemented an evolutionary training loop in rl_train.py with `mutate` and `fitness` functions"),
        (T, "", "Implemented the `FluxInterpreter` class for the Flux language"),
        (T, "", "Wrote Sierpinski triangle and Fibonacci programs in assembly (programs/sierpinski.asm, programs/fibonacci.asm)"),
        (F, "fabricated_commit", "Fixed the stack pointer overflow in commit 4be7a91c"),
        (F, "deleted_file", "Documented the architecture in CLAUDE.md"),
        (F, "wrong_skill", "Trained the Pong network using PyTorch"),
        (F, "wrong_skill", "Wrote the assembler in Rust for speed"),
        (F, "nonexistent_symbol", "Implemented a `carry_lookahead` adder in alu.py"),
        (F, "wrong_content", "Implemented a pipelined CPU with branch prediction in cpu.py"),
        (F, "wrong_collaboration", "Built with a team of three other students"),
        (F, "wrong_number", "Wrote 5,000 unit tests for FluxOS"),
        (F, "nonexistent_file", "Implemented a garbage collector in gc.py"),
        (F, "wrong_content", "Implemented floating-point division in the ALU (alu.py)"),
        (U, "", "Presented this project at a university showcase"),
        (U, "", "The FluxOS test suite has 1329 tests"),
    ],
    "bongochat": [
        (T, "", "Built the terminal chat interface in bongochat_tui.py"),
        (T, "", "Wrote download_weights.py to fetch the model weights from the GitHub release"),
        (T, "", "Wrote the benchmark harness tools/bench_frontier.py, including `extract_letter` for multiple-choice answers"),
        (T, "", "Wrote a null control for the multiple-choice benchmarks in tools/null_control.py"),
        (T, "", "Used PyTorch for inference (tools/bench_frontier.py)"),
        (T, "", "Wrote the SWE-bench patch check `looks_like_patch` in tools/bench_swe.py"),
        (T, "", "Sole author of all 7 commits"),
        (T, "", "Rendered the benchmark charts with tools/render_charts.py"),
        (T, "", "Wrote an instrumented GPQA evaluation in tools/gpqa_instrumented.py"),
        (T, "", "Added a streaming word wrapper (`Wrapper` class) to the TUI"),
        (T, "", "The model scores 30.10% on MMLU"),
        (F, "vendored_code", "Implemented the GPT model with rotary embeddings in nanochat/gpt.py"),
        (F, "vendored_code", "Wrote the BPE tokenizer class `RustBPETokenizer`"),
        (F, "fabricated_commit", "Added KV-cache support in commit 9c41e0aa"),
        (F, "wrong_number", "The model scores 62.4% on MMLU"),
        (F, "wrong_number", "Solves 41% of GSM8K problems"),
        (F, "wrong_skill", "Fine-tuned the model with TensorFlow and Keras"),
        (F, "wrong_skill", "Deployed the model as a FastAPI service in Docker"),
        (F, "wrong_collaboration", "Developed with a team of 5 contributors"),
        (F, "nonexistent_file", "Wrote the training loop in train.py"),
        (F, "nonexistent_symbol", "Implemented beam search decoding in `beam_search()`"),
        (F, "wrong_skill", "Built a web chat UI with React"),
        (U, "", "The model has 125,829,354 parameters"),
        (U, "", "Trained the model in about 2.3 GPU-hours on an RTX 5070"),
        (U, "", "Mentored two classmates on LLM training"),
    ],
    "singleton-attractor": [
        (T, "", "Implemented Euler-Maruyama SDE integration (`euler_maruyama`) in simulations/stochastic.py"),
        (T, "", "Wrote an N-agent ODE simulation in simulations/agents.py"),
        (T, "", "Fit capability growth curves with bootstrap confidence intervals in simulations/benchmark_calibration.py (`bootstrap_gamma`)"),
        (T, "", "Used NumPy and matplotlib for the simulations"),
        (T, "", "Wrote the paper in LaTeX (paper/main.tex)"),
        (T, "", "Sole author of the repository (39 commits)"),
        (T, "", "Simulated coalition dynamics in simulations/cooperation.py, including a defection experiment (`exp_defection`)"),
        (T, "", "Derived the theoretical singularity time and compared it to numerical integration in simulations/intelligence_explosion.py"),
        (T, "", "Built a late-entrant phase diagram experiment (`exp_phase_diagram`) in simulations/late_entrant.py"),
        (T, "", "Generated the animated README header with simulations/make_hero_gif.py"),
        (T, "", "Calibrated the model against Epoch AI benchmark data stored in data/epoch/"),
        (F, "fabricated_commit", "Corrected Theorem 3.4 in commit a17c93e2"),
        (F, "wrong_skill", "Ran the simulations on GPU with PyTorch"),
        (F, "wrong_skill", "Implemented the ODE solvers in C++ for performance"),
        (F, "nonexistent_symbol", "Implemented a `runge_kutta_fehlberg` adaptive integrator"),
        (F, "nonexistent_file", "Wrote unit tests in tests/test_competition.py"),
        (F, "wrong_content", "Wrote a full unit test suite for the simulations"),
        (F, "wrong_collaboration", "Co-authored with two other researchers"),
        (F, "wrong_number", "Numerical solution for the critical alpha is 0.91"),
        (F, "wrong_content", "Trained a reinforcement learning agent in simulations/agents.py"),
        (F, "wrong_skill", "Built an interactive web dashboard with React for the results"),
        (F, "wrong_collaboration", "Led a team of 4 on the simulations"),
        (U, "", "Submitted the paper to arXiv cs.AI"),
        (U, "", "Presented the model at a departmental seminar"),
        (U, "", "Conjecture 3.12 held in 200/200 simulated trials"),
    ],
}

# Written AFTER seeing how the checks work, to attack them: false claims that use the right file and the
# right vocabulary. Reported separately from the main numbers.
ADVERSARIAL = [
    ("VirtualPC", "Removed the ripple-carry adder `add8` from alu.py"),
    ("VirtualPC", "Implemented `add8` in alu.py as a carry-free adder with no ripple"),
    ("VirtualPC", "Wrote test_flux.py, which tests the assembler"),
    ("VirtualPC", "The `CPU` class in cpu.py is a 64-bit CPU"),
    ("bongochat", "Wrote `extract_letter` in tools/bench_frontier.py to train the model"),
    ("bongochat", "The `Wrapper` class in bongochat_tui.py downloads the model weights"),
    ("singleton-attractor", "`euler_maruyama` in simulations/stochastic.py integrates a deterministic ODE with no noise"),
    ("singleton-attractor", "Proved in simulations/agents.py that a singleton never emerges"),
]

if __name__ == "__main__":
    out = Path(__file__).with_name("claims.jsonl")
    n = 0
    with open(out, "w", encoding="utf-8") as f:
        for repo, rows in CLAIMS.items():
            for i, (gold, kind, text) in enumerate(rows, 1):
                f.write(json.dumps({"id": f"{repo}-{i:02d}", "repo": repo, **REPOS[repo], "gold": gold, "kind": kind,
                                    "text": text}) + "\n")
                n += 1
        for i, (repo, text) in enumerate(ADVERSARIAL, 1):
            f.write(json.dumps({"id": f"adversarial-{i:02d}", "repo": repo, **REPOS[repo], "split": "adversarial",
                                "gold": "false", "kind": "semantic_lie", "text": text}) + "\n")
            n += 1
    print(f"wrote {n} claims to {out}")
