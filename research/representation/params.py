"""Integer parameter choice for the D-level representation tree (HGJ / BCJ style).

Tree: root = target e in {0,1}^n, weight w0. A node with p ones and m minus-ones
and difference d = p - m has two children with differences floor(d/2) and ceil(d/2)
and m_j minus-ones each (m_j = 0 everywhere is HGJ-style, m_j > 0 is BCJ-style).
Leaves (level D) are enumerated by a left/right split of a random permutation.

Representation count R(parent -> A + B) is exact: among the parent's p ones,
i go to A; among its m minus-ones, k go to A; among its zeros, u become (+1,-1)
and v become (-1,+1). Constraint mod 2^k_j at level j keeps about R_j / 2^k_j
representations of each node, so k_j ~ log2 R_j (minus a slack). The modulus is a
power of two (low bits of the sum), which is fine for uniformly random numbers.
The cost model is the standard heuristic list-size analysis; it guides the choice
only. Success rate and time are always measured.
"""
from math import comb, log2, exp, factorial
from functools import lru_cache


def size(n, p, m):
    return comb(n, p) * comb(n - p, m)


@lru_cache(None)
def reps(n, p, m, pA, mA, pB, mB):
    z = n - p - m; tot = 0
    for u in range(0, min(pA, mB) + 1):
        i = pA - u
        if not 0 <= i <= p:
            continue
        v = pB - (p - i)
        if v < 0:
            continue
        k = mA - v
        if not 0 <= k <= m or (m - k) + u != mB or u + v > z:
            continue
        tot += comb(p, i) * comb(m, k) * factorial(z) // (factorial(u) * factorial(v) * factorial(z - u - v))
    return tot


def build_tree(n, w0, ms):
    """ms[j-1] = minus-ones per node at level j. Returns list of (p, m) indexed heap-style (1 = root)."""
    D = len(ms); nodes = [None, (w0, 0)]
    for v in range(2, 2 ** (D + 1)):
        p, m = nodes[v // 2]; d = p - m; j = v.bit_length() - 1
        dc = d // 2 if v % 2 == 0 else d - d // 2
        nodes.append((dc + ms[j - 1], ms[j - 1]))
    return nodes


def leaf_split(n, p, m, right_heavy):
    pL, mL = p // 2, m // 2
    if right_heavy:
        return pL, mL, p - pL, m - mL
    return p - pL, m - mL, pL, mL


def evaluate(n, w0, ms, slack=0, kcap=63):
    D = len(ms); nodes = build_tree(n, w0, ms); h = n // 2
    if any(p < 0 or m < 0 or p + m > n for p, m in nodes[1:]):
        return None
    # representation counts per level (use the first node of each level; nodes differ by <= 1)
    R = []
    for j in range(1, D + 1):
        v = 2 ** (j - 1)
        (p, m), (pA, mA), (pB, mB) = nodes[v], nodes[2 * v], nodes[2 * v + 1]
        R.append(reps(n, p, m, pA, mA, pB, mB))
    leaves = []
    for v in range(2 ** D, 2 ** (D + 1)):
        p, m = nodes[v]; pL, mL, pR, mR = leaf_split(n, p, m, v % 2)
        bl, br = size(h, pL, mL), size(n - h, pR, mR)
        leaves.append(dict(v=v, pL=pL, mL=mL, pR=pR, mR=mR, bl=bl, br=br, f=bl * br / size(n, p, m)))
    f = min(l['f'] for l in leaves)
    Reff = R[:-1] + [R[-1] * f * f]
    ks = []
    for j in range(D):
        k = max(0, int(log2(max(Reff[j], 1))) - slack)
        k = min(k, kcap, ks[-1] if ks else kcap, n - 1)
        ks.append(k)
    # expected list sizes
    L = [None] * (D + 1)
    L[D] = max(l['bl'] * l['br'] for l in leaves) / 2 ** ks[D - 1]
    for j in range(1, D):
        p, m = nodes[2 ** j]
        L[j] = size(n, p, m) / 2 ** ks[j - 1]
    P = {}
    for j in range(1, D):                    # node at level j merges two level-(j+1) lists
        P[j] = L[j + 1] ** 2 / 2 ** (ks[j - 1] - ks[j])
    P[0] = L[1] ** 2 / 2 ** max(0, n + log2(n) - ks[0])
    base = max(max(l['bl'], l['br']) for l in leaves)
    cost = 2 ** D * (2 * base + L[D]) + sum(2 ** j * P[j] for j in range(1, D)) + 2 * L[1]
    lam = [Reff[j] / 2 ** ks[j] for j in range(D)]
    psucc = 1.0
    for j in range(D):
        psucc *= (1 - exp(-lam[j])) ** (2 ** j)
    peak = max(max(L[1:]), base)
    return dict(n=n, w0=w0, D=D, ms=list(ms), slack=slack, nodes=nodes[1:], ks=ks, R_log2=[log2(r) if r else 0 for r in R],
                Reff_log2=[log2(r) if r else 0 for r in Reff], lam=lam, leaves=leaves,
                L_log2=[log2(x) if x else 0 for x in L[1:]], P_log2={j: log2(max(P[j], 1)) for j in P},
                base_log2=log2(base), cost_log2=log2(cost), psucc_model=psucc,
                cost_per_success_log2=log2(cost / max(psucc, 1e-9)), peak_entries_log2=log2(peak))


def best(n, w0=None, D=3, allow_minus=True, max_entries_log2=26.5, slacks=(0, 1, 2)):
    w0 = n // 2 if w0 is None else w0
    rng = range(0, max(1, n // 12) + 1) if allow_minus else range(1)
    cands = []
    import itertools
    for ms in itertools.product(rng, repeat=D):
        for s in slacks:
            e = evaluate(n, w0, ms, s)
            if e and e['peak_entries_log2'] <= max_entries_log2 and min(e['ks']) >= 1:
                cands.append(e)
    if not cands:
        return None
    return min(cands, key=lambda e: e['cost_per_success_log2'])


if __name__ == '__main__':
    for n in (48, 56, 64, 72, 80, 88, 96, 104, 112):
        for D, mm in ((3, True), (3, False), (2, True), (2, False)):
            e = best(n, D=D, allow_minus=mm)
            if e is None:
                print(n, D, mm, 'none'); continue
            print(f"n={n} D={D} minus={mm} ms={e['ms']} slack={e['slack']} ks={e['ks']} L={[round(x,1) for x in e['L_log2']]} "
                  f"base={e['base_log2']:.1f} P={ {k: round(v,1) for k,v in e['P_log2'].items()} } cost={e['cost_log2']:.1f} "
                  f"p={e['psucc_model']:.2f} c/s={e['cost_per_success_log2']:.1f} ({e['cost_per_success_log2']/n:.3f}n)")
