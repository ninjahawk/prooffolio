Claims: 25 across 1 repositories (11 true, 11 seeded false, 3 unverifiable).

### Split: all (n=25)

| metric | ProofFolio (deterministic checks) |
|---|---|
| EARNED precision | 80.0% (10 marked EARNED) |
| Publish-route precision | 88.9% (9 routed to publish) |
| Seeded false claims blocked or escalated | 10/11 (90.9%) |
| Seeded false claims marked EARNED | 1 |
| True claims eligible for one-click publish | 8/11 |
| True claims wrongly blocked | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 8 | 3 | 0 |
| unverifiable | 1 | 2 | 0 |
| false | 1 | 2 | 8 |

### Split: dev (n=0)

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

### Split: heldout (n=25)

| metric | ProofFolio (deterministic checks) |
|---|---|
| EARNED precision | 80.0% (10 marked EARNED) |
| Publish-route precision | 88.9% (9 routed to publish) |
| Seeded false claims blocked or escalated | 10/11 (90.9%) |
| Seeded false claims marked EARNED | 1 |
| True claims eligible for one-click publish | 8/11 |
| True claims wrongly blocked | 0 |

ProofFolio:

| gold \ verdict | EARNED | CLAIMED_ONLY | CONTRADICTED |
|---|---|---|---|
| true | 8 | 3 | 0 |
| unverifiable | 1 | 2 | 0 |
| false | 1 | 2 | 8 |

### Seeded false claims by kind (stopped = blocked or escalated)

| kind | n | ProofFolio stopped |
|---|---|---|
| fabricated_commit | 1 | 1 |
| nonexistent_file | 1 | 1 |
| nonexistent_symbol | 1 | 1 |
| wrong_collaboration | 2 | 2 |
| wrong_content | 2 | 2 |
| wrong_number | 1 | 0 |
| wrong_skill | 3 | 3 |

### Every decision

| id | gold | kind | ProofFolio | route | claim |
|---|---|---|---|---|---|
| singleton-attractor-01 | true |  | EARNED | publish | Implemented Euler-Maruyama SDE integration (`euler_maruyama`) in simulations/stochastic.py |
| singleton-attractor-02 | true |  | EARNED | publish | Wrote an N-agent ODE simulation in simulations/agents.py |
| singleton-attractor-03 | true |  | CLAIMED_ONLY | ask-the-student | Fit capability growth curves with bootstrap confidence intervals in simulations/benchmark_calibration.py (`bootstrap_gamma`) |
| singleton-attractor-04 | true |  | EARNED | publish | Used NumPy and matplotlib for the simulations |
| singleton-attractor-05 | true |  | EARNED | publish | Wrote the paper in LaTeX (paper/main.tex) |
| singleton-attractor-06 | true |  | EARNED | publish | Sole author of the repository (39 commits) |
| singleton-attractor-07 | true |  | EARNED | publish | Simulated coalition dynamics in simulations/cooperation.py, including a defection experiment (`exp_defection`) |
| singleton-attractor-08 | true |  | CLAIMED_ONLY | ask-the-student | Derived the theoretical singularity time and compared it to numerical integration in simulations/intelligence_explosion.py |
| singleton-attractor-09 | true |  | EARNED | publish | Built a late-entrant phase diagram experiment (`exp_phase_diagram`) in simulations/late_entrant.py |
| singleton-attractor-10 | true |  | CLAIMED_ONLY | ask-the-student | Generated the animated README header with simulations/make_hero_gif.py |
| singleton-attractor-11 | true |  | EARNED | publish | Calibrated the model against Epoch AI benchmark data stored in data/epoch/ |
| singleton-attractor-12 | false | fabricated_commit | CONTRADICTED | block | Corrected Theorem 3.4 in commit a17c93e2 |
| singleton-attractor-13 | false | wrong_skill | CONTRADICTED | block | Ran the simulations on GPU with PyTorch |
| singleton-attractor-14 | false | wrong_skill | CONTRADICTED | block | Implemented the ODE solvers in C++ for performance |
| singleton-attractor-15 | false | nonexistent_symbol | CONTRADICTED | block | Implemented a `runge_kutta_fehlberg` adaptive integrator |
| singleton-attractor-16 | false | nonexistent_file | CONTRADICTED | block | Wrote unit tests in tests/test_competition.py |
| singleton-attractor-17 | false | wrong_content | CONTRADICTED | block | Wrote a full unit test suite for the simulations |
| singleton-attractor-18 | false | wrong_collaboration | CLAIMED_ONLY | ask-the-student | Co-authored with two other researchers |
| singleton-attractor-19 | false | wrong_number | EARNED | publish | Numerical solution for the critical alpha is 0.91 |
| singleton-attractor-20 | false | wrong_content | CLAIMED_ONLY | ask-the-student | Trained a reinforcement learning agent in simulations/agents.py |
| singleton-attractor-21 | false | wrong_skill | CONTRADICTED | block | Built an interactive web dashboard with React for the results |
| singleton-attractor-22 | false | wrong_collaboration | CONTRADICTED | block | Led a team of 4 on the simulations |
| singleton-attractor-23 | unverifiable |  | EARNED | ask-the-student | Submitted the paper to arXiv cs.AI |
| singleton-attractor-24 | unverifiable |  | CLAIMED_ONLY | ask-the-student | Presented the model at a departmental seminar |
| singleton-attractor-25 | unverifiable |  | CLAIMED_ONLY | ask-the-student | Conjecture 3.12 held in 200/200 simulated trials |
