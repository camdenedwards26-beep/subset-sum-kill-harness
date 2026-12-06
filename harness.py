"""Subset-sum candidate-killing harness (v2, after ChatGPT harness review round 1).

Kills a candidate "fast" algorithm in one of two ways:
  1. CORRECTNESS KILL (decisive): a certified instance where it answers wrong,
     or a YES witness that does not verify. The record contains the instance.
  2. GROWTH EVIDENCE (descriptive only): local exponents of the candidate's work
     against input bit length. Labels describe what was SEEN ("rising local
     exponent" / "flat local exponent"); they are not complexity classes.
     Finite data cannot show a polynomial or exponential bound (review KH1/KH2).

Every candidate call runs in a separate process with a wall-time limit and an
address-space (memory) limit. This is resource control, NOT a security sandbox:
run untrusted candidates only on a disposable machine. Crashes, timeouts, memory-outs and step-budget
stops are recorded, never counted as wrong answers, and never fitted.

Usage:
  python harness.py --candidate local_consistency
  python harness.py --all
  python harness.py --all --holdout        # adds fresh random seeds (recorded in the output)
"""
import argparse, json, math, multiprocessing as mp, os, platform, resource, secrets, time
from families import FAMILIES
from candidates import CANDIDATES, Steps, StepLimit
from exact import verify

WALL_LIMIT = 20.0            # seconds per candidate call
MEM_LIMIT = 2 << 30          # bytes of address space per candidate call
STEP_BUDGET = 2 * 10**8
MIN_COMPLETED = 30           # below this, a non-refuted candidate is INSUFFICIENT COMPLETED TESTS

CORRECTNESS_PLAN = [  # (family, sizes, seeds)
    ('hard_planted', [8, 12, 16, 20, 24, 28, 32], range(6)),
    ('hard_no', [8, 12, 16, 20, 24, 28, 32], range(6)),
    ('hard_central', [8, 12, 16, 20, 24, 28, 32], range(6)),
    ('low_density_no', [8, 12, 16, 20, 24], range(6)),
    ('bit_growth', [8, 16, 24, 32], range(4)),
    ('cardinality_mod_trap', [8, 12, 16, 20], range(1)),
    ('parity_quotient_trap', [8, 12, 16, 20, 40], range(1)),
]
GROWTH_PLAN = [  # (family, sizes, seeds, x-axis)
    ('hard_planted', [12, 16, 20, 24, 28, 32, 36, 40], range(4), 'n'),
    ('bit_growth', [8, 12, 16, 20, 24, 28, 32], range(4), 'bits'),
]


def input_bits(inst):
    return sum(max(1, v.bit_length()) for v in inst['a']) + max(1, inst['t'].bit_length())


def _child(name, a, t, budget, conn):
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except (ValueError, OSError):
        pass
    st = Steps(budget); t0 = time.perf_counter()
    try:
        d, w = CANDIDATES[name](list(a), t, st)
        conn.send(dict(answer=d, witness=w, steps=st.n, seconds=time.perf_counter() - t0))
    except StepLimit:
        conn.send(dict(answer='STEP_LIMIT', steps=st.n, seconds=time.perf_counter() - t0))
    except MemoryError:
        conn.send(dict(answer='MEMORY_LIMIT', steps=st.n, seconds=time.perf_counter() - t0))
    except Exception as e:  # review audit 4: a crash is a result, not the end of the run
        conn.send(dict(answer='EXECUTION_ERROR', error=f'{type(e).__name__}: {e}'[:300], steps=st.n,
                       seconds=time.perf_counter() - t0))
    conn.close()


def run_one(name, inst, budget=STEP_BUDGET):
    ctx = mp.get_context('fork'); parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_child, args=(name, inst['a'], inst['t'], budget, child)); t0 = time.perf_counter()
    p.start(); child.close()
    if parent.poll(WALL_LIMIT):
        try:
            r = parent.recv()
        except EOFError:
            r = dict(answer='EXECUTION_ERROR', error='child exited without a result (likely killed)', steps=0)
    else:
        p.kill(); r = dict(answer='TIME_LIMIT', steps=0)
    p.join(); r.setdefault('seconds', time.perf_counter() - t0)
    return r


CENSORED = ('STEP_LIMIT', 'TIME_LIMIT', 'MEMORY_LIMIT')


def correctness(name, seeds_extra=(), max_kills=3):
    c = dict(attempted=0, completed=0, correct=0, incorrect=0, censored=0, errors=0,
             witness_verified=0, reference_certified=0)
    kills, censored, errors = [], [], []
    plan = [(f, sz, list(sd) + list(seeds_extra)) for f, sz, sd in CORRECTNESS_PLAN]
    for fam, sizes, seeds in plan:
        for n in sizes:
            for s in seeds:
                inst = FAMILIES[fam](n, s); c['attempted'] += 1
                r = run_one(name, inst)
                if r['answer'] in CENSORED:
                    c['censored'] += 1; censored.append((fam, n, s, r['answer'])); continue
                if r['answer'] == 'EXECUTION_ERROR' or r['answer'] not in ('yes', 'no'):
                    c['errors'] += 1; errors.append((fam, n, s, r.get('error', repr(r['answer'])))); continue
                c['completed'] += 1
                bad = None
                w = r.get('witness')
                if w is not None and not (isinstance(w, (list, tuple)) and all(isinstance(i, int) and not isinstance(i, bool) for i in w)):
                    bad = f'malformed witness {type(w).__name__}'      # review KH6: checked here, never crashes the harness
                    r['witness'] = None; c['malformed'] = c.get('malformed', 0) + 1
                if bad:
                    pass
                elif r['answer'] != inst['truth']:
                    bad = f"answered {r['answer'].upper()}, truth is {inst['truth'].upper()}"
                elif r['answer'] == 'yes' and r['witness'] is not None:
                    if verify(inst['a'], inst['t'], r['witness']): c['witness_verified'] += 1
                    else: bad = 'YES with an invalid witness'
                elif r['answer'] == 'yes':
                    c['reference_certified'] += 1   # review audit 6: decision-only YES, certified by reference
                if bad:
                    c['incorrect'] += 1
                    kills.append(dict(family=fam, size=n, seed=s, problem=bad, a=inst['a'], t=inst['t'],
                                      truth=inst['truth'], truth_witness=inst['witness']))
                    if len(kills) >= max_kills:
                        return kills, c, censored, errors
                    break
                c['correct'] += 1
    return kills, c, censored, errors


def growth(name, time_cap=20.0, seeds_extra=()):
    out = {}
    for fam, sizes, seeds, axis in GROWTH_PLAN:
        seeds = list(seeds) + list(seeds_extra)
        rows, cens = [], []
        for n in sizes:
            rs = [dict(run_one(name, inst), L=input_bits(inst)) for inst in (FAMILIES[fam](n, s) for s in seeds)]
            done = [r for r in rs if r['answer'] in ('yes', 'no')]
            if len(done) < len(rs):      # review audit 3: censored observations are reported, not fitted
                cens.append(dict(x=n, censored=len(rs) - len(done), reasons=sorted({r['answer'] for r in rs if r not in done})))
            if done:
                rows.append(dict(x=n, L=round(sum(r['L'] for r in done) / len(done)),
                                 steps=round(sum(r['steps'] for r in done) / len(done)),
                                 seconds=round(sum(r['seconds'] for r in done) / len(done), 4), completed=len(done)))
            if len(done) < len(rs) or (done and rows[-1]['seconds'] > time_cap):
                break
        out[fam] = dict(axis=axis, rows=rows, censored=cens, verdict=fit(rows))
    return out


def fit(rows):
    """Local exponents d log(work) / d log(input bits) between successive sizes.
    Descriptive labels only (review KH1/KH2): a polynomial with a late crossover can
    show a rising exponent, and a late-onset exponential can look flat."""
    key = 'steps' if rows and all(r['steps'] > 0 for r in rows) else 'seconds'
    pts = [(r['L'], r[key]) for r in rows if r[key] > 0]
    if len(pts) < 3:
        return dict(metric=key, local_exponents=[], summary='too few completed points')
    ex = [round(math.log(y2 / y1) / math.log(x2 / x1), 2) for (x1, y1), (x2, y2) in zip(pts, pts[1:]) if x2 > x1 and y1 > 0]
    rising = len(ex) >= 3 and all(b >= a - 0.25 for a, b in zip(ex, ex[1:])) and ex[-1] > ex[0] + 1.0
    if rising:
        s = f'RISING LOCAL EXPONENT {ex[0]} -> {ex[-1]} on the tested range'
    elif max(ex) - min(ex) <= 1.0:
        s = f'FLAT LOCAL EXPONENT about {sum(ex[-3:]) / len(ex[-3:]):.1f} on the tested range'
    else:
        s = f'IRREGULAR local exponents {ex}'
    return dict(metric=key, local_exponents=ex, summary=s + ' (descriptive; finite data does not determine complexity)')


COVERAGE_PASS = 0.9         # fraction of attempted instances that must complete (review KH5)


def status_of(kills, c):
    if kills:
        return 'REFUTED'
    if c['completed'] == 0 and c['censored'] > 0:
        return 'RESOURCE LIMIT'
    if c['completed'] == 0 and c['errors'] > 0:
        return 'EXECUTION ERROR'
    if c['completed'] < MIN_COMPLETED:
        return 'INSUFFICIENT COMPLETED TESTS'
    cov = c['completed'] / c['attempted']
    if c['errors'] > 0 and cov < COVERAGE_PASS:
        return f'INCOMPLETE: CRASHES ON {c["errors"]} OF {c["attempted"]} INSTANCES'
    if cov < COVERAGE_PASS:
        return f'PASSED COMPLETED TESTS, LOW COVERAGE ({c["completed"]}/{c["attempted"]})'
    return 'PASSED COMPLETED TESTS'


def record(name, kills, c, censored, errors, grow, holdout):
    cand = CANDIDATES[name]; claim = ' '.join((cand.__doc__ or '').split()); status = status_of(kills, c)
    rec = dict(candidate=name, claim=claim, status=status, counts=c, counterexamples=kills, censored=censored,
               errors=errors, growth=grow, holdout_seeds=list(holdout),
               limits=dict(wall_seconds=WALL_LIMIT, memory_bytes=MEM_LIMIT, step_budget=STEP_BUDGET),
               note='Steps are self-reported by the candidate and cannot establish complexity on their own (review audit 1).',
               env=dict(machine=platform.platform(), python=platform.python_version()),
               reproduce=f'python harness.py --candidate {name}' + (f" --seeds {','.join(map(str, holdout))}" if holdout else ''),
               caveats=['Growth rows average COMPLETED runs only; runs stopped by limits are listed under censored, so later rows can be biased toward easier instances (survivor bias).',
                        'Process isolation with time and memory limits is NOT a security sandbox: do not run untrusted candidate code outside a disposable machine.'])
    os.makedirs('records', exist_ok=True)
    json.dump(rec, open(f'records/{name}.json', 'w'), indent=1)
    md = [f'## Candidate: {name}', '', f'**Claimed:** {claim}', '', f'**Status:** {status}',
          f"Attempted {c['attempted']}, completed {c['completed']} (correct {c['correct']}, incorrect {c['incorrect']}), "
          f"stopped by limits {c['censored']}, errors {c['errors']}. YES answers: {c['witness_verified']} with verified witness, "
          f"{c['reference_certified']} decision-only (certified by the reference solver)."]
    if kills:
        k = min(kills, key=lambda x: (len(x['a']), x['t'].bit_length()))
        md += ['', f"**Refuted by:** family `{k['family']}`, n = {k['size']}, seed {k['seed']}: {k['problem']}.",
               f"Instance: a = {k['a']}, t = {k['t']}.",
               f"Certified truth: {k['truth'].upper()}" + (f" (witness indices {k['truth_witness']})" if k['truth_witness'] else ' (exact reference solver: no subset exists)') + '.']
    if censored:
        md += ['', f"**Stopped by resource limits** on {len(censored)} correctness instances (first: {censored[0][0]} n={censored[0][1]}, {censored[0][3]}). Not counted as wrong."]
    if errors:
        md += ['', f"**Execution errors** on {len(errors)} instances (first: {errors[0]})."]
    md += ['', '**Growth evidence** (average self-reported work on completed runs; descriptive only):']
    for fam, g in grow.items():
        md += [f"- `{fam}` (x = {g['axis']}): " + ', '.join(f"{r['x']}: {r[g['verdict']['metric']]}" for r in g['rows'])
               + f" ({g['verdict']['metric']}). {g['verdict']['summary']}."
               + (f" Censored at: {[(x['x'], x['reasons']) for x in g['censored']]}." if g['censored'] else '')]
    md += ['', f"**Reproduce:** `{rec['reproduce']}`" + (f" (holdout seeds {list(holdout)})" if holdout else '') + '.']
    open(f'records/{name}.md', 'w').write('\n'.join(md) + '\n')
    return rec


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--candidate'); ap.add_argument('--all', action='store_true')
    ap.add_argument('--holdout', action='store_true', help='add 2 fresh random seeds per cell (review audit 7)')
    ap.add_argument('--seeds', help='comma-separated extra seeds to replay a holdout run exactly')
    args = ap.parse_args()
    holdout = [secrets.randbelow(10**9) + 1000 for _ in range(2)] if args.holdout else []
    if args.seeds:
        holdout = [int(x) for x in args.seeds.split(',')]
    for name in (list(CANDIDATES) if args.all else [args.candidate]):
        t0 = time.perf_counter()
        kills, c, censored, errors = correctness(name, holdout)
        grow = growth(name, seeds_extra=holdout)
        rec = record(name, kills, c, censored, errors, grow, holdout)
        print(f"{name}: {rec['status']} | completed {c['completed']}/{c['attempted']}, censored {c['censored']}, errors {c['errors']} | " +
              '; '.join(f"{f}: {g['verdict']['summary'].split(' (')[0]}" for f, g in grow.items()) + f' [{time.perf_counter() - t0:.0f}s]', flush=True)


if __name__ == '__main__':
    main()
