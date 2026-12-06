"""Sound, polynomial-time preprocessing for positive-integer Subset Sum.

Every rule is a necessary condition or an exact equivalence; each is proved in
the docstring next to it. Output: decision in {'yes','no','residual'} plus the
reduced instance and a mapping so any residual witness lifts to the original.
Cost: O(n^2 log) arithmetic on numbers of the input's bit length, plus
O(n * p) bit ops per modulus p (p is a fixed constant, so polynomial).
"""
from math import gcd
from functools import reduce

PRIMES = (61, 127, 251, 509, 1021)


def residues_reachable(vals, p):
    full = (1 << p) - 1; b = 1
    for x in vals:
        r = x % p
        b |= ((b << r) | (b >> (p - r))) & full
        if b == full:
            break
    return b


def prepass(a, t, primes=PRIMES, stats=None):
    """Returns (decision, residual_items, residual_target, lift) where
    residual_items is a list of (orig_index, value) and lift(sub) maps a
    residual witness (list of orig indices) to a full witness."""
    st = stats if stats is not None else {}
    items = [(i, v) for i, v in enumerate(a)]
    forced_in = []           # original indices fixed to 1
    complemented = False     # if True, residual solves for the complement set
    fired = st.setdefault('fired', {})

    def hit(rule):
        fired[rule] = fired.get(rule, 0) + 1

    changed = True
    while changed:
        changed = False
        S = sum(v for _, v in items)
        # R1 range: 0 <= t <= S is necessary; t==0 / t==S are exact.
        if t < 0 or t > S:
            hit('range'); return 'no', [], t, None
        if t == 0 or t == S:
            hit('trivial')
            chosen = [i for i, _ in items] if (t == S) != complemented else []
            # complemented: solving for complement set, so take the other side
            w = forced_in + chosen
            return 'yes', [], t, (lambda _=None, w=w: sorted(w))
        # R2 complement: x is a solution for t iff (1-x) is one for S-t. Exact.
        if 2 * t > S:
            hit('complement')
            t = S - t; complemented = not complemented; changed = True; continue
        # R3 forced-out: a_i > t cannot be in any solution (all weights > 0).
        big = [(i, v) for i, v in items if v > t]
        if big:
            hit('forced_out')
            if complemented:  # out of complement set == in original set
                forced_in += [i for i, _ in big]
            items = [(i, v) for i, v in items if v <= t]
            changed = True; continue
        # R4 forced-in: if S - a_i < t then every solution uses a_i.
        # (Cannot fire after R2 since t <= S/2 and a_i <= t ... kept for safety.)
        need = [(i, v) for i, v in items if S - v < t]
        if need:
            hit('forced_in')
            i, v = need[0]
            items = [(j, w) for j, w in items if j != i]; t -= v
            if not complemented:
                forced_in.append(i)
            changed = True; continue
        # R5 gcd: g | every a_i, so g | any reachable sum. g∤t => no; else divide (exact).
        g = reduce(gcd, (v for _, v in items))
        if g > 1:
            if t % g:
                hit('gcd_no'); return 'no', [], t, None
            hit('gcd_divide')
            items = [(i, v // g) for i, v in items]; t //= g; changed = True; continue
    # R6 cardinality: with k items, reachable sums lie in [sum of k smallest, sum of k largest].
    vs = sorted(v for _, v in items)
    pre_lo = [0]; pre_hi = [0]
    for v in vs: pre_lo.append(pre_lo[-1] + v)
    for v in reversed(vs): pre_hi.append(pre_hi[-1] + v)
    ks = [k for k in range(len(vs) + 1) if pre_lo[k] <= t <= pre_hi[k]]
    st['k_range'] = (min(ks), max(ks)) if ks else None
    if not ks:
        hit('cardinality_no'); return 'no', [], t, None
    # R7 modular reachability: t mod p must be a reachable residue. Necessary only.
    for p in primes:
        if not (residues_reachable([v for _, v in items], p) >> (t % p)) & 1:
            hit(f'mod_no'); return 'no', [], t, None

    fi, comp, all_idx = list(forced_in), complemented, [i for i, _ in items]

    def lift(sub):
        chosen = set(sub)
        if comp:
            chosen = set(all_idx) - chosen
        return sorted(fi + list(chosen))
    return 'residual', items, t, lift
