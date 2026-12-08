# Research log, Dec 7, 2026 (rounds 1–14)

Earlier history (exact solvers, kill harness, SAT harness, L-alg-006 workbench, rounds up to the
top-bit split) is in the main repo README and `reslin/README.md`. All sizes below are `resLinQSize`
from `reslin_syn.check` unless marked as search nodes or lines.

## A. Puzzle-game simulation (`code/game_sim`)
Exact backtracking "players" with strategy genes; 6,300 brute-force checks, 0 errors.
- Phase map: hard region density ≤ 1; work about 2^0.83n for every player.
- Evolutionary attacker: evolved puzzles 5–12× harder than random; rediscovered Chvátal-style hard
  knapsacks (near-equal numbers, target near half, answer NO).
- Learned strategy (GA): 8× fewer nodes, same exponent (about 2^0.92n vs MITM 2^0.5n). Arms race
  stalls; worst case about 2^0.84n.

## B. Method zoo (`code/method_zoo`)
52 methods + 6 predictors, n = 16–40 at density 1; about 4,000 runs, 0 wrong answers.
- Exact: best are harness pipeline / Schroeppel–Shamir / MITM (all 12 puzzles to n = 40); SAT, CP-SAT,
  MILP stop at n = 20–24.
- Polynomial-budget heuristics (20 n³ steps): all reach 0% of planted YES by n = 28.
- Lattices: BKZ-30 83% at n = 40, 0/8 by n = 72; needed block size grows with n (exponential cost).
- Predictors: 49–55% accuracy (re-check of the 55% on fresh data: 50.7 / 49.4 / 51.7%).

## C. Literature check
Braun, arXiv 2609.23015 (Sep 2026, revised Oct 2026; not peer reviewed; Lean-formalized main results):
exponential lower bound for bit pigeonhole in DAG-like Res(⊕) (mod 2). The integer system of L-alg-006
was not covered by anything found. Consequence: a short R(lin) proof must use counting beyond mod 2.

## D. Rounds 1–14 on L-alg-006 (bit pigeonhole, N+1 pigeons, N = 2^l holes)
**1. Domino race.** CDCL conflicts 2 / 55 / 8,904 / 15.8M for N = 2 / 4 / 8 / 16; CP-SAT with integer
AllDifferent: 0 branches up to N = 64 (counting as a built-in rule).

**1. Level-2 lemma (proved).** If integer linear forms f = Σ(u_i a_i + v_i b_i) + c determine
Q = #{i : a_i = b_i = 1}, then f takes ≥ 2^⌊k/2⌋ values. Proof: pair pigeons; configs α = (11,00),
β = (10,01), γ = (01,10), δ = (00,11); affinity gives f(α) − f(β) = f(γ) − f(δ) = v_i − v_j; mixing
α/δ vs β/γ on disjoint pair sets forces all subset sums of {v_i − v_j} to differ. Threshold version:
about 2^(0.135N) states.

**1. Groups (proved).** For groups of ≤ N pigeons the all-midpoint point is in every group's convex
hull, so no linear combination of group facts refutes; LP confirms, contradiction only at N+1.

**2. Lemma DAG (`reslin/lemma_dag.py`).** Lemma "these N/2^d+1 pigeons do not all share this d-bit
prefix", derived once and reused. Checked sizes: N = 2 / 4 / 8: 171 / 8,403 / 794,231 (top-split was
13.9M at N = 8). Exact count formula predicts about 2^(1.47N).

**2–3. Width of one line saying "quadrant holds ≤ τ" (coefficients bounded).** Proved floor
2(τ+1) (any coefficients). τ = 0 with coefficients in {−1,0,1}: width exactly 2^k (k = 2, 3, 4); cap
conjecture: one valid equation covers ≤ 2^k points (checked k ≤ 4). Middle thresholds: 5, ≤ 7, ≤ 11
for k = 3, 4, 5. Relativized (low bits allowed): no gain at k = 3.

**4–5. Parent step.** With best child lines, 15 / 25 equation pairs need Boolean case splits.
ChatGPT's theorem (checked): exact children whose pairs all die in one linear step need width
≥ 2^(k−τ−1); exhaustive search found such children infeasible at k = 3 with coefficients up to 2 (certified); the k = 4 result is not certified.

**6. Shared case splits.** Parent search nodes 529 / 12,720 / 32,062 → 483 / 7,311 / 13,592 with
reuse (k = 3, 4, 5): a constant-factor saving. Lemma-DAG effective branching per level grows (about
8, 10, 17, 76 at N = 4–32).

**7–8. Symmetry.** Lemma-DAG lines up to pigeon renaming: 6 / 21 / 67 (N = 2 / 4 / 8). Built and
checked a refutation in resolution + renaming rule (`code/crux/sym_proof.py`): N = 256 in 44,727
lines, size about N³; unfolding renames gives valid R(lin) proofs (N = 8: 3,954,743), exponential
again. Known territory (symmetric resolution); the gap to L-alg-006 is simulating these renames.

**9. Count-line template (`reslin/count_template.py`).** Φ(h) lines → linear count lines A ≤ 2, A ≥ 3 →
contradiction: valid, 11.3–12.7M at N = 4 (vs 104,672 for direct DPLL, 8,403 lemma DAG).

**10. Superposition (parallel experiment, verified).** Prefix-capacity recursion reproduces the round-8
counts; gate lines (x+y−2z ∈ {0,1}) ⇔ z = xy are correct but are extension variables. Eliminating them
from aggregate lines generically costs 192 / 16,832 / 1.2e8 equations at N = 8 / 16 / 32.

**10b. Merging two compressed lines.** Pairwise sums leak (511/512 overloaded points accepted);
exact (big-M) merges are leak-free but always the full product (31 × 48 = 1,488 equations).

**11. Distributed elimination.** A ≤ 2 derived without the product line; all 4,464 triples are
rationally consistent (dimension), so local case splits: 38.2M total.

**11b. Bound certificates (ChatGPT).** Combinations whose rhs is outside the 0/1 range, refuted by
cached range lines: 7.84M, no case splits. Group kills remove everything at A = 5; at A = 3, 513 pairs
→ 247 survive.

**12. Certificate engineering.** Prefix sharing: 0 gain (already interned). Reuse-aware selection:
7.30M. Corrected max width over all lines: 74. Pair count unchanged (289).

**13. Merge-compatible children.** Group-killable-only children are impossible for any coefficients
(points allowed by one child with A = 3 satisfy A = 3). Pairs ≥ Σ_c k₂(c)·k₃(c) (slice widths).
One line per child per threshold: 5.96M, 228 pairs; best possible ≤ 140 at N = 4.

**14. Structured slice lines (`code/crux/round14_structured.py`).** For r outside pigeons: lines
Σ_{i∉R} t_i + M Σ_{i∈R} s_i = q over all r-sets R, q ≤ τ, width C(k, r)(τ+1); checked exhaustively
(k ≤ 7); optimal at r = 0. Bit pigeonhole needs r ≈ N/2: width 378 / 121,550 / 1.05e10 at
N = 8 / 16 / 32, i.e. the construction enumerates outside-set identities, like the lemma DAG. Only the
floor 2(τ+1) is proved; whether slice width is polynomial is the open question these rounds reduce to.
