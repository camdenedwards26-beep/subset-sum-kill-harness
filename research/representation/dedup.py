"""dedup_mitm: exact meet-in-the-middle over DISTINCT subset totals.

Algorithm (Task 0):
  1. If t < 0 or t > S: NO. If 2t > S, solve for S - t and complement the witness
     (x solves t  <=>  1 - x solves S - t: exact).
  2. Sort the numbers; the low half is the floor(n/2) smallest, the high half the rest.
  3. For each half build the SET of distinct subset totals, one witness mask per
     total, adding items one at a time. Two sound prunes:
       - drop totals > t (all numbers are >= 0, so totals only grow);
       - drop totals x with x + (rest of this half) + (sum of other half) < t
         (no completion can reach t).
  4. Match: t - x in high-half totals for some low-half total x.

Exactness: a subset with total t restricted to each half gives a low total x and a
high total t - x; neither is pruned (both <= t, and each can still be completed),
and the totals SET contains every reachable unpruned total (dedup only merges equal
totals; any witness mask for that total is equally valid). So YES iff a match
exists, and every YES carries a mask that is re-checked exactly. NO is a proof.

Work is O(D_low + D_high) set operations per item, where D is the number of
distinct totals, which is at most 2^(n/2) but can be far smaller on structured
inputs (small, repeated or arithmetic-progression numbers).
"""
import numpy as np

INT64_SAFE = 1 << 62


def _half_np(vals, t, rest_after, other_sum, stats):
    """numpy path (all totals < 2^62). Returns (sorted unique totals, masks)."""
    s = np.zeros(1, np.int64); m = np.zeros(1, np.int64)
    peak = 1
    for j, v in enumerate(vals):
        s2 = s + np.int64(v); m2 = m | np.int64(1 << j)
        keep = s2 <= t
        s = np.concatenate([s, s2[keep]]); m = np.concatenate([m, m2[keep]])
        s, first = np.unique(s, return_index=True)      # first occurrence: keeps a valid mask
        m = m[first]
        low = t - rest_after[j] - other_sum               # lower-bound prune (sound)
        if low > 0:
            k = np.searchsorted(s, low, 'left'); s = s[k:]; m = m[k:]
        peak = max(peak, len(s))
    stats.append(dict(kept=int(len(s)), peak=int(peak)))
    return s, m


def _half_py(vals, t, rest_after, other_sum, stats):
    """Exact big-integer path (dict total -> mask)."""
    d = {0: 0}; peak = 1
    for j, v in enumerate(vals):
        bit = 1 << j
        add = {x + v: mk | bit for x, mk in d.items() if x + v <= t and x + v not in d}
        d.update(add)
        low = t - rest_after[j] - other_sum
        if low > 0:
            d = {x: mk for x, mk in d.items() if x >= low}
        peak = max(peak, len(d))
    stats.append(dict(kept=len(d), peak=peak))
    return d


def dedup_mitm(a, t, stats=None):
    """Exact Subset Sum on non-negative integers. Returns ('yes', sorted indices) or ('no', None).
    stats (dict, optional) receives per-half distinct-total counts and the path used."""
    st = stats if stats is not None else {}
    a = list(a); n = len(a)
    if any(v < 0 for v in a):
        raise ValueError('dedup_mitm needs non-negative numbers')
    S = sum(a)
    st.update(n=n, halves=[], complemented=False)
    if t < 0 or t > S:
        st['path'] = 'range'; return 'no', None
    comp = 2 * t > S
    tt = S - t if comp else t
    st['complemented'] = comp
    order = sorted(range(n), key=lambda i: a[i])
    lo_idx, hi_idx = order[:n // 2], order[n // 2:]
    lo = [a[i] for i in lo_idx]; hi = [a[i] for i in hi_idx]
    sl, sh = sum(lo), sum(hi)

    def rest(vals):                                   # sum of vals[j+1:]
        out = []; r = sum(vals)
        for v in vals:
            r -= v; out.append(r)
        return out
    use_np = sum(a) < INT64_SAFE and max(len(lo), len(hi)) <= 62
    st['path'] = 'int64' if use_np else 'bigint'
    found = None
    if use_np:
        s1, m1 = _half_np(lo, tt, rest(lo), sh, st['halves'])
        s2, m2 = _half_np(hi, tt, rest(hi), sl, st['halves'])
        need = np.int64(tt) - s1
        if len(s1) == 0 or len(s2) == 0:
            need = need[:0]; s2 = np.zeros(1, np.int64) - 1
        pos = np.minimum(np.searchsorted(s2, need), len(s2) - 1)
        hit = np.nonzero(s2[pos] == need)[0]
        if len(hit):
            i = int(hit[0]); found = (int(m1[i]), int(m2[pos[i]]))
    else:
        d1 = _half_py(lo, tt, rest(lo), sh, st['halves'])
        d2 = _half_py(hi, tt, rest(hi), sl, st['halves'])
        if len(d1) > len(d2):
            for x, mk in d2.items():
                if tt - x in d1:
                    found = (d1[tt - x], mk); break
        else:
            for x, mk in d1.items():
                if tt - x in d2:
                    found = (mk, d2[tt - x]); break
    if found is None:
        return 'no', None
    mlo, mhi = found
    idx = [lo_idx[j] for j in range(len(lo)) if mlo >> j & 1] + [hi_idx[j] for j in range(len(hi)) if mhi >> j & 1]
    if comp:
        idx = sorted(set(range(n)) - set(idx))
    idx = sorted(idx)
    assert sum(a[i] for i in idx) == t, 'dedup_mitm produced an unverified witness'
    return 'yes', idx
