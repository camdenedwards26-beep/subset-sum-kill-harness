## Candidate: meet_in_the_middle

**Claimed:** The reviewed exact reference (Horowitz–Sahni meet-in-the-middle). Correct on every input; included to show what the growth test reports for a correct exponential algorithm. Steps = subset sums enumerated (2^(n/2) per half) plus sorting.

**Status:** PASSED COMPLETED TESTS
Attempted 181, completed 181 (correct 181, incorrect 0), stopped by limits 0, errors 0. YES answers: 72 with verified witness, 0 decision-only (certified by the reference solver).

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 1024, 16: 5120, 20: 24576, 24: 114688, 28: 524288, 32: 2359296, 36: 10485760, 40: 46137344 (steps). RISING LOCAL EXPONENT 2.91 -> 7.29 on the tested range (descriptive; finite data does not determine complexity).
- `bit_growth` (x = bits): 8: 1024, 12: 1024, 16: 1024, 20: 1024, 24: 1024, 28: 1024, 32: 1024 (steps). FLAT LOCAL EXPONENT about 0.0 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python harness.py --candidate meet_in_the_middle`.
