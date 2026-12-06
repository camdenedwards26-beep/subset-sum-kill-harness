"""Representation-technique search for Subset Sum (two-level, HGJ-style).

Goal: find e in {0,1}^n with |e| = k and a.e = T.

Idea (Howgrave-Graham & Joux 2010): write e = y + z with y, z in {0,1}^n,
disjoint, |y| = k1, |z| = k2. A single e has many such splits
("representations"). Choose modulus M about #representations / SURVIVE and a
random R; keep only y with a.y = R (mod M) and z with a.z = T-R (mod M). On
average about SURVIVE representations of e survive, while the lists
of y and z shrink by a factor M. Each list is built by joining a left-half
list and a right-half list (fixed weights) on the residue mod M. The final
join matches exact sums (mod 2^64 in uint64, then checked exactly in Python).

Properties (honest):
  * Every reported YES carries a witness that is verified exactly.
  * The search is randomized and one-sided: failing to find a witness is
    NOT a proof of NO. The caller must return UNKNOWN (or run an exact method).
  * The heuristic running time is the standard average-case analysis for random
    instances; nothing here is a worst-case bound.
  * Memory is dominated by base lists of size C(n/2, k/4).
"""
import numpy as np
from math import comb

U64 = np.uint64


def _subset_table(res, full, m):
    """All 2^m subsets of m items: residue sum, wrapped full sum, mask, popcount."""
    r = np.zeros(1, np.int64); f = np.zeros(1, U64); msk = np.zeros(1, U64); pc = np.zeros(1, np.int8)
    for j in range(m):
        r = np.concatenate([r, r + res[j]])
        f = np.concatenate([f, f + full[j]])
        msk = np.concatenate([msk, msk | U64(1 << j)])
        pc = np.concatenate([pc, pc + 1])
    return r, f, msk, pc


def enum_weight(res, full, w, M):
    """All weight-w subsets of up to 64 items: (res mod M, full mod 2^64, local mask).
    Round-4 review G9/G10 (ChatGPT's fix, adopted): when the 2^(m/2) helper tables
    would be larger than the C(m, w) output, enumerate the combinations directly."""
    from itertools import combinations
    m = len(res)
    if not 0 <= w <= m or m > 64:
        raise ValueError('requires 0 <= w <= m <= 64')
    count = comb(m, w)
    if (1 << ((m + 1) // 2)) > count:
        r = np.empty(count, np.int64); f = np.empty(count, U64); k = np.empty(count, U64)
        rr = [int(x) for x in res]; ff = [int(x) for x in full]
        for j, ids in enumerate(combinations(range(m), w)):
            r[j] = sum(rr[i] for i in ids) % M
            f[j] = sum(ff[i] for i in ids) % (1 << 64)
            k[j] = sum(1 << i for i in ids)
        return r, f, k
    m1 = m // 2
    r1, f1, k1, p1 = _subset_table(res[:m1], full[:m1], m1)
    r2, f2, k2, p2 = _subset_table(res[m1:], full[m1:], m - m1)
    k2 = k2 << U64(m1)
    R, F, K = [], [], []
    for j in range(max(0, w - (m - m1)), min(w, m1) + 1):
        a = p1 == j; b = p2 == w - j
        if not a.any() or not b.any():
            continue
        R.append(((r1[a][:, None] + r2[b][None, :]) % M).ravel())
        F.append((f1[a][:, None] + f2[b][None, :]).ravel())
        K.append((k1[a][:, None] | k2[b][None, :]).ravel())
    if not R:
        return np.zeros(0, np.int64), np.zeros(0, U64), np.zeros(0, U64)
    return np.concatenate(R), np.concatenate(F), np.concatenate(K)


class JoinTooLarge(Exception):
    pass


def _match(keys_a, keys_b_sorted, order_b, max_pairs=None):
    """All pairs (i, order_b[j]) with keys_a[i] == keys_b_sorted[j].
    The number of pairs is counted BEFORE anything is allocated; above
    max_pairs it raises JoinTooLarge (round-3 review G7)."""
    lo = np.searchsorted(keys_b_sorted, keys_a, 'left')
    hi = np.searchsorted(keys_b_sorted, keys_a, 'right')
    cnt = hi - lo
    if max_pairs is not None and int(cnt.sum()) > max_pairs:
        raise JoinTooLarge(int(cnt.sum()))
    ia = np.repeat(np.arange(len(keys_a)), cnt)
    start = np.repeat(lo - np.cumsum(cnt) + cnt, cnt)
    jb = order_b[start + np.arange(cnt.sum())] if cnt.sum() else np.zeros(0, np.int64)
    return ia, jb


def _level1(BL, BR, target_mod, M, max_pairs=None):
    """Pairs (i, j) with BL.res[i] + BR.res[j] == target_mod (mod M)."""
    order = np.argsort(BR[0], kind='stable'); ks = BR[0][order]
    need = (target_mod - BL[0]) % M
    i, j = _match(need, ks, order, max_pairs)
    return i, j, BL[1][i] + BR[1][j]


def rep_search(a, T, k, rng, iters=20, survive=4.0, max_base=12_000_000, log=None, join_cap=None):
    """Look for a weight-k solution. Returns sorted witness indices or None."""
    n = len(a)
    if k == 0:
        return [] if T == 0 else None
    k1 = k // 2; k2 = k - k1
    h = n // 2
    kL = round(k * h / n)                       # most likely count of e's ones in left half
    kR = k - kL
    wyL = k1 * kL // k if k else 0; wyR = k1 - wyL
    wzL = kL - wyL; wzR = k2 - wzL
    if min(wyL, wyR, wzL, wzR) < 0 or max(wyL, wzL) > h or max(wyR, wzR) > n - h:
        return None
    reps = comb(kL, wyL) * comb(kR, wyR)        # representations when e splits kL/kR
    M = max(1, int(reps / survive))
    base_sizes = [comb(h, wyL), comb(n - h, wyR), comb(h, wzL), comb(n - h, wzR)]
    if max(base_sizes) > max_base:
        raise MemoryError(f'base list {max(base_sizes):,} > cap {max_base:,}')
    Tw = U64(T % (1 << 64))
    if join_cap is None:
        join_cap = max(4 * max_base, 1 << 16)
    for it in range(iters):
        perm = rng.permutation(n)
        L, Rr = perm[:h], perm[h:]
        resL = np.array([a[i] % M for i in L], np.int64); resR = np.array([a[i] % M for i in Rr], np.int64)
        fulL = np.array([a[i] % (1 << 64) for i in L], U64); fulR = np.array([a[i] % (1 << 64) for i in Rr], U64)
        cache = {}

        def base(side, w):
            if (side, w) not in cache:
                cache[(side, w)] = enum_weight(resL, fulL, w, M) if side == 'L' else enum_weight(resR, fulR, w, M)
            return cache[(side, w)]
        Rnd = int(rng.integers(M))
        yL, yR = base('L', wyL), base('R', wyR)
        zL, zR = base('L', wzL), base('R', wzR)
        try:                                   # level-1 lists are bounded by join_cap (G7)
            iy, jy, fy = _level1(yL, yR, Rnd, M, join_cap)
            iz, jz, fz = _level1(zL, zR, (T - Rnd) % M, M, join_cap)
        except JoinTooLarge as e:
            if log is not None:
                log.append(dict(it=it, M=M, base=base_sizes, skipped=f'level-1 join {e.args[0]:,} > cap {join_cap:,}'))
            continue                           # skip this try; never a wrong answer
        if log is not None:
            log.append(dict(it=it, M=M, base=base_sizes, Ly=len(fy), Lz=len(fz)))
        if len(fy) == 0 or len(fz) == 0:
            continue
        order = np.argsort(fz, kind='stable'); fzs = fz[order]
        keys = Tw - fy
        cnt = np.searchsorted(fzs, keys, 'right') - np.searchsorted(fzs, keys, 'left')
        cum = np.cumsum(cnt); s0 = 0
        while s0 < len(keys):                  # final join streamed in chunks of <= join_cap pairs (G7)
            base_c = cum[s0 - 1] if s0 else 0
            s1 = max(s0 + 1, int(np.searchsorted(cum, base_c + join_cap, 'right')))
            a_loc, b_idx = _match(keys[s0:s1], fzs, order)
            a_idx = a_loc + s0
            if len(a_idx):
                ok = ((yL[2][iy[a_idx]] & zL[2][iz[b_idx]]) == 0) & ((yR[2][jy[a_idx]] & zR[2][jz[b_idx]]) == 0)
                for p in np.nonzero(ok)[0]:
                    mL = int(yL[2][iy[a_idx[p]]] | zL[2][iz[b_idx[p]]]); mR = int(yR[2][jy[a_idx[p]]] | zR[2][jz[b_idx[p]]])
                    idx = sorted([int(L[t]) for t in range(h) if mL >> t & 1] + [int(Rr[t]) for t in range(n - h) if mR >> t & 1])
                    if sum(a[i] for i in idx) == T:     # exact check (uint64 match is only mod 2^64)
                        return idx
            s0 = s1
    return None
