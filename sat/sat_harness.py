"""SAT version of the candidate-killing harness. Reuses the subset-sum harness's
status rules and descriptive growth fit unchanged (imported), and its design:
per-call process isolation, wall and memory limits, censored runs never counted
as wrong and never fitted.

Kill types:
  CORRECTNESS: a wrong SAT/UNSAT answer against analytic or two-solver truth, or a
               SAT model that falsifies a clause.
  GROWTH (descriptive): local exponents of conflicts against the size parameter.

Usage: python sat_harness.py --all     (writes records/<candidate>.json/.md)
"""
import argparse, json, math, multiprocessing as mp, os, platform, resource, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from harness import fit, status_of                      # reused unchanged
from sat_families import FAMILIES
from sat_candidates import CANDIDATES, Steps, StepLimit

WALL_LIMIT = 60.0
MEM_LIMIT = 3 << 30
STEP_BUDGET = 2 * 10**7                                  # conflicts
CORRECTNESS_PLAN = [('tseitin', [10, 20, 30], range(3)), ('bit_php', [2, 3], range(1)),
                    ('random_3cnf', [20, 30, 40, 50], range(3)), ('random_3cnf_sat', [20, 40, 60], range(3))]
GROWTH_PLAN = [  # (family, sizes, seeds, axis)
    ('tseitin', [20, 30, 40, 50, 60, 70, 80, 100, 150, 200], range(3), 'vertices'),
    ('bit_php', [2, 3, 4, 5, 6], range(1), 'l (2^l+1 pigeons)'),
    ('random_3cnf', [50, 75, 100, 125, 150, 175, 200, 250, 300], range(3), 'variables'),
]


def _child(name, inst, budget, conn):
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except (ValueError, OSError):
        pass
    st = Steps(budget); t0 = time.perf_counter()
    try:
        d, m = CANDIDATES[name](inst, st)
        conn.send(dict(answer=d, model=m, steps=st.n, seconds=time.perf_counter() - t0,
                       peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024))
    except StepLimit:
        conn.send(dict(answer='STEP_LIMIT', steps=st.n, seconds=time.perf_counter() - t0))
    except MemoryError:
        conn.send(dict(answer='MEMORY_LIMIT', steps=st.n, seconds=time.perf_counter() - t0))
    except Exception as e:
        conn.send(dict(answer='EXECUTION_ERROR', error=f'{type(e).__name__}: {e}'[:300], steps=st.n, seconds=time.perf_counter() - t0))
    conn.close()


def run_one(name, inst, budget=STEP_BUDGET):
    ctx = mp.get_context('fork'); parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_child, args=(name, inst, budget, child)); t0 = time.perf_counter()
    p.start(); child.close()
    if parent.poll(WALL_LIMIT):
        try:
            r = parent.recv()
        except EOFError:
            r = dict(answer='EXECUTION_ERROR', error='child exited without a result', steps=0)
    else:
        p.kill(); r = dict(answer='TIME_LIMIT', steps=0)
    p.join(); r.setdefault('seconds', time.perf_counter() - t0)
    return r


CENSORED = ('STEP_LIMIT', 'TIME_LIMIT', 'MEMORY_LIMIT')
WORK_MEASURE = {
    'cdcl_resolution': 'actual conflicts (CaDiCaL counter)',
    'cdcl_parity': 'cumulative conflict BUDGETS charged by doubling restarts (2B-64 for final budget B); an upper bound on budgets, NOT a factor-2 estimate of conflicts performed; excludes Gauss-Jordan work',
    'cdcl_parity_native': 'cumulative conflict budgets charged by doubling restarts (see cdcl_parity)',
    'propagation_only': 'clause inspections',
    'semantic_parity': 'local assignment checks during extraction + Gaussian-elimination row operations + conflict budgets of the CDCL fallback',
}


def model_ok(inst, m):
    """A SAT witness must be a CONSISTENT (possibly partial) assignment: nonzero int literals
    over variables 1..nvars, never both v and -v (review SH1), satisfying every clause."""
    if m is None:
        return True                                      # decision-only SAT: certified by reference
    if not isinstance(m, (list, tuple)) or not all(isinstance(x, int) and not isinstance(x, bool) for x in m):
        return False
    s = set(m)
    if any(x == 0 or abs(x) > inst['nvars'] or -x in s for x in s):
        return False
    return all(any(l in s for l in c) for c in inst['clauses'])


def correctness(name, max_kills=3):
    c = dict(attempted=0, completed=0, correct=0, incorrect=0, censored=0, errors=0,
             witness_verified=0, reference_certified=0)
    kills, censored, errors = [], [], []
    for fam, sizes, seeds in CORRECTNESS_PLAN:
        for n in sizes:
            for s in seeds:
                inst = FAMILIES[fam](n, s); c['attempted'] += 1
                r = run_one(name, inst)
                if r['answer'] in CENSORED:
                    c['censored'] += 1; censored.append((fam, n, s, r['answer'])); continue
                if r['answer'] not in ('sat', 'unsat'):
                    c['errors'] += 1; errors.append((fam, n, s, r.get('error', repr(r['answer'])))); continue
                c['completed'] += 1; bad = None
                if r['answer'] != inst['truth']:
                    bad = f"answered {r['answer'].upper()}, truth is {inst['truth'].upper()} ({inst['source']})"
                elif r['answer'] == 'sat':
                    if not model_ok(inst, r.get('model')): bad = 'SAT with a model that falsifies a clause'
                    elif r.get('model') is not None: c['witness_verified'] += 1
                    else: c['reference_certified'] += 1
                if bad:
                    c['incorrect'] += 1
                    kills.append(dict(family=fam, size=n, seed=s, problem=bad, nvars=inst['nvars'],
                                      nclauses=len(inst['clauses']), clauses=inst['clauses'] if len(inst['clauses']) <= 400 else None))
                    if len(kills) >= max_kills:
                        return kills, c, censored, errors
                    break
                c['correct'] += 1
    return kills, c, censored, errors


def growth(name):
    out = {}
    for fam, sizes, seeds, axis in GROWTH_PLAN:
        rows, cens = [], []
        for n in sizes:
            rs = []
            for s in seeds:
                inst = FAMILIES[fam](n, s); r = run_one(name, inst)
                r['L'] = sum(len(c) for c in inst['clauses']); rs.append(r)
            done = [r for r in rs if r['answer'] in ('sat', 'unsat')]
            if len(done) < len(rs):
                cens.append(dict(x=n, censored=len(rs) - len(done), reasons=sorted({r['answer'] for r in rs if r not in done})))
            if done:
                rows.append(dict(x=n, L=round(sum(r['L'] for r in done) / len(done)),
                                 steps=round(sum(r['steps'] for r in done) / len(done)),
                                 seconds=round(sum(r['seconds'] for r in done) / len(done), 3),
                                 peak_rss_mb=max(r.get('peak_rss_mb', 0) for r in done), completed=len(done)))
            if len(done) < len(rs):
                break
        out[fam] = dict(axis=axis, rows=rows, censored=cens, verdict=fit(rows))
    return out


def record(name, kills, c, censored, errors, grow):
    claim = ' '.join((CANDIDATES[name].__doc__ or '').split()); status = status_of(kills, c)
    rec = dict(candidate=name, claim=claim, status=status, counts=c, counterexamples=kills, censored=censored,
               errors=errors, growth=grow, limits=dict(wall_seconds=WALL_LIMIT, memory_bytes=MEM_LIMIT, conflict_budget=STEP_BUDGET),
               work_measure=WORK_MEASURE.get(name, 'self-reported steps'),
               note='Work measures differ by candidate and are NOT comparable across candidates (review): see work_measure. Wall time and peak RSS are recorded separately. Growth is fitted against total formula size (literal count); labels are descriptive only.',
               env=dict(machine=platform.platform(), python=platform.python_version()),
               reproduce=f'python sat_harness.py --candidate {name}')
    os.makedirs('records', exist_ok=True); json.dump(rec, open(f'records/{name}.json', 'w'), indent=1)
    md = [f'## SAT candidate: {name}', '', f'**Claimed:** {claim}', '', f'**Status:** {status}',
          f"Attempted {c['attempted']}, completed {c['completed']} (correct {c['correct']}, incorrect {c['incorrect']}), stopped by limits {c['censored']}, errors {c['errors']}."]
    if kills:
        k = kills[0]
        md += ['', f"**Refuted by:** family `{k['family']}`, size {k['size']}, seed {k['seed']} ({k['nvars']} variables, {k['nclauses']} clauses): {k['problem']}."]
    md += ['', f"**Growth** (work measure: {WORK_MEASURE.get(name, 'self-reported steps')}; averages over completed runs; descriptive only):"]
    for fam, g in grow.items():
        md += [f"- `{fam}` (x = {g['axis']}): " + ', '.join(f"{r['x']}: {r['steps']:,}" for r in g['rows'])
               + f". {g['verdict']['summary']}." + (f" Stopped by limits at: {[(x['x'], x['reasons']) for x in g['censored']]}." if g['censored'] else '')]
    md += ['', f"**Reproduce:** `{rec['reproduce']}`."]
    open(f'records/{name}.md', 'w').write('\n'.join(md) + '\n')
    return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--candidate'); ap.add_argument('--all', action='store_true')
    args = ap.parse_args()
    for name in (list(CANDIDATES) if args.all else [args.candidate]):
        t0 = time.perf_counter(); kills, c, cen, err = correctness(name); grow = growth(name)
        rec = record(name, kills, c, cen, err, grow)
        print(f"{name}: {rec['status']} | " + '; '.join(f"{f}: {g['verdict']['summary'].split(' (')[0]}" +
              (f" [stopped at {g['censored'][0]['x']}]" if g['censored'] else '') for f, g in grow.items()) + f' [{time.perf_counter() - t0:.0f}s]', flush=True)


if __name__ == '__main__':
    main()
