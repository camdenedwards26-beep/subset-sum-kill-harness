# P = NP algorithm search tools: Subset Sum, SAT, and OpenGoat L-alg-006

Three related, independently reviewed toolkits for OpenGoat's P = NP algorithm-search program:
1. **Subset Sum** (this folder): a harness that kills candidate fast subset-sum deciders on certified and proof-backed instance families, plus a reviewed exact reference solver.
2. **SAT** (`sat/`): the same harness design for L-alg-001 ("SAT is in P"). It tests clause learning with parity reasoning (OpenGoat's candidate 3), semantic parity extraction, and bounded affine (Res(lin)-style) saturation with Gaussian substitution, against Tseitin, bit pigeonhole and random 3-CNF. Main finding: parity reasoning wins only where the hardness IS parity.
3. **L-alg-006 workbench** (`reslin/`): an exact checker for OpenGoat's syntactic integer Res(lin), polynomial building blocks, complete checked refutations of the bit pigeonhole principle up to 8 holes, and a precisely located obstacle (conditional counting past the first bit). The conjecture remains open.
4. **Research log, Dec 7, 2026** (`research/2026-12-07/`): a puzzle-game simulation, a 52-method Subset Sum zoo, and 14 rounds on L-alg-006 (lemma DAG, level-2 lemma, a polynomial refutation with a renaming rule, merge and width experiments). Its README explains plainly why none of this leads to P = NP.

Everything was built in an adversarial loop: Claude builds, ChatGPT independently re-runs and attacks, and every finding is fixed and kept as a test. Nothing here is evidence for P = NP or P ≠ NP.

# Subset-sum candidate-killing harness

A tool for OpenGoat-style "P = NP algorithm search" on Subset Sum: plug in a candidate
fast algorithm, and the harness tries to kill it.

- **Correctness kill (decisive):** a certified instance where the candidate answers wrong. YES answers are certified by a witness; NO answers by the reviewed exact solver (meet-in-the-middle / Schroeppel–Shamir, which passed 5 rounds of independent review; see `../collab/claims.json`).
- **Growth evidence (empirical only):** how the candidate's self-counted work grows with input length on certified families. A rising local exponent is reported as a *super-polynomial signature*, never as a proof. A flat exponent is reported as "polynomial-looking on this range", also never as a proof.

## Add a candidate
Write `def my_algo(a, t, steps): ... return ('yes', witness_or_None) or ('no', None)` in `candidates.py`, call `steps.tick(k)` for your work, add it to `CANDIDATES`, then run `python harness.py --candidate my_algo`. It must answer yes or no, never "unknown". The harness writes `records/my_algo.json` and `records/my_algo.md`.

## Families (all certified)
`hard_planted` (density 1, planted weight n/2), `hard_no` (density 1, central target, certified NO), `hard_central`, `low_density_no` (2n-bit numbers, certified NO), `bit_growth` (fixed n = 12, growing bit length: catches pseudo-polynomial algorithms), `cardinality_mod_trap` (KH4: provably NO, but every fixed-modulus and cardinality check passes).

## Safeguards (v2, after ChatGPT harness review round 1)
Each candidate call runs in its own process with a 20 s wall limit and a 2 GiB memory limit. Timeouts, memory-outs, step-budget stops and crashes are recorded separately and never counted as wrong answers or fitted. Status is one of REFUTED, PASSED COMPLETED TESTS, INSUFFICIENT COMPLETED TESTS, RESOURCE LIMIT or EXECUTION ERROR, with attempted, completed, correct, incorrect, censored and error counts. Growth labels are descriptive (RISING / FLAT / IRREGULAR local exponent), because a polynomial with a late crossover can look like it is rising and a late exponential can look flat (KH1, KH2). Steps are self-reported, so wall time is recorded too. `--holdout` adds fresh random seeds, which are recorded in the output.

## Results so far (records/)
| Candidate | Result |
|---|---|
| greedy (largest first) | REFUTED: 8-number instance, false NO |
| modular_fingerprint (reachable modulo 7 primes ⇒ reachable) | REFUTED: certified-NO 12-number instance, false YES |
| local_consistency (AJRC-style: sound reductions + overlapping k = 6 groups made consistent ⇒ "yes") | REFUTED: smallest killer 11 numbers under 1,000; about 25% false YES at n = 12 with 12-bit numbers; proof-backed family (KH4) at every even n from 8 to 40 |
| cardinality_modular (ChatGPT: residues tracked per cardinality, intersected across primes) | REFUTED: random 12-number false YES; proof-backed family (KH4) |
| joint_envelope (ChatGPT: exact min/max sum per cardinality and joint residue) | REFUTED: proof-backed family (KH7) at n = 8–40 |
| bitset_dp (pseudo-polynomial DP) | PASSED COMPLETED TESTS, LOW COVERAGE (stopped by limits on large targets); rising local exponent in bit length |
| meet_in_the_middle (reference) | PASSED COMPLETED TESTS (181/181); rising local exponent in n; flat in bit length |

## The trap construction, and its exact scope
This is a variant of a classical construction, not a new one (see Prior work). Jeroslow (1974) showed that 2x1 + … + 2xn = n with n odd has no 0/1 solution, by parity, yet defeats branch-and-bound. Our items have the same "big multiple plus small remainder" shape as the decomposable knapsack problems of Krishnamoorthy and Pataki, which generalize Jeroslow's instance. What we add is only the adaptation: choosing the multiplier so that the parity is hidden from gcd, cardinality and modular checks, and using it against the specific modular and envelope deciders listed above.

Items alternate 2P+1 and 4P+1, target t = P·B + n/2 with B odd and P > n. Every subset sum equals P·(even number) + (number of items chosen). So hitting t would force exactly n/2 items and then an even number equal to the odd B, which is impossible. Yet when P is a multiple of every modulus an algorithm checks, the target passes range, gcd, cardinality and every modular test, and (KH7) even lies inside the exact min/max envelope for its cardinality and joint residue.
**Proven claim:** for any fixed finite set of moduli, these global necessary conditions can all hold on a NO instance, for all sufficiently large even n. **Not claimed:** that every algorithm using them fails. Branching, further exact deductions or adaptive arithmetic (for example, noticing the "P·even + count" structure) can solve this family easily. The open question is whether such hidden structure can be found efficiently on general hard random instances.

## Prior work
The ideas here are classical; this repo packages and tests them.
- **Parity trap:** R. G. Jeroslow, "Trivial integer programs unsolvable by branch-and-bound", *Mathematical Programming* 6 (1974). doi:10.1007/BF01580225
- **Decomposable knapsacks** (coefficients = big multiple + small remainder, generalizing Jeroslow, Chvátal, Todd, Avis, Aardal–Lenstra): B. Krishnamoorthy, G. Pataki, "Column basis reduction and decomposable knapsack problems", *Discrete Optimization* (2009). arXiv:0807.1317. They also show such instances become easy with the right branching direction, which matches our scope note.
- **Hard knapsacks for branch-and-bound + DP + divisibility:** V. Chvátal, "Hard knapsack problems", *Operations Research* 28(6):1402–1411 (1980). doi:10.1287/opre.28.6.1402. Extended by S. Jukna, G. Schnitger, "Yet harder knapsack problems".
- **Algebraic proof-system lower bounds for knapsack:** D. Grigoriev, "Complexity of Positivstellensatz proofs for the knapsack", *Computational Complexity* 10(2):139–154 (2001). doi:10.1007/s00037-001-8192-0
- **Hard instance generators:** D. Pisinger, "Where are the hard knapsack problems?", *Computers & Operations Research* 32 (2005) 2271–2284.
- **Exact and representation algorithms used here:** Horowitz–Sahni (1974) meet-in-the-middle; Schroeppel–Shamir (1981); Howgrave-Graham–Joux (2010) and Becker–Coron–Joux (2011) representation technique (rep.py is a simplified two-level version).
- **Catalogue of claimed P vs NP resolutions:** G. J. Woeginger, "The P-versus-NP page" (maintained until 2016).

What appears new, as far as we found, is only the package: an open harness that runs claimed subset-sum deciders against certified and proof-backed killer families, with reproducible, honestly labelled records.

## Caveats
- Growth labels are descriptive; finite data does not determine complexity (KH1, KH2).
- Steps are self-reported; wall time is recorded too.
- Growth rows average completed runs only, so they can carry survivor bias. Censored runs are listed separately.
- Process isolation with limits is resource control, not a security sandbox. Run untrusted candidates only on a disposable machine.
- Replay a holdout run exactly with `--seeds a,b`.

## Review history
Built with an adversarial review loop: Claude builds, ChatGPT independently re-runs and attacks, and every finding is fixed and kept as a test. The exact reference solver passed 5 review rounds (10 issues found and fixed, including one critical false NO). The harness has had 2 rounds (5 harness issues: KH1–KH3, KH5, KH6); ChatGPT also contributed the KH4 and KH7 candidates and their proof-backed killer families.

## What this is not
It does not prove P ≠ NP, or that no polynomial algorithm exists. It kills specific candidates quickly and reproducibly, which is what an algorithm-search program needs. Every recorded counterexample has been re-checked by brute force.
