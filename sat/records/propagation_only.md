## SAT candidate: propagation_only

**Claimed:** CLAIM (a typical 'fast' heuristic): unit propagation plus failed-literal probing finds a contradiction in every unsatisfiable formula; otherwise answer SAT. Polynomial time.

**Status:** REFUTED
Attempted 3, completed 3 (correct 0, incorrect 3), stopped by limits 0, errors 0.

**Refuted by:** family `tseitin`, size 10, seed 0 (15 variables, 40 clauses): answered SAT, truth is UNSAT (analytic).

**Growth** (average conflicts on completed runs; descriptive only):
- `tseitin` (x = vertices): 20: 4,880, 30: 10,920, 40: 19,360, 50: 30,200, 60: 43,440, 70: 59,080, 80: 77,120, 100: 120,400, 150: 270,600, 200: 480,800. FLAT LOCAL EXPONENT about 2.0 on the tested range (descriptive; finite data does not determine complexity).
- `bit_php` (x = l (2^l+1 pigeons)): 2: 840, 3: 15,840, 4: 298,112, 5: 5,592,576. FLAT LOCAL EXPONENT about 1.3 on the tested range (descriptive; finite data does not determine complexity). Stopped by limits at: [(6, ['STEP_LIMIT'])].
- `random_3cnf` (x = variables): 50: 21,513, 75: 48,320, 100: 85,626, 125: 133,532, 150: 192,339, 175: 261,846, 200: 341,652, 250: 533,565, 300: 768,078. FLAT LOCAL EXPONENT about 2.0 on the tested range (descriptive; finite data does not determine complexity).

**Reproduce:** `python sat_harness.py --candidate propagation_only`.
