## Candidate: greedy

**Claimed:** CLAIM: taking the largest item that still fits, repeatedly, finds a solution whenever one exists.

**Status:** REFUTED
Attempted 3, completed 3 (correct 0, incorrect 3), stopped by limits 0, errors 0. YES answers: 0 with verified witness, 0 decision-only (certified by the reference solver).

**Refuted by:** family `hard_planted`, n = 8, seed 0: answered NO, truth is YES.
Instance: a = [176, 115, 249, 174, 124, 168, 41, 49], t = 509.
Certified truth: YES (witness indices [0, 4, 5, 6]).

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 60, 16: 96, 20: 120, 24: 144, 28: 168, 32: 224, 36: 252, 40: 280 (steps). FLAT LOCAL EXPONENT about 0.7 on the tested range (descriptive; finite data does not determine complexity).
- `bit_growth` (x = bits): 8: 60, 12: 60, 16: 60, 20: 60, 24: 60, 28: 60, 32: 60 (steps). FLAT LOCAL EXPONENT about 0.0 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate greedy`.
