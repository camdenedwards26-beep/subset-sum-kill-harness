# Research log, Dec 6–7, 2026: Subset Sum experiments and the bit-pigeonhole crux (OpenGoat L-alg-006)

Camden Edwards, with Claude (Anthropic) and ChatGPT (OpenAI) as collaborators. Everything here is
experimental or elementary; nothing has been reviewed by a human expert. Read "Why this does not lead to
P = NP" before anything else.

## What is in this folder
| path | what it is |
|---|---|
| `RESEARCH_LOG.md` | every experiment and result, rounds 1–14, with numbers |
| `code/game_sim/` | puzzle-game simulation: machine players, evolved hard puzzles, learned strategies (C engine + Python) |
| `code/method_zoo/` | 52 Subset Sum methods + 6 learned predictors on one benchmark; `results.json` = raw runs |
| `code/crux/` | bit-pigeonhole experiments: domino race, level-2 lemma checks, width searches, parent-step tests, the symmetric (renaming-rule) proof `sym_proof.py` and its R(lin) cross-check `unfold_check.py`, round 14 `round14_structured.py` |
| `../../reslin/` (new files) | R(lin) constructions checked by `reslin_syn.check`: `lemma_dag.py`, `symmetry_classes.py`, `count_template.py`, `merge_test.py`, `merge_sweep.py`, `classify_triples.py`, `distributed_elim.py`, `bounds_elim.py`, `bounds_elim2.py`, `merge_compatible.py`, `slice_cover.py`, `joint_children*.py`, `multi_lines.py`, cached lines `phi*.json` |

Running: Python 3.11+, `pip install numpy ortools python-sat fpylll scikit-learn scipy sympy`.
`code/game_sim` and `code/method_zoo` need `gcc -O3 -shared -fPIC -o engine.so engine.c` first.
R(lin) scripts are run from `reslin/`; `code/crux/sym_proof.py` runs anywhere.

## The main results, in one table
| result | status |
|---|---|
| Every Subset Sum method tried (52, plus a game simulation with learned and evolved players) is exponential on hard instances; no polynomial-budget heuristic finds solutions past n = 28; lattices fail once block size is fixed; learned yes/no predictors score 49–55% (coin flip) | measured |
| Level-2 lemma: any family of integer linear forms that determines how many pigeons sit in a quadrant takes ≥ 2^⌊k/2⌋ values | proved (short proof in the log) |
| Linear facts about groups of ≤ N pigeons can never refute bit pigeonhole (the midpoint is in every group's hull) | proved; matches known Sherali–Adams hardness |
| Exact child lines whose pairs die in one linear step need width ≥ 2^(k−τ−1) (ChatGPT's theorem) | proved, checked by Claude |
| Lemma DAG: complete checked R(lin) refutations, 794,231 at N = 8 (17× below the previous best) | checked; still about 2^(1.47N) |
| Resolution + a renaming (symmetry) rule: polynomial refutation of bit pigeonhole, 44,727 lines at N = 256, size ≈ N³ | checked; consistent with known symmetric-resolution results (Krishnamurthy 1985), not new |
| Every attempt to do the same in ordinary R(lin) without renaming paid the cost somewhere else: line width, case splits, or pair certificates (rounds 9–13: 11.3M → 5.96M at N = 4 for half the refutation, vs 8,403 for a full lemma-DAG refutation) | measured, N = 4 only |
| Round 14: structured slice lines have width C(k, r)(τ+1), polynomial for fixed r, but r ≈ N/2 is needed, so C(N+1, N/2): exponential. Only a polynomial floor 2(τ+1) is proved | construction checked; true width open |

## Why this does not lead to P = NP
1. **The question we ended up on is much smaller than P vs NP.** L-alg-006 asks whether one family of
   unsatisfiable formulas (bit pigeonhole) has short proofs in one proof system (R(lin) over the
   integers). Even a full "yes" would be a proof-complexity result about that family. It would not give a
   fast algorithm for any NP-complete problem, and it would not even show NP = coNP. That would need short
   proofs for EVERY unsatisfiable formula in some proof system (Cook–Reckhow).
2. **P = NP needs an algorithm that is fast on every instance.** Experiments only ever test finitely
   many instances at small sizes. Everything we measured, for Subset Sum and for the proofs, grew
   exponentially; the best exact methods are the textbook 2^(n/2) ones.
3. **Pigeonhole is easy for the wrong reason.** We already know bit pigeonhole is false (N+1 pigeons
   cannot fit N holes). The question is only how SHORT a proof can be in a restricted system. The
   polynomial proof we built uses a renaming rule, i.e. it borrows the problem's symmetry; random hard
   instances of NP problems (like hard Subset Sum) have no such symmetry to exploit.
4. **The barriers we hit are the ones the field expects.** Our "lower bounds" are about restricted
   representations, and they line up with known results (Sherali–Adams hardness of binary pigeonhole,
   Braun's 2026 preprint for mod-2 reasoning). Separating complexity classes is believed to require
   techniques beyond these; relativization, natural proofs and algebrization are known reasons simple
   approaches fail.
5. **Much of the work rediscovered known territory**, and nothing here has been reviewed by a human
   expert. Two AI systems agreeing is not peer review.

What the work IS good for: a public, checkable toolkit (exact solvers, a candidate-killing harness, an
R(lin) checker and constructions), a clear map of why the natural routes for L-alg-006 fail, and some
honest negative results. If continued, the right next step is to have a proof-complexity researcher look
at `RESEARCH_LOG.md`, especially the level-2 lemma, the round-8 symmetric proof, and the round-13/14
slice-width question.
