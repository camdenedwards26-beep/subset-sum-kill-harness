"""Task 2: representation advantage vs solution weight, and two fixes.

For n in (48, 64) and w = round(f*n), f in (0.5, 0.3, 0.2, 0.1, 0.05):
 (a) representation search (2-level {0,1} tree, weight w): measured work = sum over iterations
     of base-list entries + list entries + merged pairs; measured time; success.
 (b) weight-aware MITM (complete for weight w): each half enumerates all subsets with <= w items;
     work = 2 * sum_{i<=w} C(n/2, i) (exact count); timed where it fits.
 Fix 1: guess g numbers that are NOT in the solution and delete them (success chance
     C(n-w, g)/C(n, g) per guess), then run representation search on n-g numbers, weight w.
 Fix 2: same guess, then dedup_mitm (exact) on the reduced instance.
"""
import math, random, time, sys
import numpy as np
import common, bcj, params
from dedup import dedup_mitm

FRACS = (0.5, 0.3, 0.2, 0.1, 0.05)
INST = 3
CAP_S = 300


def rep_work(per_iter):
    return sum(sum(v for k, v in p.items() if k[0] in 'LP' or k == 'base') for p in per_iter)


def rep_config(n, w):
    for slack in (0, 1, 2):
        try:
            e = bcj.config(n, w, (0, 0), slack)
            if min(e['ks']) >= 0:
                return e
        except ValueError:
            pass
    return None


def wmitm_count(n, w):
    h = n // 2
    return sum(math.comb(h, i) for i in range(w + 1)) + sum(math.comb(n - h, i) for i in range(w + 1))


def wmitm(a, t, w, limit=1 << 23):
    """Complete weight-w MITM; returns (decision, work) or (None, work) when over limit."""
    n = len(a); h = n // 2; work = wmitm_count(n, w)
    if work > 2 * limit:
        return None, work
    def lists(vals):
        s = np.zeros(1, np.int64); c = np.zeros(1, np.int8)
        for v in vals:
            keep = c < w
            s = np.concatenate([s, s[keep] + np.int64(v)]); c = np.concatenate([c, c[keep] + 1])
        return s, c
    if sum(a) >= (1 << 62):                     # exact big-integer path
        def plist(vals):
            out = [(0, 0)]
            for v in vals:
                out += [(x + v, c + 1) for x, c in out if c < w]
            return out
        right = set(plist(a[h:]))
        return ('yes' if any((t - x, w - c) in right for x, c in plist(a[:h])) else 'no'), work
    s1, c1 = lists(a[:h]); s2, c2 = lists(a[h:])
    key2 = s2 * 64 + c2; o = np.sort(key2)
    need = (np.int64(t) - s1) * 64 + (w - c1)
    pos = np.minimum(np.searchsorted(o, need), len(o) - 1)
    return ('yes' if np.any(o[pos] == need) else 'no'), work


def guess_g(n, w, solver):
    """Exclusion guess size g minimising predicted cost: C(n,g)/C(n-w,g) guesses times the
    predicted per-guess cost (rep: model cost of the reduced tree; dedup: 2^((n-g)/2)). n-g >= 16."""
    best = (float('inf'), 0)
    for g in range(0, n - max(16, w) + 1):
        lg = math.log2(math.comb(n, g) / math.comb(n - w, g))
        if solver == 'rep':
            e = rep_config(n - g, w)
            if e is None:
                continue
            c = e['cost_log2'] - math.log2(max(e['psucc_model'], 1e-3))
        else:
            c = (n - g) / 2
        best = min(best, (lg + c, g))
    return best[1], best[0]


def run_fix(a, t, w, g, solver, seed, cap_s):
    """Repeat: delete g random numbers, solve the reduced instance. Returns dict."""
    rnd = random.Random(seed); n = len(a); t0 = time.perf_counter(); guesses = 0; work = 0
    while time.perf_counter() - t0 < cap_s:
        guesses += 1
        keep = sorted(rnd.sample(range(n), n - g)); b = [a[i] for i in keep]
        if solver == 'rep':
            e = rep_config(n - g, w)
            r = bcj.rep_solve(b, t, w, e, seed=seed + guesses, iters=3, time_limit=cap_s)
            work += rep_work(r['per_iter'])
            if r['result'] == 'YES':
                return dict(found=True, guesses=guesses, work=work, seconds=time.perf_counter() - t0)
        else:
            st = {}
            d, wit = dedup_mitm(b, t, st)
            work += sum(hh['peak'] for hh in st['halves'])
            if d == 'yes':
                return dict(found=True, guesses=guesses, work=work, seconds=time.perf_counter() - t0)
    return dict(found=False, guesses=guesses, work=work, seconds=time.perf_counter() - t0)


def main():
    import os
    rows = common.load_json('task2_weight.json') if os.path.exists(os.path.join(common.RESULTS, 'task2_weight.json')) else []
    done = {r['seed'] for r in rows}
    for n in (48, 64):
        for f in FRACS:
            w = max(2, round(f * n))
            for s in range(INST):
                seed = 7000 + 100 * n + 10 * w + s
                if seed in done:
                    continue
                a, t, sol = common.planted(n, n, w, seed)
                row = dict(n=n, frac=f, w=w, seed=seed, instance='common.planted(n, n, w, seed)')
                e = rep_config(n, w)
                r = bcj.rep_solve(a, t, w, e, seed=seed, iters=100000, time_limit=CAP_S)
                row['rep'] = dict(result=r['result'], iters=r['iters'], work=rep_work(r['per_iter']), seconds=r['seconds'],
                                  peak_kb=r['peak_kb'], ks=e['ks'])
                t0 = time.perf_counter(); d, wk = wmitm(a, t, w)
                row['wmitm'] = dict(result=d, work=wk, seconds=time.perf_counter() - t0 if d else None)
                for solver in ('rep', 'dedup'):
                    g, pred = guess_g(n, w, solver)
                    row[f'fix_{solver}'] = dict(g=g, p_guess=math.comb(n - w, g) / math.comb(n, g), predicted_log2=pred)
                    if solver == 'dedup' and n - g > 44:
                        row['fix_dedup']['skipped'] = 'reduced n > 44'; continue
                    row[f'fix_{solver}'].update(run_fix(a, t, w, g, solver, seed + (solver == 'dedup'), CAP_S))
                rows.append(row); common.save_json('task2_weight.json', rows)
                print(n, w, s, row['rep']['result'], row['rep']['work'], row['wmitm']['work'],
                      row.get('fix_rep'), row.get('fix_dedup'), flush=True)


if __name__ == '__main__':
    main()
