"""Task 3 follow-up: instances with 0 hits in the pooled measurement get 200 more runs each,
to test whether the per-run success rate is instance-dependent."""
import common, bcj, task1, json
from confidence import lower_bound

rows = []
src = [r for r in common.load_json('task3_confidence.json') if r['solver'] == 'hgj2' and r['n'] == 56][0]
low = [x for x in src['instances'] if x['hits'] == 0]
e = task1.solver_config('hgj2', 56)
ctrl = sorted(src['instances'], key=lambda x: -x['hits'])[:2]          # two easy instances as controls
for x in low + ctrl:
    a, t, _ = common.planted(56, 56, 28, x['seed'])
    hits = 0
    for it in range(1000, 1200):                                       # fresh run indices (independent of the first 30)
        r = bcj.rep_solve(a, t, 28, e, seed=x['seed'], iters=1, first_iter=it)
        hits += r['result'] == 'YES'
    rows.append(dict(seed=x['seed'], first_hits=x['hits'], first_runs=x['runs'], more_hits=hits, more_runs=200,
                     rate=hits / 200, rate_lo95=lower_bound(hits, 200), control=x in ctrl))
    common.save_json('task3_hard_instances.json', rows); print(rows[-1], flush=True)
