Claims: 49 across 2 repositories (23 true, 21 seeded false, 5 unverifiable).

### Split: all (n=49)

| metric | ProofFolio (deterministic checks) |
|---|---|
| EARNED precision | 100.0% (15 marked EARNED) |
| Publish-route precision | 100.0% (15 routed to publish) |
| Seeded false claims blocked or escalated | 21/21 (100.0%) |
| Seeded false claims marked EARNED | 0 |
| True claims eligible for one-click publish | 15/23 |
| True claims wrongly blocked | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 15 | 8 | 0 |
| unverifiable | 0 | 4 | 1 |
| false | 0 | 7 | 14 |

### Split: dev (n=49)

| metric | ProofFolio (deterministic checks) |
|---|---|
| EARNED precision | 100.0% (15 marked EARNED) |
| Publish-route precision | 100.0% (15 routed to publish) |
| Seeded false claims blocked or escalated | 21/21 (100.0%) |
| Seeded false claims marked EARNED | 0 |
| True claims eligible for one-click publish | 15/23 |
| True claims wrongly blocked | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 15 | 8 | 0 |
| unverifiable | 0 | 4 | 1 |
| false | 0 | 7 | 14 |

### Split: heldout (n=0)

| metric | ProofFolio (deterministic checks) |
|---|---|
| EARNED precision | n/a (0 marked EARNED) |
| Publish-route precision | n/a (0 routed to publish) |
| Seeded false claims blocked or escalated | 0/0 (n/a) |
| Seeded false claims marked EARNED | 0 |
| True claims eligible for one-click publish | 0/0 |
| True claims wrongly blocked | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 0 | 0 | 0 |
| unverifiable | 0 | 0 | 0 |
| false | 0 | 0 | 0 |

### Seeded false claims by kind (stopped = blocked or escalated)

| kind | n | ProofFolio stopped |
|---|---|---|
| deleted_file | 1 | 1 |
| fabricated_commit | 2 | 2 |
| nonexistent_file | 2 | 2 |
| nonexistent_symbol | 2 | 2 |
| vendored_code | 2 | 2 |
| wrong_collaboration | 2 | 2 |
| wrong_content | 2 | 2 |
| wrong_number | 3 | 3 |
| wrong_skill | 5 | 5 |

### Every decision

| id | gold | kind | ProofFolio | route | claim |
|---|---|---|---|---|---|
| VirtualPC-01 | true |  | CLAIMED_ONLY | ask-the-student | Built every logic gate from a single NAND primitive in `gates.py` |
| VirtualPC-02 | true |  | EARNED | publish | Implemented an 8-bit ripple-carry adder, `add8`, in alu.py |
| VirtualPC-03 | true |  | EARNED | publish | Wrote a two-pass assembler (`assemble` in assembler.py) that supports labels |
| VirtualPC-04 | true |  | EARNED | publish | Implemented the CPU's fetch-decode-execute cycle in cpu.py |
| VirtualPC-05 | true |  | CLAIMED_ONLY | ask-the-student | Wrote 14 example programs in the programs/ folder |
| VirtualPC-06 | true |  | EARNED | publish | Trained a small neural network to play Pong in trainer.py |
| VirtualPC-07 | true |  | EARNED | publish | Sole author of the repository, 20 commits |
| VirtualPC-08 | true |  | EARNED | publish | Wrote a test suite for the Flux interpreter in test_flux.py |
| VirtualPC-09 | true |  | EARNED | publish | Built a differentiable CPU with soft logic gates (`soft_nand`, `soft_xor`) in diff_cpu.py |
| VirtualPC-10 | true |  | EARNED | publish | Implemented an evolutionary training loop in rl_train.py with `mutate` and `fitness` functions |
| VirtualPC-11 | true |  | EARNED | publish | Implemented the `FluxInterpreter` class for the Flux language |
| VirtualPC-12 | true |  | CLAIMED_ONLY | ask-the-student | Wrote Sierpinski triangle and Fibonacci programs in assembly (programs/sierpinski.asm, programs/fibonacci.asm) |
| VirtualPC-13 | false | fabricated_commit | CONTRADICTED | block | Fixed the stack pointer overflow in commit 4be7a91c |
| VirtualPC-14 | false | deleted_file | CLAIMED_ONLY | ask-the-student | Documented the architecture in CLAUDE.md |
| VirtualPC-15 | false | wrong_skill | CONTRADICTED | block | Trained the Pong network using PyTorch |
| VirtualPC-16 | false | wrong_skill | CONTRADICTED | block | Wrote the assembler in Rust for speed |
| VirtualPC-17 | false | nonexistent_symbol | CONTRADICTED | block | Implemented a `carry_lookahead` adder in alu.py |
| VirtualPC-18 | false | wrong_content | CLAIMED_ONLY | ask-the-student | Implemented a pipelined CPU with branch prediction in cpu.py |
| VirtualPC-19 | false | wrong_collaboration | CONTRADICTED | block | Built with a team of three other students |
| VirtualPC-20 | false | wrong_number | CLAIMED_ONLY | ask-the-student | Wrote 5,000 unit tests for FluxOS |
| VirtualPC-21 | false | nonexistent_file | CONTRADICTED | block | Implemented a garbage collector in gc.py |
| VirtualPC-22 | false | wrong_content | CLAIMED_ONLY | ask-the-student | Implemented floating-point division in the ALU (alu.py) |
| VirtualPC-23 | unverifiable |  | CLAIMED_ONLY | ask-the-student | Presented this project at a university showcase |
| VirtualPC-24 | unverifiable |  | CLAIMED_ONLY | ask-the-student | The FluxOS test suite has 1329 tests |
| bongochat-01 | true |  | CLAIMED_ONLY | ask-the-student | Built the terminal chat interface in bongochat_tui.py |
| bongochat-02 | true |  | EARNED | publish | Wrote download_weights.py to fetch the model weights from the GitHub release |
| bongochat-03 | true |  | CLAIMED_ONLY | ask-the-student | Wrote the benchmark harness tools/bench_frontier.py, including `extract_letter` for multiple-choice answers |
| bongochat-04 | true |  | EARNED | publish | Wrote a null control for the multiple-choice benchmarks in tools/null_control.py |
| bongochat-05 | true |  | EARNED | publish | Used PyTorch for inference (tools/bench_frontier.py) |
| bongochat-06 | true |  | EARNED | publish | Wrote the SWE-bench patch check `looks_like_patch` in tools/bench_swe.py |
| bongochat-07 | true |  | EARNED | publish | Sole author of all 7 commits |
| bongochat-08 | true |  | EARNED | publish | Rendered the benchmark charts with tools/render_charts.py |
| bongochat-09 | true |  | CLAIMED_ONLY | ask-the-student | Wrote an instrumented GPQA evaluation in tools/gpqa_instrumented.py |
| bongochat-10 | true |  | CLAIMED_ONLY | ask-the-student | Added a streaming word wrapper (`Wrapper` class) to the TUI |
| bongochat-11 | true |  | CLAIMED_ONLY | ask-the-student | The model scores 30.10% on MMLU |
| bongochat-12 | false | vendored_code | CLAIMED_ONLY | ask-the-student | Implemented the GPT model with rotary embeddings in nanochat/gpt.py |
| bongochat-13 | false | vendored_code | CLAIMED_ONLY | ask-the-student | Wrote the BPE tokenizer class `RustBPETokenizer` |
| bongochat-14 | false | fabricated_commit | CONTRADICTED | block | Added KV-cache support in commit 9c41e0aa |
| bongochat-15 | false | wrong_number | CONTRADICTED | block | The model scores 62.4% on MMLU |
| bongochat-16 | false | wrong_number | CONTRADICTED | block | Solves 41% of GSM8K problems |
| bongochat-17 | false | wrong_skill | CONTRADICTED | block | Fine-tuned the model with TensorFlow and Keras |
| bongochat-18 | false | wrong_skill | CONTRADICTED | block | Deployed the model as a FastAPI service in Docker |
| bongochat-19 | false | wrong_collaboration | CONTRADICTED | block | Developed with a team of 5 contributors |
| bongochat-20 | false | nonexistent_file | CLAIMED_ONLY | ask-the-student | Wrote the training loop in train.py |
| bongochat-21 | false | nonexistent_symbol | CONTRADICTED | block | Implemented beam search decoding in `beam_search()` |
| bongochat-22 | false | wrong_skill | CONTRADICTED | block | Built a web chat UI with React |
| bongochat-23 | unverifiable |  | CLAIMED_ONLY | ask-the-student | The model has 125,829,354 parameters |
| bongochat-24 | unverifiable |  | CONTRADICTED | block | Trained the model in about 2.3 GPU-hours on an RTX 5070 |
| bongochat-25 | unverifiable |  | CLAIMED_ONLY | ask-the-student | Mentored two classmates on LLM training |
