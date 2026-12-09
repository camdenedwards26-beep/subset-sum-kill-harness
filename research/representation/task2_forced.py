"""Task 2 follow-up: fix 1 with a FORCED exclusion guess g = n/4 (the cost model chose g = 0 for
most weights, so the main run did not test the idea). Same instances as task2.py."""
import math
import common, task2

rows = []
for n in (48, 64):
    for f in (0.2, 0.1, 0.05):
        w = max(2, round(f * n)); g = n // 4
        for s in range(task2.INST):
            seed = 7000 + 100 * n + 10 * w + s
            a, t, _ = common.planted(n, n, w, seed)
            r = task2.run_fix(a, t, w, g, 'rep', seed + 7, task2.CAP_S)
            rows.append(dict(n=n, frac=f, w=w, seed=seed, g=g, p_guess=math.comb(n - w, g) / math.comb(n, g), **r))
            common.save_json('task2_forced_guess.json', rows); print(rows[-1], flush=True)
