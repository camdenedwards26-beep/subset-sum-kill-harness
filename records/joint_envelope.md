## Candidate: joint_envelope

**Claimed:** CLAIM (ChatGPT, harness round 2, KH7): for every exact cardinality c and joint residue r mod M, track the minimum and maximum attainable subset sums; accept iff t lies inside one of these intervals with the right residue. Stronger than independent moduli: it keeps joint congruence and exact cardinality-conditioned extrema. (Sparse states; the state count is not polynomially bounded in general.)

**Status:** REFUTED
Attempted 179, completed 119 (correct 116, incorrect 3), stopped by limits 60, errors 0. YES answers: 0 with verified witness, 51 decision-only (certified by the reference solver).

**Refuted by:** family `parity_quotient_trap`, n = 8, seed 0: answered YES, truth is NO.
Instance: a = [33734149372356733965, 67468298744713467929, 33734149372356733965, 67468298744713467929, 33734149372356733965, 67468298744713467929, 33734149372356733965, 67468298744713467929], t = 219271970920318770770.
Certified truth: NO (exact reference solver: no subset exists).

**Stopped by resource limits** on 60 correctness instances (first: hard_planted n=24, MEMORY_LIMIT). Not counted as wrong.

**Proof-backed killer family** (KH7, from ChatGPT): `parity_quotient_trap`. M = lcm(2, 61, 127, 251, 509, 1021, 2039, 4093); items alternate 2M+1 and 4M+1; t = M·B + n/2 with B odd. Provably NO (subset sums are M·even + c). Yet t lies inside the exact k-item interval [2Mk + k, 4Mk + k] with the matching joint residue, so the candidate answers YES at n = 8, 12, 16, 20 and 40. Why it fails: compressing sums to (cardinality, residue, min, max) loses the parity of the quotient. This family is a Jeroslow-style (1974) decomposable-knapsack construction (Krishnamoorthy–Pataki); see README, Prior work.

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 4078, 16: 64407, 20: 1041169 (steps). IRREGULAR local exponents [4.98, 6.48] (descriptive; finite data does not determine complexity). Censored at: [(24, ['MEMORY_LIMIT'])].
- `bit_growth` (x = bits): 8: 2626, 12: 3996, 16: 4093, 20: 4095, 24: 4095, 28: 4095, 32: 4095 (steps). IRREGULAR local exponents [1.06, 0.08, 0.0, 0.0, 0.0, 0.0] (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate joint_envelope`.
