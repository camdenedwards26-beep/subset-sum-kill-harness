## SAT candidate: cdcl_parity

**Claimed:** CLAIM under test (OpenGoat L-alg-001, attempt 3): clause learning combined with Gaussian elimination over parities decides SAT in polynomial time. Implementation: standard XOR recovery from the CNF (recover_xors), then CryptoMiniSat with the recovered parity constraints (Gauss-Jordan) plus the remaining clauses. Steps = conflicts, measured by doubling conflict limits (an upper bound within a factor of 2).

**Status:** PASSED COMPLETED TESTS
Attempted 32, completed 32 (correct 32, incorrect 0), stopped by limits 0, errors 0.

**Growth** (average conflicts on completed runs; descriptive only):
- `tseitin` (x = vertices): 20: 64, 30: 64, 40: 64, 50: 64, 60: 64, 70: 64, 80: 64, 100: 64, 150: 64, 200: 64. FLAT LOCAL EXPONENT about 0.0 on the tested range (descriptive; finite data does not determine complexity).
- `bit_php` (x = l (2^l+1 pigeons)): 2: 64, 3: 16,320. too few completed points. Stopped by limits at: [(4, ['TIME_LIMIT'])].
- `random_3cnf` (x = variables): 50: 149, 75: 789, 100: 1,984, 125: 4,032, 150: 13,589, 175: 43,627, 200: 43,627, 250: 436,843, 300: 2,097,088. IRREGULAR local exponents [4.1, 3.22, 3.19, 6.63, 7.53, 0.0, 10.32, 8.6] (descriptive; finite data does not determine complexity). Stopped by limits at: [(300, ['TIME_LIMIT'])].

**Reproduce:** `python sat_harness.py --candidate cdcl_parity`.
