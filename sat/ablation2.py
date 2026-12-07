"""Ablation v2: does conditional-parity reasoning (affine resolution, narrowest-first, GF(2)
facts) help on the hard families, compared with plain bounded resolution?"""
import json, signal, time
from affine import saturate, saturate_v3
from sat_families import tseitin, bit_php, random_3cnf_unsat
CAP = 60; BUDGET = 30000
class TO(Exception): pass
def _a(*_): raise TO
signal.signal(signal.SIGALRM, _a)
def run(fn):
    signal.alarm(CAP); t0 = time.perf_counter(); st = {}
    try: res = fn(st)
    except TO: res = 'TIMEOUT'
    finally: signal.alarm(0)
    return res, st.get('derived'), round(time.perf_counter() - t0, 2)
CONFIGS = [('resolution W=3', lambda c, st: saturate(c, W=3, S=1, max_clauses=BUDGET, stats=st)),
           ('affine W=3', lambda c, st: saturate_v3(c, W=3, max_clauses=BUDGET, stats=st)),
           ('affine W=4', lambda c, st: saturate_v3(c, W=4, max_clauses=BUDGET, stats=st))]
FAMS = [('tseitin', tseitin, [10, 20, 40]), ('bit_php', bit_php, [2, 3]), ('random_3cnf', random_3cnf_unsat, [10, 15, 20, 25, 30, 40])]
rows = []
for fname, gen, sizes in FAMS:
    for n in sizes:
        inst = gen(n, 0)
        for cname, fn in CONFIGS:
            res, d, s = run(lambda st: fn(inst['clauses'], st))
            rows.append(dict(family=fname, size=n, vars=inst['nvars'], clauses=len(inst['clauses']), config=cname, result=res, derived=d, seconds=s))
            json.dump(rows, open('ablation2_results.json', 'w'), indent=1)
            print(f"{fname:12s} {n:3d} ({inst['nvars']:3d} vars, {len(inst['clauses']):5d} cl) {cname:15s} {res:8s} derived={d} {s}s", flush=True)
