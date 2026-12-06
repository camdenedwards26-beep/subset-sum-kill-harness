## Candidate: local_consistency

**Claimed:** CLAIM (AJRC-style): run the sound reductions, then make small overlapping groups of k items arc-consistent (each group keeps only assignments whose residual target passes range + modular checks on the other items, and overlapping groups must agree). If no group is emptied, the instance is satisfiable. Every deduction is sound; the CLAIM that local consistency implies a solution is the part under test. Polynomial: O(n * 2^k * n * p) for fixed k and primes.

**Status:** REFUTED
Attempted 53, completed 53 (correct 50, incorrect 3), stopped by limits 0, errors 0. YES answers: 0 with verified witness, 42 decision-only (certified by the reference solver).

**Refuted by:** family `hard_no`, n = 12, seed 2: answered YES, truth is NO.
Instance: a = [1865, 3083, 2873, 1572, 2570, 256, 1373, 2817, 517, 363, 3189, 2865], t = 11711.
Certified truth: NO (exact reference solver: no subset exists).

**Smallest killer found** (random search, n = 7–12): a = [82, 94, 147, 215, 321, 608, 678, 693, 718, 907, 958], t = 3200. Local consistency answers YES. Brute force over all 2,048 subsets and the reference solver both say NO.

**How often it fails** (central targets, 800 random instances per cell): no false YES at n ≤ 10; n = 11: 3–6 per 800 (10–12-bit values); n = 12: 9 (9-bit), 41 (10-bit), 121 (11-bit), 201 (12-bit) per 800, so about 25% wrong at 12 numbers of 12 bits.

**Proof-backed killer family** (`cardinality_mod_trap`, KH4): items alternate 2P+1 and 4P+1, where P = 61·127·251·509·1021 covers every prime the candidate uses; t = P·B + n/2 with B odd. Every subset sum is P·(even) + (number of items), so the answer is provably NO. Local consistency answers YES at every even n from 8 to 40. (At n = 2–6 it answers correctly: preprocessing or its exact small-case enumeration catches it.) This family is a Jeroslow-style (1974) decomposable-knapsack construction (Krishnamoorthy–Pataki); see README, Prior work.

**What this shows, and what it does not** (scope corrected by ChatGPT review, harness round 2): for any fixed finite set of moduli, the global necessary conditions (range, gcd, cardinality window and reachability modulo those moduli) can all hold simultaneously on a NO instance, for all sufficiently large even n. It does NOT show that every algorithm that uses these checks fails. Algorithms that branch, make further exact deductions or change the arithmetic adaptively are not covered.

**What it left behind:** every deduction is sound, so as a preprocessing step it is safe. It just cannot decide on its own.

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 485, 16: 1631, 20: 2004, 24: 2667, 28: 3752, 32: 4606, 36: 5557, 40: 7023 (steps). IRREGULAR local exponents [2.19, 0.48, 0.76, 1.13, 0.78, 0.78, 1.15] (descriptive; finite data does not determine complexity).
- `bit_growth` (x = bits): 8: 524, 12: 502, 16: 496, 20: 506, 24: 484, 28: 509, 32: 486 (steps). FLAT LOCAL EXPONENT about -0.1 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate local_consistency`.
