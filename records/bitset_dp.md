## Candidate: bitset_dp

**Claimed:** CLAIM: the classic dynamic program is 'polynomial' (it is: in the VALUE of t, i.e. pseudo-polynomial). Correct on every input; the growth test is the point.

**Status:** PASSED COMPLETED TESTS, LOW COVERAGE (114/181)
Attempted 181, completed 114 (correct 114, incorrect 0), stopped by limits 67, errors 0. YES answers: 0 with verified witness, 53 decision-only (certified by the reference solver).

**Stopped by resource limits** on 67 correctness instances (first: hard_planted n=28, STEP_LIMIT). Not counted as wrong.

**Growth evidence** (average self-reported work on completed runs; descriptive only):
- `hard_planted` (x = n): 12: 2415, 16: 68592, 20: 1492565, 24: 38658258 (steps). RISING LOCAL EXPONENT 6.04 -> 8.66 on the tested range (descriptive; finite data does not determine complexity). Censored at: [(28, ['STEP_LIMIT'])].
- `bit_growth` (x = bits): 8: 219, 12: 3282, 16: 56430, 20: 937683, 24: 14944374 (steps). RISING LOCAL EXPONENT 6.83 -> 15.35 on the tested range (descriptive; finite data does not determine complexity). Censored at: [(28, ['STEP_LIMIT'])].

**Reproduce:** `python harness.py --candidate bitset_dp`.
