import multiprocessing as mp, time, random, sys, traceback
sys.path.insert(0, __import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..','..','..')))
from exact import verify

def _child(q, fname, kind, a, t, seed):
    import methods
    f = (methods.EXACT if kind == 'exact' else methods.HEUR)[fname]
    try:
        t0 = time.perf_counter(); d, w = f(a, t, random.Random(seed)); dt = time.perf_counter() - t0
        if d == 'yes': w = [int(i) for i in w]
        q.put((d, w, dt, None))
    except Exception as e:
        q.put(('error', None, 0, traceback.format_exc()[-400:]))

def run(fname, kind, a, t, seed=0, timeout=10.0):
    ctx = mp.get_context('fork'); q = ctx.Queue()
    p = ctx.Process(target=_child, args=(q, fname, kind, a, t, seed)); p.start()
    t0 = time.perf_counter()
    try:
        d, w, dt, err = q.get(timeout=timeout)
    except Exception:
        p.kill(); p.join(); return dict(dec='timeout', secs=timeout)
    p.join(1)
    if d == 'yes' and not verify(a, t, w): return dict(dec='BAD_WITNESS', secs=dt)
    return dict(dec=d, secs=dt, err=err)
