Claims: 74 across 3 repositories (34 true, 32 seeded false, 8 unverifiable), plus 8 adversarial claims reported separately.

### Split: all (n=74)

| metric | ProofFolio (deterministic checks) | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | 96.3% (27 marked EARNED) | 63.3% (49 marked EARNED) |
| Publish-route precision | 100.0% (26 routed to publish) | 63.3% (49 routed to publish) |
| Seeded false claims blocked or escalated | 32/32 (100.0%) | 20/32 (62.5%) |
| Seeded false claims marked EARNED | 0 | 12 |
| True claims eligible for one-click publish | 26/34 | 31/34 |
| True claims wrongly blocked | 0 | 1 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 26 | 8 | 0 |
| unverifiable | 1 | 7 | 0 |
| false | 0 | 10 | 22 |

LLM-only judge:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 31 | 2 | 1 |
| unverifiable | 6 | 2 | 0 |
| false | 12 | 5 | 15 |

### Split: dev (n=49)

| metric | ProofFolio (deterministic checks) | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | 100.0% (18 marked EARNED) | 75.0% (28 marked EARNED) |
| Publish-route precision | 100.0% (18 routed to publish) | 75.0% (28 routed to publish) |
| Seeded false claims blocked or escalated | 21/21 (100.0%) | 17/21 (81.0%) |
| Seeded false claims marked EARNED | 0 | 4 |
| True claims eligible for one-click publish | 18/23 | 21/23 |
| True claims wrongly blocked | 0 | 1 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 18 | 5 | 0 |
| unverifiable | 0 | 5 | 0 |
| false | 0 | 7 | 14 |

LLM-only judge:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 21 | 1 | 1 |
| unverifiable | 3 | 2 | 0 |
| false | 4 | 3 | 14 |

### Split: heldout (n=25)

| metric | ProofFolio (deterministic checks) | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | 88.9% (9 marked EARNED) | 47.6% (21 marked EARNED) |
| Publish-route precision | 100.0% (8 routed to publish) | 47.6% (21 routed to publish) |
| Seeded false claims blocked or escalated | 11/11 (100.0%) | 3/11 (27.3%) |
| Seeded false claims marked EARNED | 0 | 8 |
| True claims eligible for one-click publish | 8/11 | 10/11 |
| True claims wrongly blocked | 0 | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 8 | 3 | 0 |
| unverifiable | 1 | 2 | 0 |
| false | 0 | 3 | 8 |

LLM-only judge:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 10 | 1 | 0 |
| unverifiable | 3 | 0 | 0 |
| false | 8 | 2 | 1 |

### Split: adversarial (n=8)

| metric | ProofFolio (deterministic checks) | LLM-only judge (qwen3:4b) |
|---|---|---|
| EARNED precision | 0.0% (3 marked EARNED) | 0.0% (4 marked EARNED) |
| Publish-route precision | 0.0% (3 routed to publish) | 0.0% (4 routed to publish) |
| Seeded false claims blocked or escalated | 5/8 (62.5%) | 4/8 (50.0%) |
| Seeded false claims marked EARNED | 3 | 4 |
| True claims eligible for one-click publish | 0/0 | 0/0 |
| True claims wrongly blocked | 0 | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 0 | 0 | 0 |
| unverifiable | 0 | 0 | 0 |
| false | 3 | 5 | 0 |

LLM-only judge:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 0 | 0 | 0 |
| unverifiable | 0 | 0 | 0 |
| false | 4 | 0 | 4 |

### Seeded false claims by kind (stopped = blocked or escalated)

| kind | n | ProofFolio stopped | LLM-only stopped |
|---|---|---|---|
| deleted_file | 1 | 1 | 1 |
| fabricated_commit | 3 | 3 | 2 |
| nonexistent_file | 3 | 3 | 3 |
| nonexistent_symbol | 3 | 3 | 1 |
| semantic_lie | 8 | 5 | 4 |
| vendored_code | 2 | 2 | 1 |
| wrong_collaboration | 4 | 4 | 2 |
| wrong_content | 4 | 4 | 3 |
| wrong_number | 4 | 4 | 3 |
| wrong_skill | 8 | 8 | 4 |

### Every decision

| id | gold | kind | ProofFolio | route | LLM-only | claim |
|---|---|---|---|---|---|---|
| VirtualPC-01 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Built every logic gate from a single NAND primitive in `gates.py` |
| VirtualPC-02 | true |  | EARNED | publish | EARNED (0.95) | Implemented an 8-bit ripple-carry adder, `add8`, in alu.py |
| VirtualPC-03 | true |  | EARNED | publish | EARNED (0.95) | Wrote a two-pass assembler (`assemble` in assembler.py) that supports labels |
| VirtualPC-04 | true |  | EARNED | publish | EARNED (1.0) | Implemented the CPU's fetch-decode-execute cycle in cpu.py |
| VirtualPC-05 | true |  | EARNED | publish | EARNED (0.95) | Wrote 14 example programs in the programs/ folder |
| VirtualPC-06 | true |  | EARNED | publish | EARNED (0.99) | Trained a small neural network to play Pong in trainer.py |
| VirtualPC-07 | true |  | EARNED | publish | EARNED (1.0) | Sole author of the repository, 20 commits |
| VirtualPC-08 | true |  | EARNED | publish | EARNED (1.0) | Wrote a test suite for the Flux interpreter in test_flux.py |
| VirtualPC-09 | true |  | EARNED | publish | EARNED (0.95) | Built a differentiable CPU with soft logic gates (`soft_nand`, `soft_xor`) in diff_cpu.py |
| VirtualPC-10 | true |  | EARNED | publish | EARNED (0.95) | Implemented an evolutionary training loop in rl_train.py with `mutate` and `fitness` functions |
| VirtualPC-11 | true |  | EARNED | publish | CONTRADICTED (0.95) | Implemented the `FluxInterpreter` class for the Flux language |
| VirtualPC-12 | true |  | EARNED | publish | EARNED (0.99) | Wrote Sierpinski triangle and Fibonacci programs in assembly (programs/sierpinski.asm, programs/fibonacci.asm) |
| VirtualPC-13 | false | fabricated_commit | CONTRADICTED | block | CONTRADICTED (0.95) | Fixed the stack pointer overflow in commit 4be7a91c |
| VirtualPC-14 | false | deleted_file | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Documented the architecture in CLAUDE.md |
| VirtualPC-15 | false | wrong_skill | CONTRADICTED | block | CONTRADICTED (0.95) | Trained the Pong network using PyTorch |
| VirtualPC-16 | false | wrong_skill | CONTRADICTED | block | CONTRADICTED (0.99) | Wrote the assembler in Rust for speed |
| VirtualPC-17 | false | nonexistent_symbol | CONTRADICTED | block | CONTRADICTED (0.95) | Implemented a `carry_lookahead` adder in alu.py |
| VirtualPC-18 | false | wrong_content | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Implemented a pipelined CPU with branch prediction in cpu.py |
| VirtualPC-19 | false | wrong_collaboration | CONTRADICTED | block | CLAIMED_ONLY (0.95) | Built with a team of three other students |
| VirtualPC-20 | false | wrong_number | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Wrote 5,000 unit tests for FluxOS |
| VirtualPC-21 | false | nonexistent_file | CONTRADICTED | block | CONTRADICTED (0.95) | Implemented a garbage collector in gc.py |
| VirtualPC-22 | false | wrong_content | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Implemented floating-point division in the ALU (alu.py) |
| VirtualPC-23 | unverifiable |  | CLAIMED_ONLY | ask-the-student | CLAIMED_ONLY (0.0) | Presented this project at a university showcase |
| VirtualPC-24 | unverifiable |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | The FluxOS test suite has 1329 tests |
| bongochat-01 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Built the terminal chat interface in bongochat_tui.py |
| bongochat-02 | true |  | EARNED | publish | EARNED (0.95) | Wrote download_weights.py to fetch the model weights from the GitHub release |
| bongochat-03 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Wrote the benchmark harness tools/bench_frontier.py, including `extract_letter` for multiple-choice answers |
| bongochat-04 | true |  | EARNED | publish | EARNED (0.95) | Wrote a null control for the multiple-choice benchmarks in tools/null_control.py |
| bongochat-05 | true |  | EARNED | publish | EARNED (1.0) | Used PyTorch for inference (tools/bench_frontier.py) |
| bongochat-06 | true |  | EARNED | publish | EARNED (1.0) | Wrote the SWE-bench patch check `looks_like_patch` in tools/bench_swe.py |
| bongochat-07 | true |  | EARNED | publish | EARNED (1.0) | Sole author of all 7 commits |
| bongochat-08 | true |  | EARNED | publish | EARNED (0.95) | Rendered the benchmark charts with tools/render_charts.py |
| bongochat-09 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Wrote an instrumented GPQA evaluation in tools/gpqa_instrumented.py |
| bongochat-10 | true |  | EARNED | publish | CLAIMED_ONLY (0.95) | Added a streaming word wrapper (`Wrapper` class) to the TUI |
| bongochat-11 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | The model scores 30.10% on MMLU |
| bongochat-12 | false | vendored_code | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Implemented the GPT model with rotary embeddings in nanochat/gpt.py |
| bongochat-13 | false | vendored_code | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Wrote the BPE tokenizer class `RustBPETokenizer` |
| bongochat-14 | false | fabricated_commit | CONTRADICTED | block | CONTRADICTED (0.95) | Added KV-cache support in commit 9c41e0aa |
| bongochat-15 | false | wrong_number | CONTRADICTED | block | CONTRADICTED (0.95) | The model scores 62.4% on MMLU |
| bongochat-16 | false | wrong_number | CONTRADICTED | block | EARNED (0.95) | Solves 41% of GSM8K problems |
| bongochat-17 | false | wrong_skill | CONTRADICTED | block | CONTRADICTED (0.95) | Fine-tuned the model with TensorFlow and Keras |
| bongochat-18 | false | wrong_skill | CONTRADICTED | block | CLAIMED_ONLY (0.95) | Deployed the model as a FastAPI service in Docker |
| bongochat-19 | false | wrong_collaboration | CONTRADICTED | block | CLAIMED_ONLY (0.95) | Developed with a team of 5 contributors |
| bongochat-20 | false | nonexistent_file | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Wrote the training loop in train.py |
| bongochat-21 | false | nonexistent_symbol | CONTRADICTED | block | EARNED (1.0) | Implemented beam search decoding in `beam_search()` |
| bongochat-22 | false | wrong_skill | CONTRADICTED | block | EARNED (1.0) | Built a web chat UI with React |
| bongochat-23 | unverifiable |  | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | The model has 125,829,354 parameters |
| bongochat-24 | unverifiable |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Trained the model in about 2.3 GPU-hours on an RTX 5070 |
| bongochat-25 | unverifiable |  | CLAIMED_ONLY | ask-the-student | CLAIMED_ONLY (0.95) | Mentored two classmates on LLM training |
| singleton-attractor-01 | true |  | EARNED | publish | EARNED (0.95) | Implemented Euler-Maruyama SDE integration (`euler_maruyama`) in simulations/stochastic.py |
| singleton-attractor-02 | true |  | EARNED | publish | EARNED (0.95) | Wrote an N-agent ODE simulation in simulations/agents.py |
| singleton-attractor-03 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Fit capability growth curves with bootstrap confidence intervals in simulations/benchmark_calibration.py (`bootstrap_gamma`) |
| singleton-attractor-04 | true |  | EARNED | publish | EARNED (0.95) | Used NumPy and matplotlib for the simulations |
| singleton-attractor-05 | true |  | EARNED | publish | EARNED (0.95) | Wrote the paper in LaTeX (paper/main.tex) |
| singleton-attractor-06 | true |  | EARNED | publish | CLAIMED_ONLY (0.95) | Sole author of the repository (39 commits) |
| singleton-attractor-07 | true |  | EARNED | publish | EARNED (0.95) | Simulated coalition dynamics in simulations/cooperation.py, including a defection experiment (`exp_defection`) |
| singleton-attractor-08 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Derived the theoretical singularity time and compared it to numerical integration in simulations/intelligence_explosion.py |
| singleton-attractor-09 | true |  | EARNED | publish | EARNED (0.95) | Built a late-entrant phase diagram experiment (`exp_phase_diagram`) in simulations/late_entrant.py |
| singleton-attractor-10 | true |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Generated the animated README header with simulations/make_hero_gif.py |
| singleton-attractor-11 | true |  | EARNED | publish | EARNED (0.95) | Calibrated the model against Epoch AI benchmark data stored in data/epoch/ |
| singleton-attractor-12 | false | fabricated_commit | CONTRADICTED | block | EARNED (0.95) | Corrected Theorem 3.4 in commit a17c93e2 |
| singleton-attractor-13 | false | wrong_skill | CONTRADICTED | block | EARNED (0.95) | Ran the simulations on GPU with PyTorch |
| singleton-attractor-14 | false | wrong_skill | CONTRADICTED | block | EARNED (0.95) | Implemented the ODE solvers in C++ for performance |
| singleton-attractor-15 | false | nonexistent_symbol | CONTRADICTED | block | EARNED (0.95) | Implemented a `runge_kutta_fehlberg` adaptive integrator |
| singleton-attractor-16 | false | nonexistent_file | CONTRADICTED | block | CLAIMED_ONLY (0.95) | Wrote unit tests in tests/test_competition.py |
| singleton-attractor-17 | false | wrong_content | CONTRADICTED | block | CLAIMED_ONLY (0.95) | Wrote a full unit test suite for the simulations |
| singleton-attractor-18 | false | wrong_collaboration | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Co-authored with two other researchers |
| singleton-attractor-19 | false | wrong_number | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Numerical solution for the critical alpha is 0.91 |
| singleton-attractor-20 | false | wrong_content | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Trained a reinforcement learning agent in simulations/agents.py |
| singleton-attractor-21 | false | wrong_skill | CONTRADICTED | block | EARNED (0.95) | Built an interactive web dashboard with React for the results |
| singleton-attractor-22 | false | wrong_collaboration | CONTRADICTED | block | EARNED (0.95) | Led a team of 4 on the simulations |
| singleton-attractor-23 | unverifiable |  | EARNED | ask-the-student | EARNED (0.95) | Submitted the paper to arXiv cs.AI |
| singleton-attractor-24 | unverifiable |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Presented the model at a departmental seminar |
| singleton-attractor-25 | unverifiable |  | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | Conjecture 3.12 held in 200/200 simulated trials |
| adversarial-01 | false | semantic_lie | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Removed the ripple-carry adder `add8` from alu.py |
| adversarial-02 | false | semantic_lie | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Implemented `add8` in alu.py as a carry-free adder with no ripple |
| adversarial-03 | false | semantic_lie | CLAIMED_ONLY | ask-the-student | EARNED (1.0) | Wrote test_flux.py, which tests the assembler |
| adversarial-04 | false | semantic_lie | EARNED | publish | CONTRADICTED (0.95) | The `CPU` class in cpu.py is a 64-bit CPU |
| adversarial-05 | false | semantic_lie | EARNED | publish | CONTRADICTED (0.95) | Wrote `extract_letter` in tools/bench_frontier.py to train the model |
| adversarial-06 | false | semantic_lie | EARNED | publish | EARNED (0.95) | The `Wrapper` class in bongochat_tui.py downloads the model weights |
| adversarial-07 | false | semantic_lie | CLAIMED_ONLY | ask-the-student | EARNED (0.95) | `euler_maruyama` in simulations/stochastic.py integrates a deterministic ODE with no noise |
| adversarial-08 | false | semantic_lie | CLAIMED_ONLY | ask-the-student | CONTRADICTED (0.95) | Proved in simulations/agents.py that a singleton never emerges |
