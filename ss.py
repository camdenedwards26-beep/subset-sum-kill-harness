"""Exact Subset Sum with bounded memory: modular Schroeppel–Shamir.

Split items into 4 quarters with subset-sum lists s1..s4 (2^(n/4) each).
Pick a random prime M ~ 2^(n/4). Every solution x has exactly one value
rho = (s1+s2) mod M. For each block of rho values:
  A = {(i,j) : (s1_i + s2_j) mod M in block}
  B = {(k,l) : (s3_k + s4_l) mod M == (T - rho) mod M, rho in block}
and match A with B on sums (uint64 mod 2^64, every candidate re-checked exactly).
All blocks together cover every rho, so the search is COMPLETE: it proves NO as
well as YES. The random choice of M affects speed only, never the answer.

Memory (round-1 review G2): pairs are produced in chunks of at most `cap`
(cap >= 2^ceil(n/4)), so peak memory is O(2^(n/4) + cap) on every input.
List work (round-2 review G4): in each block, a side that fits in `cap` is
built once and the other side is streamed against it, so each pair is
produced once. If BOTH sides of a block exceed `cap` (residues badly
concentrated), the solver switches to ss_heap: classical deterministic
Schroeppel–Shamir in exact integers. Worst-case list work is therefore
O*(2^(n/2)) on every input.
Fingerprint collisions (round-3 review G8): matches on uint64 fingerprints are
counted before any exact check. If the total would pass 4*2^ceil(n/2) + 1024,
ss_mod switches to ss_heap. So total work, exact checks included, is
O*(2^(n/2)) on every input (up to the bit length of the integers).
Residues (round-2 review G3): computed exactly from each item mod M, never from
wrapped sums.
"""
import random
import numpy as np
from exact import verify

U64 = np.uint64


def half_sums_u64(vals):
    s = np.zeros(1, U64)
    for v in vals:
        s = np.concatenate([s, s + U64(v % (1 << 64))])
    return s


def _is_prime(m):
    if m < 2: return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if m % p == 0: return m == p
    d, s = m - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    for b in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(b, d, m)
        if x in (1, m - 1): continue
        for _ in range(s - 1):
            x = x * x % m
            if x == m - 1: break
        else:
            return False
    return True


def _qlists(vals, M):
    """Wrapped sums (uint64, a fingerprint for matching only) and TRUE residues mod M.
    Round-2 review G3: residues used to be taken from the wrapped sums, and
    (s mod 2^64) mod M != s mod M once sums pass 2^64, which gave false NO answers.
    (Fix proposed by ChatGPT, G6.)"""
    assert M < (1 << 61)
    full = half_sums_u64(vals)
    r = np.zeros(1, np.int64)
    for v in vals:
        r = np.concatenate([r, (r + int(v % M)) % M])
    return full, r


def ss_heap(a, T):
    """Classical Schroeppel–Shamir with exact Python integers: deterministic,
    O(2^(n/2) log) time, O(2^(n/4)) memory, on every input. Used as the fallback
    when a residue bucket is overloaded (round-2 review G4)."""
    import heapq
    n = len(a); q = [0, n // 4, n // 2, (3 * n) // 4, n]

    def sums(lo, hi):
        out = [(0, 0)]
        for b, v in enumerate(a[lo:hi]):
            out += [(s + v, m | (1 << b)) for s, m in out]
        return out
    L1, L2, L3, L4 = (sums(q[i], q[i + 1]) for i in range(4))
    L2.sort(); L4.sort(reverse=True)
    if not L2 or not L4:
        return 'no', None
    ha = [(s + L2[0][0], i, 0) for i, (s, _) in enumerate(L1)]; heapq.heapify(ha)
    hb = [(-(s + L4[0][0]), k, 0) for k, (s, _) in enumerate(L3)]; heapq.heapify(hb)
    while ha and hb:
        sa, i, j = ha[0]; sb, k, l = hb[0]; sb = -sb
        tot = sa + sb
        if tot == T:
            masks = (L1[i][1], L2[j][1], L3[k][1], L4[l][1])
            idx = [q[t] + b for t in range(4) for b in range(q[t + 1] - q[t]) if masks[t] >> b & 1]
            assert verify(a, T, idx)
            return 'yes', idx
        if tot < T:
            heapq.heappop(ha)
            if j + 1 < len(L2): heapq.heappush(ha, (L1[i][0] + L2[j + 1][0], i, j + 1))
        else:
            heapq.heappop(hb)
            if l + 1 < len(L4): heapq.heappush(hb, (-(L3[k][0] + L4[l + 1][0]), k, l + 1))
    return 'no', None


def _ranges(r1, r2_sorted, start, B, M):
    """Per-i index ranges [a, b) into r2_sorted with (r1[i]+r2) mod M in [start, start+B)."""
    lo = (start - r1) % M
    out = []
    for off, length in ((lo, np.minimum(B, M - lo)), (np.zeros_like(lo), np.maximum(0, B - (M - lo)))):
        a = np.searchsorted(r2_sorted, off, 'left'); b = np.searchsorted(r2_sorted, off + length, 'left')
        out.append((a, b - a))
    return out


def _pairs_in_range(r1, r2_sorted, ord2, start, B, M, cap=None):
    """Yield chunks (i, j) with (r1[i]+r2[j]) mod M in [start, start+B), each of at most `cap` pairs."""
    rng = _ranges(r1, r2_sorted, start, B, M)
    per_i = rng[0][1] + rng[1][1]
    total = int(per_i.sum())
    if cap is None:
        cap = max(total, 1)
    cap = max(cap, int(per_i.max()) if len(per_i) else 1)
    cum = np.cumsum(per_i)
    i0 = 0
    while i0 < len(r1):
        base = cum[i0 - 1] if i0 else 0
        i1 = int(np.searchsorted(cum, base + cap, 'right'))
        i1 = max(i1, i0 + 1)
        sl = slice(i0, i1); idx = np.arange(i0, i1)
        I, J = [], []
        for a, cnt in rng:
            c = cnt[sl]; t = int(c.sum())
            if t == 0: continue
            I.append(np.repeat(idx, c))
            J.append(ord2[np.repeat(a[sl] - np.cumsum(c) + c, c) + np.arange(t)])
        if I:
            yield np.concatenate(I), np.concatenate(J)
        i0 = i1


def ss_mod(a, T, target_pairs=1 << 22, cap=1 << 23, seed=0, progress=None, stats=None):
    n = len(a)
    if T < 0 or T > sum(a):
        return 'no', None
    q = [0, n // 4, n // 2, (3 * n) // 4, n]
    parts = [a[q[i]:q[i + 1]] for i in range(4)]
    lo = 1 << max(1, n // 4)
    rnd = random.Random(seed)
    M = rnd.randrange(lo, 2 * lo)
    for _ in range(1000):          # bounded search (review round 4); a prime only helps spread residues,
        if _is_prime(M):           # the partition argument is correct for any modulus M >= 1
            break
        M = rnd.randrange(lo, 2 * lo)
    (f1, r1), (f2, r2), (f3, r3), (f4, r4) = [_qlists(p, M) for p in parts]
    cap = max(cap, len(r2), len(r4))
    o2 = np.argsort(r2, kind='stable'); r2s = r2[o2]
    o4 = np.argsort(r4, kind='stable'); r4s = r4[o4]
    B = max(1, int(target_pairs * M // max(1, len(r1) * len(r2))))
    Tm = T % M; Tw = U64(T % (1 << 64))
    budget = 4 * (1 << ((n + 1) // 2)) + 1024   # exact candidate checks allowed (review G8)
    st = {'peak_pairs': 0, 'predicted_checks': 0, 'performed_checks': 0, 'M': M}

    def done(result, fallback=None):
        if fallback: st['fallback'] = fallback
        if stats is not None: stats.update(st)
        return result

    def side_total(r_a, r_bs, start_, Bl_):
        rg = _ranges(r_a, r_bs, start_, Bl_, M)
        return int(rg[0][1].sum() + rg[1][1].sum())

    def check(ia, ja, ib, jb):
        """Exact checks of uint64-fingerprint matches. Returns witness, None, or 'BUDGET'."""
        need = Tw - (f1[ia] + f2[ja])
        sb = f3[ib] + f4[jb]
        ob = np.argsort(sb, kind='stable'); sbs = sb[ob]
        L = np.searchsorted(sbs, need, 'left'); R = np.searchsorted(sbs, need, 'right')
        mult = R - L
        st['predicted_checks'] += int(mult.sum())   # counted BEFORE any exact check is done
        if st['predicted_checks'] > budget:          # the rejected batch is never performed
            return 'BUDGET'
        for h in np.nonzero(mult)[0]:
            for k in ob[L[h]:R[h]]:
                st['performed_checks'] += 1
                masks = (int(ia[h]), int(ja[h]), int(ib[k]), int(jb[k]))
                idx = [q[t] + b for t in range(4) for b in range(q[t + 1] - q[t]) if masks[t] >> b & 1]
                if sum(a[i] for i in idx) == T:
                    return idx
        return None

    for start in range(0, M, B):
        Bl = min(B, M - start)
        startB = (Tm - start - Bl + 1) % M
        nA = side_total(r1, r2s, start, Bl); nB = side_total(r3, r4s, startB, Bl)
        if nA == 0 or nB == 0:
            continue
        if nA > cap and nB > cap:                 # overloaded bucket (review G4)
            return done(ss_heap(a, T), 'heap (overloaded bucket)')
        if nB <= cap:                             # materialize B once, stream A
            fixed = next(_pairs_in_range(r3, r4s, o4, startB, Bl, M, cap))
            stream = _pairs_in_range(r1, r2s, o2, start, Bl, M, cap); a_side_streams = True
        else:                                     # materialize A once, stream B
            fixed = next(_pairs_in_range(r1, r2s, o2, start, Bl, M, cap))
            stream = _pairs_in_range(r3, r4s, o4, startB, Bl, M, cap); a_side_streams = False
        for chunk in stream:
            (ia, ja), (ib, jb) = (chunk, fixed) if a_side_streams else (fixed, chunk)
            st['peak_pairs'] = max(st['peak_pairs'], len(ia) + len(ib))
            w = check(ia, ja, ib, jb)
            if isinstance(w, str):
                return done(ss_heap(a, T), 'heap (fingerprint-collision budget)')
            if w is not None:
                return done(('yes', w))
        if progress:
            progress(start + Bl, M)
    return done(('no', None))
