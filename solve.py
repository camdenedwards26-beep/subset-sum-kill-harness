"""Combined Subset Sum solver: the useful pieces of the project in one pipeline.

  1. prepass      sound reductions (range, complement, forced in/out, gcd,
                  cardinality window, modular reachability)        -> may decide
  2. bitset DP    exact, when the residual target is small (pseudo-polynomial)
  3. MITM         exact (certifies YES and NO) when the residual n is small
  4. representation search (HGJ-style), over the weights allowed by the
                  cardinality window, closest to n/2 first          -> YES only
  5. modular Schroeppel–Shamir (n <= SS_MAX_N): exact, certifies YES and NO,
                  2^(n/2) time but only ~2^(n/4) memory
  Otherwise the answer is UNKNOWN. Never NO without proof.
Every YES is checked against the original instance before it is returned.
"""
import time
import numpy as np
from prepass import prepass
from exact import mitm, verify
from rep import rep_search
from ss import ss_mod

DP_MAX_T = 1 << 26
MITM_MAX_N = 44
SS_MAX_N = 64        # exact low-memory stage; n=64 takes ~10+ min on 2 cores


def dp_witness(vals, t):
    reach = 1; hist = [1]
    for v in vals:
        reach |= reach << v; reach &= (1 << (t + 1)) - 1; hist.append(reach)
    if not (reach >> t) & 1:
        return None
    out = []
    for i in range(len(vals) - 1, -1, -1):
        if not (hist[i] >> t) & 1:
            out.append(i); t -= vals[i]
    return out


def solve(a, t, seed=0, rep_iters=30, weights_budget=None, max_base=12_000_000, exact_fallback=True):
    t0 = time.perf_counter(); info = {}
    dec, items, rt, lift = prepass(a, t, stats=info)
    info['residual_n'] = len(items)

    def done(d, w, how):
        if d == 'yes':
            assert verify(a, t, w), 'unverified witness'
        info.update(decision=d, method=how, seconds=time.perf_counter() - t0)
        return d, w, info
    if dec == 'no':
        return done('no', None, 'prepass')
    if dec == 'yes':
        return done('yes', lift(), 'prepass')
    vals = [v for _, v in items]; ids = [i for i, _ in items]
    if rt <= DP_MAX_T:
        w = dp_witness(vals, rt)
        return done('no', None, 'dp') if w is None else done('yes', lift([ids[k] for k in w]), 'dp')
    if len(vals) <= MITM_MAX_N and sum(vals) < (1 << 62):
        d, w = mitm(vals, rt)
        return done('no', None, 'mitm') if d == 'no' else done('yes', lift([ids[k] for k in w]), 'mitm')
    lo, hi = info['k_range']; n = len(vals)
    ks = sorted(range(lo, hi + 1), key=lambda k: abs(k - n / 2))
    if weights_budget:
        ks = ks[:weights_budget]
    rng = np.random.default_rng(seed); tried = []
    for k in ks:
        try:
            w = rep_search(vals, rt, k, rng, iters=rep_iters, max_base=max_base)
        except MemoryError:
            continue
        tried.append(k)
        if w is not None:
            info['weight'] = k
            return done('yes', lift([ids[j] for j in w]), 'representation')
    info['weights_tried'] = tried
    if exact_fallback and n <= SS_MAX_N:
        d, w = ss_mod(vals, rt)
        return done('no', None, 'schroeppel-shamir') if d == 'no' else done('yes', lift([ids[k] for k in w]), 'schroeppel-shamir')
    return done('unknown', None, 'representation-exhausted')
