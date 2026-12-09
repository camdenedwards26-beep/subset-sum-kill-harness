"""Task 1 cross-check: confirm a few n <= 56 planted instances with ss.py (exact, Schroeppel-Shamir)."""
import time
import common
from common import run_measured
from ss import ss_mod

rows = []
for n, s in ((48, 0), (48, 1), (48, 2), (56, 0)):
    seed = 1000 * n + s
    a, t, _ = common.planted(n, n, n // 2, seed)
    r = run_measured(ss_mod, (a, t), timeout=3600)
    d, w = r['value'] if r['status'] == 'ok' else (None, None)
    rows.append(dict(n=n, seed=seed, solver='ss.ss_mod', status=r['status'], result=d,
                     witness_ok=(d == 'yes' and sum(a[i] for i in w) == t), time_s=r['seconds'], peak_kb=r['peak_kb']))
    common.save_json('task1_ss_check.json', rows); print(rows[-1], flush=True)
