"""Python driver for the C representation engine (rep3.c).

rep_solve(a, t, w0, cfg) -> dict(result='YES'|'NOT FOUND', witness, iters, seconds, peak_kb, per_iter)
Every YES witness is re-checked here with Python big integers; a failure is
always 'NOT FOUND' (never 'NO').
"""
import os, subprocess, time
from common import HERE, verify
import params

BIN = os.path.join(HERE, 'rep3')
SRC = os.path.join(HERE, 'rep3.c')


def build_binary():
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(SRC):
        subprocess.check_call(['gcc', '-O3', '-march=native', '-o', BIN, SRC])


def config(n, w0, ms, slack=0, ks=None):
    """Tree parameters from params.evaluate; ks overrides the moduli."""
    e = params.evaluate(n, w0, tuple(ms), slack)
    if e is None:
        raise ValueError('infeasible tree')
    if ks is not None:
        e['ks'] = list(ks)
    return e


def engine_input(a, t, e, seed, iters, time_limit, max_list, first_iter=0):
    D = e['D']; lines = [str(len(a)), ' '.join(map(str, a)), str(t), str(D)]
    lines += ['%d %d' % pm for pm in e['nodes']]
    for l in e['leaves']:
        lines.append('%d %d %d %d' % (l['pL'], l['mL'], l['pR'], l['mR']))
    lines.append(' '.join(map(str, e['ks'])))
    lines.append('%d %d %g %d %d' % (seed, iters, time_limit, max_list, first_iter))
    return '\n'.join(lines) + '\n'


def parse_iter(line):
    parts = line.split()
    d = dict(it=int(parts[1]), status=parts[2], seconds=float(parts[3]))
    for kv in parts[4:]:
        k, v = kv.split('='); d[k] = int(v)
    return d


def rep_solve(a, t, w0, e, seed=0, iters=50, time_limit=600, max_list=1 << 26, first_iter=0):
    build_binary()
    assert len(a) <= 128 and max(a) < (1 << 126)
    inp = engine_input(a, t, e, seed, iters, time_limit, max_list, first_iter)
    t0 = time.perf_counter()
    p = subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p.stdin.write(inp); p.stdin.close()
    out = p.stdout.read(); p.stdout.close()
    _, status, ru = os.wait4(p.pid, 0)          # this child's own peak RSS (KB)
    p.returncode = 0; peak = ru.ru_maxrss
    if status != 0:
        raise RuntimeError(f'engine exited with status {status}')
    secs = time.perf_counter() - t0
    per_iter = [parse_iter(l) for l in out.splitlines() if l.startswith('ITER')]
    res = dict(result='NOT FOUND', witness=None, iters=len(per_iter), seconds=secs, peak_kb=peak, per_iter=per_iter)
    for l in out.splitlines():
        if l.startswith('FOUND'):
            idx = sorted(int(x) for x in l.split()[2:])
            if not verify(a, t, idx):
                raise AssertionError('engine witness failed exact check')
            res.update(result='YES', witness=idx)
    return res
