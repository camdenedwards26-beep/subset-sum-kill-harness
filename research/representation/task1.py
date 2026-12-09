"""Task 1: size record for representation search on planted density-1 instances.
Usage: python task1.py SOLVER   (SOLVER in hgj2, hgj3, bcj3). Appends to results/task1_<solver>.json."""
import sys, json, os, itertools, time
import common, bcj, params

NS = (48, 56, 64, 72, 80, 88, 96)
INST = 5
PER_INSTANCE_S = 1800
MAX_LIST = 1 << 26


def solver_config(name, n):
    if name == 'hgj2':
        return bcj.config(n, n // 2, (0, 0), 0)
    if name == 'hgj3':
        return bcj.config(n, n // 2, (0, 0, 0), 2)
    return bcj.config(n, n // 2, (1, 1, 1), 1)  # BCJ-style: one minus-one per node at each level (tuned at n=48)


def main(name):
    out_path = f'task1_{name}.json'
    rows = []
    for n in NS:
        e = solver_config(name, n)
        for s in range(INST):
            seed = 1000 * n + s
            a, t, _ = common.planted(n, n, n // 2, seed)
            r = bcj.rep_solve(a, t, n // 2, e, seed=seed, iters=100000, time_limit=PER_INSTANCE_S, max_list=MAX_LIST)
            st = [p['status'] for p in r['per_iter']]
            row = dict(solver=name, n=n, seed=seed, instance='common.planted(n, n, n//2, seed)', ms=e['ms'], ks=e['ks'],
                       D=e['D'], result=r['result'], time_s=r['seconds'], peak_kb=r['peak_kb'], iters=r['iters'],
                       overflow_iters=st.count('overflow'), model_cost_log2=e['cost_log2'],
                       max_lists={k: max(p.get(k, 0) for p in r['per_iter']) for k in ('base', 'L1', 'L2', 'L3')} if r['per_iter'] else {},
                       witness=r['witness'])
            rows.append(row); common.save_json(out_path, rows)
            print(name, n, s, r['result'], r['iters'], '%.1fs' % r['seconds'], r['peak_kb'], flush=True)
        done = [x for x in rows if x['n'] == n]
        if sum(x['result'] == 'YES' for x in done) == 0:
            print(name, 'stopping: no success at n =', n, flush=True); break


if __name__ == '__main__':
    main(sys.argv[1])
