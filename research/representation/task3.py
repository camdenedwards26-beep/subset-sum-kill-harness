"""Task 3: per-run miss rate on planted YES instances, reruns for miss chance < 1e-6,
validation on fresh YES instances and on certified NO instances (ss.py)."""
import math, random, time, sys
import common, bcj, task1
from confidence import lower_bound, reruns_needed, confident_search
from ss import ss_mod

PLAN = [('hgj2', 48, 20, 40), ('hgj2', 56, 20, 30), ('hgj2', 64, 10, 20), ('bcj3', 48, 20, 30), ('bcj3', 56, 10, 20)]


def per_run_rates(name, n, inst, runs):
    e = task1.solver_config(name, n); per_inst = []
    for s in range(inst):
        seed = 50000 + 1000 * n + s
        a, t, _ = common.planted(n, n, n // 2, seed)
        hits = 0; secs = 0.0
        for it in range(runs):
            r = bcj.rep_solve(a, t, n // 2, e, seed=seed, iters=1, first_iter=it, time_limit=600)
            hits += r['result'] == 'YES'; secs += r['seconds']
        per_inst.append(dict(seed=seed, runs=runs, hits=hits, seconds=secs))
        print(name, n, s, hits, '/', runs, flush=True)
    H = sum(x['hits'] for x in per_inst); N = sum(x['runs'] for x in per_inst); q = H / N
    # homogeneity: chi-square of per-instance hit counts against a common rate (dof = inst-1)
    chi2 = sum((x['hits'] - runs * q) ** 2 / (runs * q * (1 - q)) for x in per_inst) if 0 < q < 1 else None
    q_lo = lower_bound(H, N)
    return dict(solver=name, n=n, instances=per_inst, hits=H, runs=N, rate=q, rate_lo95=q_lo, chi2=chi2, dof=inst - 1,
                reruns_for_1e6_point=reruns_needed(q) if q < 1 else 1,
                reruns_for_1e6_lo95=reruns_needed(q_lo) if q_lo > 0 else None, config=dict(ms=e['ms'], ks=e['ks']))


def validate(name, n, q_lo, yes_inst=10, no_inst=3):
    e = task1.solver_config(name, n); out = []
    for s in range(yes_inst):                         # fresh planted YES instances (different seeds)
        seed = 90000 + 1000 * n + s
        a, t, _ = common.planted(n, n, n // 2, seed)
        t0 = time.perf_counter(); res = confident_search(a, t, n // 2, e, q_lo, seed=seed)
        out.append(dict(kind='planted_yes', seed=seed, result=res[0], reruns=res[2] if res[0] == 'YES' else None,
                        p=res[1] if res[0] != 'YES' else None, seconds=time.perf_counter() - t0))
    rnd = random.Random(n)
    k = 0
    while sum(o['kind'] == 'certified_no' for o in out) < no_inst and k < 50:   # random targets, certified NO by ss.py
        k += 1
        seed = 95000 + 1000 * n + k
        a, _, _ = common.planted(n, n, n // 2, seed)
        t = random.Random(seed).randrange(sum(a) // 3, 2 * sum(a) // 3)
        t0 = time.perf_counter(); d, _ = ss_mod(a, t); tss = time.perf_counter() - t0
        if d != 'no':
            continue
        t0 = time.perf_counter(); res = confident_search(a, t, n // 2, e, q_lo, seed=seed)
        out.append(dict(kind='certified_no', seed=seed, target=t, ss_seconds=tss, result=res[0],
                        p=res[1] if res[0] != 'YES' else None, message=res[2] if res[0] != 'YES' else None,
                        seconds=time.perf_counter() - t0))
        print(out[-1]['message'], flush=True)
    return out


def main():
    rows = []
    for name, n, inst, runs in PLAN:
        r = per_run_rates(name, n, inst, runs)
        if n == 48:
            r['validation'] = validate(name, n, r['rate_lo95'])
        rows.append(r); common.save_json('task3_confidence.json', rows)
        print({k: v for k, v in r.items() if k not in ('instances', 'validation')}, flush=True)


if __name__ == '__main__':
    main()
