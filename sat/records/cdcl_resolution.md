## SAT candidate: cdcl_resolution

**Claimed:** CLAIM under test: plain clause learning (CaDiCaL), i.e. a resolution-based method, decides SAT in polynomial time. (Expected to die on Tseitin, bit PHP and random 3-CNF: resolution lower bounds are known for all three.)

**Status:** PASSED COMPLETED TESTS
Attempted 32, completed 32 (correct 32, incorrect 0), stopped by limits 0, errors 0.

**Growth** (average conflicts on completed runs; descriptive only):
- `tseitin` (x = vertices): 20: 506, 30: 1,635, 40: 1,975, 50: 15,147, 60: 494,916, 70: 712,204. IRREGULAR local exponents [2.89, 0.66, 9.13, 19.12, 2.36] (descriptive; finite data does not determine complexity). Stopped by limits at: [(80, ['TIME_LIMIT'])].
- `bit_php` (x = l (2^l+1 pigeons)): 2: 47, 3: 6,551. too few completed points. Stopped by limits at: [(4, ['TIME_LIMIT'])].
- `random_3cnf` (x = variables): 50: 93, 75: 272, 100: 727, 125: 1,246, 150: 4,567, 175: 13,999, 200: 17,895, 250: 134,939, 300: 678,130. IRREGULAR local exponents [2.64, 3.44, 2.42, 7.09, 7.23, 1.85, 9.05, 8.86] (descriptive; finite data does not determine complexity).

**Reproduce:** `python sat_harness.py --candidate cdcl_resolution`.
