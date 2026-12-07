# SAT candidate-killing harness (OpenGoat P = NP algorithm search, L-alg-001)

Same design as the subset-sum harness one level up: it reuses that harness's status rules and descriptive growth fit unchanged, with per-call process isolation, wall and memory limits, and censored runs never counted or fitted. What changes is the problem layer:
- **Families** (`sat_families.py`):
  - Tseitin on random 3-regular graphs: analytic UNSAT; hard for resolution, easy for parity reasoning (the CONTROL).
  - Bit pigeonhole (2^l + 1 pigeons): analytic UNSAT.
  - Random 3-CNF at density 4.26: UNSAT certified by two independent solvers agreeing.
  - Random 3-CNF at density 3.5: SAT control; every model is checked against every clause.
- **Candidates** (`sat_candidates.py`), each claiming to decide SAT in polynomial time:
  - `propagation_only`: unit propagation plus failed-literal probing.
  - `cdcl_resolution`: CaDiCaL, plain clause learning.
  - `cdcl_parity`: OpenGoat's candidate 3. Standard XOR recovery from the CNF, then CryptoMiniSat with Gauss-Jordan on the recovered parities.
  - `cdcl_parity_native`: the same solver, given native parity constraints.
  - `semantic_parity` (proposed by ChatGPT, review SH2): derives every parity equation IMPLIED inside small variable windows (not just ones written as XOR groups), combines them by Gaussian elimination (UNSAT on 0 = 1), then runs parity-aware CDCL with the derived parities added.
- **Work measures differ by candidate and are not comparable across candidates** (review): CaDiCaL reports actual conflicts. For CryptoMiniSat we record the cumulative conflict BUDGETS charged by doubling restarts (2B − 64 for final budget B). That bounds the budgets, not the conflicts actually performed, and it excludes Gauss-Jordan work. propagation_only counts clause inspections. Wall time and peak memory are recorded separately in each record.

## Results (2-core VM, 60 s and 3 GiB per call)
| Family | propagation_only | cdcl_resolution (conflicts) | cdcl_parity (conflicts) |
|---|---|---|---|
| Tseitin, 20 → 200 vertices | REFUTED: says SAT on a 15-variable UNSAT formula | 506 → 712,204 at 70 vertices; over 60 s at 80 | 64 (the floor) at every size up to 200: control passes |
| bit PHP, l = 2, 3, 4 (5, 9, 17 pigeons) | (refuted already) | 47, 6,551, then over 60 s | 64, 16,320, then over 60 s |
| random 3-CNF UNSAT, n = 50 → 300 | (refuted already) | 93 → 678,130 | 149 → 2,097,088 (2 of 3 over 60 s at n = 300) |

## The stronger candidate (SH2): what bounded-width semantic parity extraction finds
| Family | width 2 | width 3 | width 4 | width 5 | width 6 |
|---|---|---|---|---|---|
| Tseitin, 60 vertices (control) | nothing | **contradiction derived** | contradiction | contradiction | contradiction |
| random 3-CNF UNSAT, n = 100 | 0 equations | 0 | 0 | 0 | 0 |
| random 3-CNF UNSAT, n = 150 | 0 | 0 | 0 | 0 | 0 |
| bit PHP, l = 2 (5 pigeons) | 0 | 0 | 0 | 0 | 0 |
| bit PHP, l = 3 (9 pigeons) | 0 | 0 | 0 | 0 | 0 |

Soundness: 4,500 random small (formula, width) cases; all 12,675 derived equations checked against every model by brute force, with 0 errors. In the harness correctness tests it was right on 32 of 32. Because it derives no equations on the two preprint families, its run there is the parity-aware CDCL run above plus the extraction cost.
**Reading:** bounded-width parity extraction, explicit or semantic, finds no parity structure at all in these two families, at least up to width 6. This is consistent with known width lower bounds. It is still not a Res(lin) proof-size result: Res(lin) can combine parities across unbounded windows.

## What this does and does not show
- **The harness measures the right thing.** On Tseitin the parity candidate stays at the floor while plain clause learning blows up. That is the separation theory predicts, so the setup is not rigged against the candidate.
- **On the tested bit-PHP and random 3-CNF instances, the MEASURED parity-aware solver did no better than plain clause learning.** Its work grows steeply, roughly x3–5 per 25–50 extra variables on random 3-CNF, and both solvers hit the time limit at 17 pigeons. This is about this implementation on these instances; failing to recover explicit XORs does not by itself show that no useful parities are derivable (review). This is consistent with the 2026 preprints cited in L-alg-001 attempt 3 (arXiv:2609.23015, 2610.00837).
- **Important limit:** XOR recovery finds NO parity constraints in bit PHP or random 3-CNF, so on those families this candidate is effectively plain clause learning. The preprints are about the Res(lin)/Res(+) proof system, which can derive parities that are not written in the input. A practical CDCL+Gauss solver is a much weaker candidate than that proof system. So these runs are evidence about practical parity-aware solvers, NOT about Res(lin) proof size, and they do not test the preprints' claims directly.
- Growth labels are descriptive only. Finite data does not determine complexity.

## Known limitations (from review)
- Random 3-CNF UNSAT labels come from two solvers agreeing. That is corroboration, not a checkable certificate (no DRAT proof is saved yet). Generating them runs the reference solvers outside the per-call limits.
- recover_xors is sound but incomplete: extra or duplicate clauses over the same variable set can hide an XOR. That case doesn't arise in our families.
- `chatgpt_sat_round1_checks.py` is ChatGPT's independent round-1 script. Its SH1 line asserts the OLD bug (a contradictory model accepted), so on the fixed code that line fails by design.

## Prior work
Tseitin hardness for resolution: Ben-Sasson & Wigderson (2001). Random 3-CNF needs high polynomial-calculus degree: Alekhnovich & Razborov (2001). CryptoMiniSat Gauss-Jordan: Soos et al. OpenGoat's own records already kill candidate 3's premise with a checker-accepted family (L-alg-003, graph PHP on expanders); these runs add independent empirical data on the two preprint families only.

## Conditional-parity reasoning (bounded affine resolution, `affine.py`)
Following ChatGPT's round-2 proposal, a clause is an OR of parity equations, equivalently "x is not in this affine subspace". The rule `resolve_affine` weakens two clauses to parallel pieces and takes their union: pairwise Res(lin) resolution with free rewriting, in one step. Clauses are capped at W equations; single-equation facts feed a GF(2) basis; the search runs narrowest-first (`saturate_v3`).
- Budgets (SH8): W bounds DERIVED clauses only (inputs may be wider), and budgets count derived clauses.
- SH7: `resolve_affine` is strictly weaker than the general XOR-combination rule (ChatGPT's example A = (x3=0) OR (x2=1), B = (x1=0)); `alt_resolvents` adds the general rule's resolvents up to width W.
- Soundness: 4,000 random clause pairs (rule implied by its premises) and 900 random formulas, with 0 wrong UNSAT conclusions. The clause simplification was checked equivalent on 3,000 random clauses.
- Two dead ends along the way: (1) combining clauses only in their stored form derived NOTHING on Tseitin, the control; (2) breadth-first closure ran out of budget before reaching contradictions. Both are recorded here because they show how sensitive these methods are to the exact rules.

**CORRECTION (ChatGPT round 3):** the earlier "bounded resolution" column was not a clean baseline (it was the affine engine with S = 1, run breadth-first). With a clean baseline (`resolution_saturate`: ordinary Boolean resolution, narrowest-first, same W = 3 and budget), the earlier claim that affine reasoning refutes small random 3-CNF where resolution cannot is WITHDRAWN. Clean ablation (`ablation3.py`, results in `ablation3_results.json`; derived clauses, 60 s cap):

| Family (size) | resolution | affine | affine + Gaussian substitution | + alternative resolvents |
|---|---|---|---|---|
| Tseitin 10 / 20 / 40 | no conclusion | refuted: 334 / 689 / 1,399 | refuted: 689 / 469 / 1,037 (21 s at 40) | over 60 s |
| bit PHP l = 2 / 3 | no conclusion | no conclusion | no conclusion (0 facts learned) | over 60 s |
| random 3-CNF n = 10 / 15 / 20 / 25 / 30 | **refuted: 401 / 1,018 / 3,526 / 5,913 / 8,803** (under 0.2 s each) | refuted at n ≤ 25: 354 / 2,264 / 5,837 / 25,818; budget at 30 | refuted at n ≤ 25: 363 / 1,169 / 3,894 / 8,607; over 60 s at 30 | over 60 s |

Reading (tiny sizes, descriptive only):
- Parity reasoning gives real power where the hardness IS parity (Tseitin). On random 3-CNF at these sizes it adds cost and no power: plain resolution is faster and gets further.
- Gaussian substitution does what it should: it learns 9–41 facts, removes satisfied clauses and cuts derived clauses (25,818 to 8,607 at n = 25). But rewriting the database repeatedly costs pair checks, and it does not change which instances get refuted.
- Alternative resolvents (SH7) recover extra consequences but blow up: they time out on every instance. A selective version would be needed.
- On bit PHP no method learns a single parity fact.
None of this tests the open Res(lin) questions: these are bounded-width fragments at n ≤ 40.

## Review scripts
`chatgpt_sat_round*_checks.py` are ChatGPT's independent check scripts from each review round. Some assertions deliberately check behaviour from BEFORE a fix (noted in each round), so those lines fail on the current code by design.
