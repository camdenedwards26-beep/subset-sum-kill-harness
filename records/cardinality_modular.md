## Candidate: cardinality_modular

**Claimed:** CLAIM (proposed by ChatGPT, harness round 1): run the sound reductions, then for each prime track which residues are reachable with EXACTLY c items, for every c in the cardinality window; if some cardinality is consistent with every prime, the instance is satisfiable. Stronger than independent modular checks; polynomial for fixed primes.

**Status:** REFUTED
Attempted 51, completed 51 (correct 48, incorrect 3), stopped by limits 0, errors 0. YES answers: 0 with verified witness, 42 decision-only (certified by the reference solver).

**Refuted by:** family `hard_no`, n = 12, seed 0: answered YES, truth is NO.
Instance: a = [422, 1177, 3568, 3120, 3815, 1408, 941, 4007, 592, 2641, 3820, 2104], t = 13776.
Certified truth: NO (exact reference solver: no subset exists).

**Proof-backed killer family** (KH4, from ChatGPT): `cardinality_mod_trap` (items 2P+1 / 4P+1, t = P·B + n/2, B odd). Provably NO; the candidate answers YES at n = 4 to 40 (preprocessing catches n = 2). This family is a Jeroslow-style (1974) decomposable-knapsack construction (Krishnamoorthy–Pataki); see README, Prior work.

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 2562, 16: 4472, 20: 6910, 24: 9876, 28: 13370, 32: 17392, 36: 21942, 40: 27020 (steps). FLAT LOCAL EXPONENT about 1.0 on the tested range (descriptive; finite data does not determine complexity).
- `bit_growth` (x = bits): 8: 2562, 12: 2562, 16: 2562, 20: 2562, 24: 2562, 28: 2562, 32: 2562 (steps). FLAT LOCAL EXPONENT about 0.0 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate cardinality_modular`.
