"""Measure per-iteration success rate of engine configs on planted instances."""
import sys, json
import common, bcj, params


def rate(n, ms, slack, inst=5, iters=20, ks=None):
    e = bcj.config(n, n // 2, ms, slack, ks)
    hits = tot = 0; secs = 0.0
    for s in range(inst):
        a, t, _ = common.planted(n, n, n // 2, 900 + s)
        for it in range(iters):
            r = bcj.rep_solve(a, t, n // 2, e, seed=7, iters=1, first_iter=it, time_limit=120)
            tot += 1; hits += r['result'] == 'YES'; secs += r['per_iter'][0]['seconds'] if r['per_iter'] else 0
    return dict(n=n, ms=list(ms), slack=slack, ks=e['ks'], rate=hits / tot, sec_per_iter=secs / tot,
                sec_per_success=(secs / hits if hits else None), model_cost_log2=e['cost_log2'])


if __name__ == '__main__':
    n = int(sys.argv[1])
    for D in (2, 3):
        for ms in ([(0,) * D] + ([(1,) * D] if D == 3 else [])):
            for slack in (0, 1, 2, 3):
                try:
                    print(json.dumps(rate(n, ms, slack, iters=10)), flush=True)
                except ValueError as ex:
                    print(ms, slack, ex)
