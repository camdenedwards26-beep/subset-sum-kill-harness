"""Task 3: turn misses into a quantified miss probability.

A single representation run (one random permutation + residues) on a planted
density-1 instance succeeds with some probability q. If reruns are independent and
q is at least q_lo, then r failed reruns happen with probability at most (1 - q_lo)^r.

THIS IS NOT A PROOF OF NO. The bound only holds for instances drawn from the
measured distribution (random density-1, solution weight n/2, same n and config);
an adversarial or structured YES instance may have q far below q_lo. Only an exact
solver (ss.py / exact.py / dedup_mitm) proves NO.
"""
import math
import bcj


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def lower_bound(successes, trials, conf=0.95):
    """One-sided Clopper-Pearson lower confidence bound for a success probability."""
    if successes == 0:
        return 0.0
    lo, hi = 0.0, successes / trials
    for _ in range(60):                     # find q with P(X >= successes | q) = 1 - conf
        mid = (lo + hi) / 2
        if 1 - binom_cdf(successes - 1, trials, mid) < 1 - conf:
            lo = mid
        else:
            hi = mid
    return lo


def reruns_needed(q_lo, target=1e-6):
    return math.ceil(math.log(target) / math.log(1 - q_lo))


def confident_search(a, t, w0, cfg, q_lo, target=1e-6, seed=0, time_limit=3600):
    """Run up to reruns_needed(q_lo) independent reruns. Returns
    ('YES', witness) or ('NOT FOUND', p, message) -- never 'NO'."""
    r = reruns_needed(q_lo, target)
    res = bcj.rep_solve(a, t, w0, cfg, seed=seed, iters=r, time_limit=time_limit)
    if res['result'] == 'YES':
        return ('YES', res['witness'], res['iters'])
    done = res['iters']
    p = (1 - q_lo) ** done
    return ('NOT FOUND', p,
            f'NOT FOUND after {done} independent reruns, miss probability < {p:.2e} '
            f'(95% confidence on the measured per-run rate; '
            f'valid only for random density-1 planted instances like the measured ones; '
            f'this is not a proof of NO -- only ss.py proves NO)')
