"""Clean ablation (ChatGPT round 3, item C): ordinary resolution vs affine resolution vs
affine + Gaussian substitution vs affine + substitution + alternative resolvents.
Same instances, same width W=3, same derived-clause budget, 60 s cap per run."""
import json, signal, time
from affine import resolution_saturate, saturate_v3, saturate_subst
from sat_families import tseitin, bit_php, random_3cnf_unsat
CAP = 60; BUD = 30000
class TO(Exception): pass
def _a(*_): raise TO
signal.signal(signal.SIGALRM, _a)
def run(fn):
    signal.alarm(CAP); t0 = time.perf_counter(); st = {}
    try: res = fn(st)
    except TO: res = 'TIMEOUT'
    finally: signal.alarm(0)
    return res, st, round(time.perf_counter() - t0, 2)
CONFIGS = [('resolution', lambda c, st: resolution_saturate(c, 3, BUD, stats=st)),
           ('affine', lambda c, st: saturate_v3(c, W=3, max_clauses=BUD, stats=st)),
           ('affine+subst', lambda c, st: saturate_subst(c, 3, BUD, stats=st)),
           ('affine+subst+alt', lambda c, st: saturate_subst(c, 3, BUD, alt=True, stats=st))]
FAMS = [('tseitin', tseitin, [10, 20, 40]), ('bit_php', bit_php, [2, 3]),
        ('random_3cnf', random_3cnf_unsat, [10, 15, 20, 25, 30])]
rows = []
for fname, gen, sizes in FAMS:
    for n in sizes:
        inst = gen(n, 0)
        for cname, fn in CONFIGS:
            res, st, s = run(lambda st: fn(inst['clauses'], st))
            rows.append(dict(family=fname, size=n, vars=inst['nvars'], config=cname, result=res, seconds=s,
                             derived=st.get('derived'), pair_checks=st.get('pair_checks'), facts=st.get('facts'),
                             substitution_passes=st.get('substitutions'), satisfied_removed=st.get('satisfied_removed')))
            json.dump(rows, open('ablation3_results.json', 'w'), indent=1)
            print(f"{fname:11s} {n:3d} {cname:17s} {res:8s} derived={st.get('derived')} pairs={st.get('pair_checks')} facts={st.get('facts')} {s}s", flush=True)
