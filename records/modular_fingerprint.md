## Candidate: modular_fingerprint

**Claimed:** CLAIM: if the target is in range and reachable modulo several primes, it is reachable. (The 'modular fingerprint' idea from the project archive, used as a decider.)

**Status:** REFUTED
Attempted 53, completed 53 (correct 50, incorrect 3), stopped by limits 0, errors 0. YES answers: 0 with verified witness, 42 decision-only (certified by the reference solver).

**Refuted by:** family `hard_no`, n = 12, seed 2: answered YES, truth is NO.
Instance: a = [1865, 3083, 2873, 1572, 2570, 256, 1373, 2817, 517, 363, 3189, 2865], t = 11711.
Certified truth: NO (exact reference solver: no subset exists).

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 1535, 16: 2045, 20: 2557, 24: 3064, 28: 3575, 32: 4086, 36: 4597, 40: 5108 (steps). FLAT LOCAL EXPONENT about 0.5 on the tested range (descriptive; finite data does not determine complexity).
- `bit_growth` (x = bits): 8: 1535, 12: 1535, 16: 1535, 20: 1535, 24: 1535, 28: 1535, 32: 1535 (steps). FLAT LOCAL EXPONENT about 0.0 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate modular_fingerprint`.
