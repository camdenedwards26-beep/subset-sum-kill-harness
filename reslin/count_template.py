"""N = 4 template (round 9): either/or child lines -> linear count lines -> contradiction, as a REAL syntactic R(lin)
proof checked by reslin_syn.check.

Pipeline (BPHP with 5 pigeons, 2 bits; s_i = x(i,1) top bit, t_i = x(i,0); hole h = 2 s + t):
  1. Phi(h): a smallest either/or line (coefficients in {-1,0,1}) equivalent to 'at most one pigeon in hole h'.
  2. Derive each Phi(h) from the BPHP axioms (generic DPLL -> R(lin) translator below).
  3. From Phi(2), Phi(3) derive the LINEAR count line  A <= 2  (OR_{c=0..2} sum_i s_i = c).
     From Phi(0), Phi(1) derive  A >= 3.
  4. Refute {A <= 2, A >= 3}.
Every step is ax / bool / res / weaken / simp, recorded and checked. Compared with a direct DPLL refutation and with the
lemma DAG / unfolded symmetric proof sizes.

Generic translator derive(T, inputs): DPLL over variables; node rho has goal  T OR not-rho.
  leaf (a): some input line has every equation fully assigned and false -> eliminate its variables with Boolean axioms.
  leaf (b): some equation e of T is fully assigned and true -> build e OR not-rho|vars(e) from Boolean axioms.
  internal: resolve the two children on x (equation x=1 against x=0 gives 0 = 1, simplified away)."""
import itertools, sys
import numpy as np
from reslin_syn import check, size, bphp, eq_norm, lit_eq, combine
from builder import Proof

l = 2; N = 4; m = 5
VARS = [(i, b) for i in range(m) for b in range(l)]


def ev(e, rho):
    """Value of equation e under partial assignment rho: True/False if all vars assigned, else None."""
    tot = 0
    for v, c in e[0]:
        if v not in rho: return None
        tot += c * rho[v]
    return tot == e[1]


def derive(p, T, inputs, order, stats):
    """Derive a sub-line of T OR (negations of the branch) ... at the root: a sub-line of T. Returns line index."""
    def node(rho_items):
        rho = dict(rho_items)
        # leaf (b): T satisfied
        for e in T:
            if ev(e, rho) is True:
                return sat_leaf(e, rho)
        # leaf (a): an input line falsified
        for L in inputs:
            if all(ev(e, rho) is False for e in p.line(L)):
                return falsify_leaf(L, rho)
        x = next(v for v in order if v not in rho)
        c0 = node(rho_items + ((x, 0),)); c1 = node(rho_items + ((x, 1),))
        e1, e0 = lit_eq((x, True)), lit_eq((x, False))
        if e1 not in p.line(c0): return c0
        if e0 not in p.line(c1): return c1
        stats['branches'] += 1
        return p.dedupe(p.simp(p.res(p.front(c0, e1), p.front(c1, e0), 1, -1)))
    def falsify_leaf(L, rho):
        t = L
        for e in list(p.line(L)):
            cur = e
            t = p.front(t, cur)
            for v, c in e[0]:
                B = p.boolax(v)                                   # [v=0, v=1]
                B = p.front(B, lit_eq((v, bool(rho[v]))))         # [v=rho, v=1-rho]
                t = p.res(t, B, 1, -c); cur = p.line(t)[0]
            t = p.dedupe(p.simp(t))
        return t
    def sat_leaf(e, rho):
        """Build  e OR not-rho|vars(e)  from Boolean axioms: sum the axioms [v = rho_v, v = 1 - rho_v] with e's coefficients."""
        t = None
        for v, c in e[0]:
            B = p.front(p.boolax(v), lit_eq((v, bool(rho[v]))))
            t = p.res(B, B, c, 0) if t is None else p.res(t, B, 1, c)
        t = p.dedupe(t)
        assert p.line(t)[0] == e, (p.line(t)[0], e)
        return t
    stats['branches'] = stats.get('branches', 0)
    return node(())


def best_phi(h, C=1):
    """Smallest either/or line (coeffs in [-C, C]) equivalent to 'at most one pigeon in hole h' (exact cover, CP-SAT)."""
    from ortools.sat.python import cp_model
    P = np.array(list(itertools.product([0, 1], repeat=len(VARS))), dtype=np.int64)
    hv = [(h >> b) & 1 for b in range(l)]
    inh = np.ones((len(P), m), dtype=bool)
    for i in range(m):
        for b in range(l):
            inh[:, i] &= P[:, VARS.index((i, b))] == hv[b]
    occ = inh.sum(1); good = occ <= 1; bad = ~good; cols = {}
    for w in itertools.product(range(-C, C + 1), repeat=len(VARS)):
        if not any(w) or next(x for x in w if x) < 0: continue
        val = P @ np.array(w); bv = set(val[bad].tolist())
        for c in set(val[good].tolist()) - bv:
            K = frozenset(np.nonzero((val == c) & good)[0].tolist())
            if K not in cols: cols[K] = (w, int(c))
    keys = list(cols); mdl = cp_model.CpModel(); x = [mdl.NewBoolVar('') for _ in keys]
    for g in np.nonzero(good)[0]: mdl.AddBoolOr([x[j] for j, K in enumerate(keys) if g in K])
    mdl.Minimize(sum(x)); so = cp_model.CpSolver(); so.parameters.max_time_in_seconds = 120; so.parameters.num_workers = 2
    st = so.Solve(mdl)
    eqs = [eq_norm({VARS[j]: w[j] for j in range(len(VARS))}, c) for K in keys if so.Value(x[keys.index(K)]) for (w, c) in [cols[K]]]
    return eqs, so.StatusName(st)


def A_eq(c):
    return eq_norm({(i, 1): 1 for i in range(m)}, c)


if __name__ == '__main__':
    F = list(bphp(m, l)); dom = set(VARS)
    order = [(i, 1) for i in range(m)] + [(i, 0) for i in range(m)]   # top bits first (count dominoes)
    # baseline: direct DPLL refutation from axioms
    p0 = Proof(); ax0 = [p0.ax(c) for c in F]; st0 = {}
    r0 = derive(p0, [], ax0, order, st0); L0 = check(F, p0.steps, dom); assert L0[r0] == []
    print(f"baseline direct DPLL refutation: {len(L0):,} lines, size {size(L0, 0):,}")
    # pipeline
    p = Proof(); ax = [p.ax(c) for c in F]; phis = {}
    for h in range(N):
        eqs, st = best_phi(h); stt = {}
        i = derive(p, eqs, ax, order, stt)
        assert set(p.line(i)) <= set(eqs)
        phis[h] = i
        print(f"Phi({h}): width {len(eqs)} ({st}); derived as a line of {len(p.line(i))} equations; proof so far {len(p.steps):,} steps", flush=True)
    s1 = {}; le2 = derive(p, [A_eq(c) for c in range(3)], [phis[2], phis[3]], order, s1)
    s2 = {}; ge3 = derive(p, [A_eq(c) for c in range(3, 6)], [phis[0], phis[1]], order, s2)
    print(f"A<=2 line: {p.line(le2)}\nA>=3 line: {p.line(ge3)}")
    s3 = {}; root = derive(p, [], [le2, ge3], order, s3)
    L = check(F, p.steps, dom)
    print(f"pipeline refutation valid: {L[root] == []}; lines {len(L):,}; size {size(L, 0):,}")
    print("compare at N=4: lemma DAG 8,403; unfolded symmetric 9,283; top-split 12,633")
