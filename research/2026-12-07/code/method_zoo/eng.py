import ctypes, os, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
lib = ctypes.CDLL(os.path.join(HERE, "engine.so"))
ll = ctypes.c_longlong
lib.solve.argtypes = [ctypes.c_int, ctypes.POINTER(ll), ll, ctypes.c_int, ctypes.c_int, ctypes.c_double,
                      ctypes.c_int, ctypes.c_int, ctypes.c_int, ll, ctypes.POINTER(ll), ctypes.POINTER(ctypes.c_int)]
lib.solve.restype = ctypes.c_int
lib.set_weights.argtypes=[ctypes.POINTER(ctypes.c_double)]
def set_weights(w): lib.set_weights((ctypes.c_double*6)(*w))

ORDERS = ["desc", "asc", "given", "closest", "largestfit"]

def solve(a, t, order=0, branch=0, ratio=1.0, memo=0, modprune=0, lookahead=0, cap=10**8):
    n = len(a)
    arr = (ll * n)(*a); nodes = ll(0); pick = (ctypes.c_int * n)()
    r = lib.solve(n, arr, t, order, branch, ratio, memo, modprune, lookahead, cap, ctypes.byref(nodes), pick)
    w = [i for i in range(n) if pick[i]] if r == 1 else None
    if r == 1:
        assert sum(a[i] for i in w) == t, "bad witness"
    return r, nodes.value, w

def strat_kwargs(g):
    return dict(order=g[0], branch=g[1], ratio=g[2], memo=g[3], modprune=g[4], lookahead=g[5])

def rand_instance(n, bits, rng, tau=0.5, planted=False):
    hi = 1 << bits
    a = [rng.randrange(1, hi) for _ in range(n)]
    if planted:
        idx = rng.sample(range(n), max(1, int(round(tau * n))))
        t = sum(a[i] for i in idx)
    else:
        t = int(tau * sum(a))
    return a, t
