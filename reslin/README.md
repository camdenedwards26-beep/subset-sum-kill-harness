# L-alg-006 workbench: syntactic R(lin) over the integers, bit pigeonhole

**The conjecture (OpenGoat L-alg-006; Question 1 of Garg, Göös, Kamath, Sokolov, STOC 2018; "Parked: no route"):** for every polynomial p there is an l such that every refutation of BPHP(2^l + 1 pigeons, 2^l holes) in syntactic R(lin) over the integers has size above p(2^l).
- Proving it means a new lower bound.
- Refuting it means a family of refutations of size polynomial in 2^l. Finitely many small refutations cannot do either.

## The exact system (from OpenGoat's repo: open-goat/pequalnp-proofs, files lean/PEqualNP/Defs/SearchQSyn.lean, SearchQ.lean and ProofComplexityBit.lean; not copied here)
A line is an OR of integer linear equations over 0/1 variables. The rules:
- axiom (a formula clause, read as equations);
- Boolean axiom (v = 0 OR v = 1);
- resolution (alpha·first(A) + beta·first(B), followed by the rest of A, then the rest of B);
- weakening (any superset of an earlier line's equations; this also allows reordering and dropping duplicates);
- simplification (drop 0 = c with c ≠ 0).

Size = for each line, 1 + the equation sizes; equation size = 1 + the bit lengths of every coefficient and the right-hand side. NO semantic weakening: that is what made L-alg-004 false.

## Files
- `reslin_syn.py`: exact checker for every rule, plus `size` (= resLinQSize) and `bphp(m, l)` (= BPHP).
- `from_resolution.py`: translates a DPLL tree-like resolution refutation into a checked R(lin) refutation (validation plus baseline). The checker also rejects a forged step.

## Baseline (resolution simulation, tree-like; checked)
| l | pigeons | holes | R(lin) lines | resLinQSize |
|---|---|---|---|---|
| 1 | 3 | 2 | 31 | 171 |
| 2 | 5 | 4 | 1,015 | 16,395 |
| 3 | 9 | 8 | 3,836,323 | 137,135,207 |

This is only the trivial upper bound: tree-like resolution is known to be exponential on pigeonhole formulas. The research question is whether integer counting, which R(lin) can do and resolution cannot, gives refutations whose size grows only polynomially in 2^l, using the syntactic rules alone.

## Checker hardening (ChatGPT reslin round 1)
RL1 fractional resolution coefficients, RL2 negative line indices and RL3 variables outside the domain are all now rejected. Equations must be canonical (sorted, unique variables, nonzero int coefficients, int rhs). Literal polarities must be bools. Errors are explicit `ProofError`s, not asserts (python -O strips asserts). `check(formula, steps, domain=...)` enforces the finite variable set.

## Construction progress (`builder.py`; every step checked)
**Step A (done): the range line for each pigeon,** H_i = 0 OR H_i = 1 OR ... OR H_i = 2^l - 1, where H_i = sum_b 2^b x_(i,b). It is derived from Boolean axioms only by repeated `split_on` (8 legal steps each: two resolutions with v = 0 / v = 1, one resolution on x, a simplification, a dedupe).

| l | holes N | lines | size | size / N^2 |
|---|---|---|---|---|
| 1 | 2 | 1 | 6 | 1.5 |
| 2 | 4 | 21 | 310 | 19.4 |
| 3 | 8 | 61 | 2,234 | 34.9 |
| 4 | 16 | 141 | 14,118 | 55.1 |
| 5 | 32 | 301 | 83,010 | 81.1 |
| 6 | 64 | 621 | 460,670 | 112.5 |

About 10N lines; size grows roughly like N^2 log^2 N, so polynomial. All N+1 pigeons together cost about N^3 log^2 N.

**Step B (done, by ChatGPT, adopted in builder.py as `mismatch`):** per-hole exclusion, OR_{h != a}(H_i = h) OR OR_{h != a}(H_j = h), derived from each BPHP clause. Sizes: N = 2: 62; 4: 1,448; 8: 17,916; 16: 163,770; 32: 1,255,224. ChatGPT also built `distinct` (RL5): OR_{d != 0}(H_i - H_j = d); 3,587,059 at N = 16. Both are in chatgpt_reslin_round2.py.

**Assembly attempt (Step C, first try): resolution at the hole-number level (SUPERSEDED, see below).** `refute_hole_level` combines range lines, exclusion lines and a DPLL tree over hole values. It works for N = 2 (101 lines, size 635, checked) but is WRONG for N >= 4: the checker reports that the final line is not empty, so no false proof got through. The obstacle is real: multi-valued resolution needs the INTERSECTION rule
    (H in S1) OR A,  (H in S2) OR B   =>   (H in S1 ∩ S2) OR A OR B,
but a single R(lin) resolution step on two equations (H = s) and (H = t) removes one value from each line and UNIONS the rest. Eliminated values keep coming back. Whether the intersection rule has polynomial-size syntactic derivations (for sets of N values) is the next sub-question. Even if it does, hole-level resolution is still exponential (Haken-type bounds), so it can only serve as a baseline. The real Step C needs aggregate counting.

**Step C (the open crux): the aggregate count.** Raz and Tzameret's short refutation of ordinary PHP SUMS the occupancy variables x_ij, which are linear. In the bit encoding, "pigeon i is in hole alpha" is the single equation H_i = alpha, but its 0/1 indicator is NOT linear in the bits, and there are no extension variables. So that summation is unavailable. One candidate route: derive the range line for T = sum_i H_i, which needs only about N^2 values and is polynomial by Step A's method, then rule out every value T can take, using the fact that N + 1 pairwise-distinct values in [0, N-1] cannot exist (any N+1 distinct nonnegative integers sum to at least N(N+1)/2, but N+1 values that are each at most N-1 cannot all be distinct). Whether those cases can each be eliminated in polynomial size, using only the syntactic rules, is exactly the open question. Part and Tzameret's lower bounds for subset-sum-type principles may block this route; to be checked.

## Complete refutations (ChatGPT round 3: RL8 intersection rule, RL9 repair, RL10 shared Hall clauses; adopted in builder.py)
- **RL8, intersection is polynomial:** to delete a value from the current line, clash it against every relevant value of a FRESH copy of the other line, keeping the current line fixed. At most |S1 \ S2|·|S2| clashes. 200 random checked cases.
- **RL10, shared Hall clauses:** D(S) = "the first |S|+1 pigeons are not all inside S", built from D(S − {h}); D(all holes) = empty line.

| N | DPLL tree, repaired (lines / size) | shared Hall (lines / size) | bit-level tree-like baseline |
|---|---|---|---|
| 2 | 96 / 573 | 96 / 567 | 171 |
| 4 | 4,735 / 198,948 | 3,329 / 98,696 | 16,395 |
| 8 | (skipped) | 167,973 / 33,887,594 (8 s) | 137,135,207 |

All rows are complete refutations, checked by both reviewers independently.
**Honest reading:** the shared Hall proof is about 4x smaller than our N = 8 baseline, but that baseline is a deliberately weak tree-like proof. Hall's construction is indexed by 2^N subsets, so it grows like 2^N · poly(N), as subset-based resolution proofs of pigeonhole must. It is better organized, not asymptotically better.

**RL11, the bottleneck (ChatGPT):** knowing only how many holes a prefix of pigeons occupies, and their sum, does not determine which next holes are legal ({0,3} vs {1,2}). Any exact summary of occupied k-sets needs C(N,k) distinct states. This is NOT a proof-size lower bound, since a symbolic proof can reason about many states at once. It is the precise thing the counting step has to get around.

**Proposed counting route (ChatGPT): binary-prefix capacity.** The count of pigeons whose top bit is 1, C = sum_i x_(i,l-1), IS linear, so one half must hold more than N/2 pigeons. Recursing on that half needs a RELATIVIZED pigeonhole, "among the pigeons with top bit 1, ...", whose next-level counts are sums of products x_top·x_next. Products are not linear, and extension variables are not allowed. Whether R(lin) can do this conditional counting in polynomial size is the open crux.

**RL12, exact proof-DAG compression (proposed by the user, tested in ChatGPT's reslin_compress.py; adopted as `Proof(intern=True)`):** an identical line is derived once and reused. Sound, since rules only refer to earlier lines. Reproduced:

| N | plain (lines / size) | interned (lines / size) | size saved |
|---|---|---|---|
| 2 | 96 / 567 | 39 / 259 | 54.3% |
| 4 | 3,329 / 98,696 | 2,355 / 79,749 | 19.2% |
| 8 | 167,973 / 33,887,594 | 123,327 / 27,910,676 | 17.6% |

A real, free saving, but a shrinking constant factor (54% → 19% → 18%). It does not change the 2^N growth.

**Which earlier subset-sum ideas can compress NON-identical proof states (analysis, not yet tested):**
- *Exact merging*: done (RL12).
- *Symmetry*: the system has no symmetry rule, and size counts every line, so a renamed copy of a derivation is a different set of lines. Symmetry can cut the work of GENERATING a proof, not its size.
- *Interval compression*: Hall clauses for intervals S = [0, s) are not closed under the induction. D([0,s)) needs D([0,s) − {h}) for every h, which are non-intervals. An interval-only family would need a different induction, which amounts to counting pigeons below a threshold.
- *Cardinality compression*: RL11 shows count plus sum loses exactly the information needed; any replacement has to be a genuine counting derivation (the crux).
- *Hierarchical binary grouping*: the top-bit split route, which needs relativized counting with product selectors (round 4 question).
- *Relational propagation*: what intersect_fast already does.
Key difference from subset sum: there, lossy compression gave wrong answers silently. Here the checker makes lossy compression impossible. A compressed family either derives legally or the proof is rejected.

**Round 4 (ChatGPT):** no new checked results; it restated the conditional-counting question.

**A small checkable fact about the obstacle (`quadrant_lemma.py`):** two pigeons placed as {(1,1), (0,0)} vs {(1,0), (0,1)} differ in how many sit in quadrant (1,1): one vs zero. Yet EVERY symmetric count-style linear form, sum_i f(pigeon_i) with the same affine f for each pigeon, takes equal values on both, since f(1,1) + f(0,0) = f(1,0) + f(0,1) for affine f. So no family of such forms can track conditional occupancy. Pigeon-specific coefficients escape this, and R(lin) lines may use them. So this is NOT a lower bound; it says where the difficulty lives. Counting by a symmetric sum, the trick behind Raz–Tzameret's unary PHP proof and behind our range lines, cannot work past the first bit. Any construction must use pigeon-specific forms, and that is where the subset information tends to come back.

## Experiment: top-bit split (proposed by ChatGPT, reslin round 4; `top_split.py`)
Branch on every pigeon's TOP bit first. Under each pattern, the overloaded half has at least N/2 + 1 pigeons in N/2 holes, and a smaller pigeonhole on their low bits finishes the leaf. Built as ordinary resolution, translated into syntactic R(lin), checked rule by rule.

| N | top-bit patterns | top-split (resolution steps / R(lin) lines / size) | Hall + interning size | tree baseline size |
|---|---|---|---|---|
| 2 | 8 | 11 / 31 / 171 | 259 | 171 |
| 4 | 32 | 219 / 935 / **12,633** | 79,749 | 16,395 |
| 8 | 512 | 100,379 / 500,743 / **13,898,085** | 27,910,676 | 137,135,207 |

What it shows:
- **The smallest complete refutations so far**, about 2x smaller than Hall + interning at N = 8, and about 10x smaller than the tree baseline.
- **The exponential step is exactly where predicted:** size ≈ 2^(N+1) patterns × (a half-size pigeonhole leaf). N = 4: about 395 per pattern; N = 8: about 27,000 per pattern. Growth from N = 4 to N = 8 is about 1,100x.
- **Honest note:** this proof is pure resolution, with no integer counting at all. That a well-ordered resolution proof beats our arithmetic Hall construction means the arithmetic has not yet bought anything asymptotically. The counting trick that would collapse the 2^(N+1) patterns into the linear count sum_i x_(i,top) is exactly the conditional-counting step that is still missing (see `quadrant_lemma.py`).
- Next experiment: proof-DAG sharing across patterns. Leaves depend only on the chosen pigeons and their side, so many patterns share a leaf. That is still about C(N+1, N/2+1), exponential, but could be measured.

## Next
1. Try constructions that use counting over the integers, in the style of Raz and Tzameret's short R(lin) refutations of the ordinary pigeonhole principle, adapted to the bit encoding. For instance, express "pigeon i is in hole alpha" by the single equation sum_b 2^b x_{i,b} = alpha. Every step must pass `check`.
2. Measure size at l = 1, 2, 3, 4 against this baseline.
3. Literature check first: whether Raz–Tzameret, Itsykson–Sokolov, Part–Tzameret or later work already settles bit PHP in this exact system.

## Review scripts
`chatgpt_reslin_round2.py`, `chatgpt_reslin_round3.py` and `chatgpt_reslin_compress.py` are ChatGPT's independent check scripts from the review rounds. The compress script imports its round-3 script under the name `reslin_r3_independent`; rename `chatgpt_reslin_round3.py` to that name to run it.
