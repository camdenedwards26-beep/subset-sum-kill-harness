"""Exact subset-sum baselines with witness verification.

All solvers return ('yes', witness_indices) or ('no', None).
A 'yes' is always re-checked by verify(); a 'no' from mitm() is exhaustive.
"""
import numpy as np


def verify(a, t, idx):
    """Witness check: distinct integer indices with 0 <= i < len(a), summing exactly to t.
    (Round-1 review G1: negative indices used to be accepted.)"""
    if idx is None:
        return False
    idx = list(idx)
    if not all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(a) for i in idx):
        return False
    return len(set(idx)) == len(idx) and sum(a[i] for i in idx) == t


def half_sums(vals):
    """All 2^k subset sums; index bit j of position m <=> vals[j] included."""
    s = np.zeros(1, dtype=np.int64)
    for v in vals:
        s = np.concatenate([s, s + np.int64(v)])
    return s


def mitm(a, t):
    """Horowitz–Sahni meet-in-the-middle: O*(2^(n/2)) time and space.
    Requires sum(a) < 2^62 so int64 is exact."""
    assert sum(a) < (1 << 62)
    n = len(a)
    if t < 0 or t > sum(a):
        return 'no', None
    h = n // 2
    L, R = a[:h], a[h:]
    sl = half_sums(L)
    sr = half_sums(R)
    order = np.argsort(sr, kind='stable')
    srs = sr[order]
    need = np.int64(t) - sl
    pos = np.searchsorted(srs, need)
    pos_c = np.minimum(pos, len(srs) - 1)
    hit = np.nonzero(srs[pos_c] == need)[0]
    if len(hit) == 0:
        return 'no', None
    i = int(hit[0]); j = int(order[pos_c[i]])
    idx = [k for k in range(h) if (i >> k) & 1] + [h + k for k in range(n - h) if (j >> k) & 1]
    assert verify(a, t, idx)
    return 'yes', idx


def count_solutions(a, t):
    """Exact number of solutions via MITM (used for 'unique solution' checks)."""
    n = len(a); h = n // 2
    sl = half_sums(a[:h]); sr = np.sort(half_sums(a[h:]))
    need = np.int64(t) - sl
    return int((np.searchsorted(sr, need, 'right') - np.searchsorted(sr, need, 'left')).sum())
