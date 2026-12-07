"""Ablation (ChatGPT round 2): bounded resolution vs bounded affine (conditional-parity)
saturation vs semantic window parity, on small instances. Per run: result, clauses
derived, time. 'unsat' = sound refutation found; 'closed' = saturated with no conclusion;
'budget' = gave up at the clause budget; 'TIMEOUT' = over the time cap."""
import json, signal, time, sys
from affine import saturate
from sat_candidates import derive_parities, gauss_gf2, Steps
from sat_families import tseitin, bit_php, random_3cnf_unsat

CAP_S = 20; BUDGET = 6000


class TO(Exception):
    pass


def _alarm(*_):
    raise TO


signal.signal(signal.SIGALRM, _alarm)


def run(fn):
    signal.alarm(CAP_S); t0 = time.perf_counter()
    try:
        out = fn()
    except TO:
        out = ('TIMEOUT', None)
    finally:
        signal.alarm(0)
    return out + (round(time.perf_counter() - t0, 2),)


def res_bounded(cl, W):          # ordinary resolution: every equation has one variable
    st = {}; r = saturate(cl, W=W, S=1, max_clauses=BUDGET, stats=st); return r, st.get('derived')


def affine_bounded(cl, W, S):
    st = {}; r = saturate(cl, W=W, S=S, max_clauses=BUDGET, stats=st); return r, st.get('derived')


def window_parity(cl, w):
    s = Steps(); rows, u = derive_parities(cl, w, s)
    if u: return 'unsat', len(rows)
    b, c = gauss_gf2(rows, s); return ('unsat' if c else 'closed'), len(rows)


CONFIGS = [('resolution W=3', lambda c: res_bounded(c, 3)),
           ('affine W=2 S=3', lambda c: affine_bounded(c, 2, 3)), ('affine W=3 S=3', lambda c: affine_bounded(c, 3, 3)),
           ('window parity w=4', lambda c: window_parity(c, 4))]
FAMS = [('tseitin', tseitin, [8, 10, 12, 14, 16]), ('bit_php', bit_php, [2]),
        ('random_3cnf', random_3cnf_unsat, [10, 14, 18, 22, 26])]
rows = []
for fname, gen, sizes in FAMS:
    for n in sizes:
        inst = gen(n, 0); cl = inst['clauses']
        for cname, fn in CONFIGS:
            res, derived, sec = run(lambda: fn(cl))
            rows.append(dict(family=fname, size=n, vars=inst['nvars'], clauses=len(cl), config=cname, result=res, derived=derived, seconds=sec))
            json.dump(rows, open('ablation_results.json', 'w'), indent=1)
            print(f"{fname:12s} {n:3d} ({inst['nvars']:3d} vars) {cname:18s} {res:8s} derived={derived} {sec}s", flush=True)
json.dump(rows, open('ablation_results.json', 'w'), indent=1)
