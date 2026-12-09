"""Shared helpers: instance generators, entropy, measured runs, JSON records.

Every benchmark run goes through run_measured(), which forks a child process,
applies a wall-time and address-space limit, and reads the child's own peak
resident memory (ru_maxrss from os.wait4) -- so the number is per run, not a
running maximum. The child inherits the parent interpreter, so peak memory
includes a baseline of roughly the parent's RSS (recorded as 'baseline_kb').
"""
import json, os, pickle, random, resource, signal, sys, time
from math import comb, log2

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(HERE, 'results')
CHARTS = os.path.join(HERE, 'charts')
if REPO not in sys.path:
    sys.path.insert(0, REPO)


def H(x):
    """Binary entropy in bits."""
    if x <= 0 or x >= 1:
        return 0.0
    return -x * log2(x) - (1 - x) * log2(1 - x)


def verify(a, t, idx):
    """Exact witness check with Python integers (distinct, in range, sums to t)."""
    if idx is None:
        return False
    idx = list(idx)
    if not all(isinstance(i, int) and 0 <= i < len(a) for i in idx):
        return False
    return len(set(idx)) == len(idx) and sum(a[i] for i in idx) == t


def planted(n, bits, w, seed):
    """Random instance with numbers in [1, 2^bits) and a planted solution of weight w.
    Returns (a, t, planted_indices)."""
    rnd = random.Random(seed)
    a = [rnd.randrange(1, 1 << bits) for _ in range(n)]
    sol = sorted(rnd.sample(range(n), w))
    return a, sum(a[i] for i in sol), sol


def baseline_kb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def run_measured(fn, args=(), kwargs=None, timeout=600, mem_bytes=None):
    """Run fn(*args) in a forked child. Returns dict(status, value, seconds, peak_kb).
    status: 'ok' | 'timeout' | 'memory' | 'error'."""
    kwargs = kwargs or {}
    r, w = os.pipe()
    t0 = time.perf_counter()
    pid = os.fork()
    if pid == 0:                                    # child
        os.close(r)
        try:
            if mem_bytes:
                resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
            signal.alarm(int(timeout) + 1)
            try:
                out = ('ok', fn(*args, **kwargs))
            except MemoryError:
                out = ('memory', None)
            except Exception as e:                  # recorded, never counted as an answer
                out = ('error', repr(e))
            data = pickle.dumps(out)
            with os.fdopen(w, 'wb') as f:
                f.write(data)
        finally:
            os._exit(0)
    os.close(w)
    with os.fdopen(r, 'rb') as f:
        data = f.read()
    _, status, ru = os.wait4(pid, 0)
    secs = time.perf_counter() - t0
    if data:
        st, val = pickle.loads(data)
    elif os.WIFSIGNALED(status) and os.WTERMSIG(status) == signal.SIGALRM:
        st, val = 'timeout', None
    else:
        st, val = 'error', f'child status {status}'
    return dict(status=st, value=val, seconds=secs, peak_kb=ru.ru_maxrss)


def save_json(name, obj):
    os.makedirs(RESULTS, exist_ok=True)
    p = os.path.join(RESULTS, name)
    with open(p, 'w') as f:
        json.dump(obj, f, indent=1, default=str)
    return p


def load_json(name):
    with open(os.path.join(RESULTS, name)) as f:
        return json.load(f)
