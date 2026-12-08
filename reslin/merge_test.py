"""Round 10 (user/ChatGPT spec): merge two compressed lines in ordinary R(lin) WITHOUT decompressing either.
Objects: Phi(2), Phi(3) = either/or lines for 'at most one pigeon in hole 2 / hole 3' (N = 4, 10 variables).
Target: a line that holds whenever both hold and EXCLUDES every point with A = C2 + C3 >= 3 (top half overloaded).
Merges tried (all legal R(lin): res / weaken / simp only, no DPLL, no aux vars, no renaming):
  SUM   : OR over pairs (e + f)            width <= w1*w2, small coefficients
  BIG-M : OR over pairs (e + M f), M > range of e's form: e + M f = c + M c' holds iff e and f both hold -> exact
Measured: representation sizes, merge proof size (checked), leaks (overloaded points accepted), construction time."""
import itertools, json, time, numpy as np, os
from reslin_syn import check, size, bphp, eq_norm, lit_eq, combine
from builder import Proof
import count_template as CT
from ortools.sat.python import cp_model

VARS = CT.VARS; m = CT.m; l = CT.l
P = np.array(list(itertools.product([0, 1], repeat=len(VARS))), dtype=np.int64)
def hole_count(h):
    hv = [(h >> b) & 1 for b in range(l)]; inh = np.ones((len(P), m), bool)
    for i in range(m):
        for b in range(l): inh[:, i] &= P[:, VARS.index((i, b))] == hv[b]
    return inh.sum(1)
def eval_line(eqs):
    sat = np.zeros(len(P), bool)
    for coeffs, rhs in eqs:
        w = np.zeros(len(VARS), np.int64)
        for v, c in coeffs: w[VARS.index(v)] = c
        sat |= (P @ w) == rhs
    return sat
def phi(h):
    path = f'phi_{h}.json'
    if os.path.exists(path):
        return [(tuple((tuple(v), c) for v, c in co), r) for co, r in json.load(open(path))]
    # deterministic search
    occ = hole_count(h); good = occ <= 1; bad = ~good; cols = {}
    for w in itertools.product(range(-1, 2), repeat=len(VARS)):
        if not any(w) or next(x for x in w if x) < 0: continue
        val = P @ np.array(w); bv = set(val[bad].tolist())
        for c in sorted(set(val[good].tolist()) - bv):
            K = frozenset(np.nonzero((val == c) & good)[0].tolist())
            if K not in cols: cols[K] = (w, int(c))
    keys = list(cols); mdl = cp_model.CpModel(); x = [mdl.NewBoolVar('') for _ in keys]
    for g in np.nonzero(good)[0]: mdl.AddBoolOr([x[j] for j, K in enumerate(keys) if g in K])
    mdl.Minimize(sum(x)); so = cp_model.CpSolver(); so.parameters.max_time_in_seconds = 120
    so.parameters.num_workers = 1; so.parameters.random_seed = 0; so.Solve(mdl)
    eqs = [eq_norm({VARS[j]: w[j] for j in range(len(VARS))}, c) for K in keys if so.Value(x[keys.index(K)]) for (w, c) in [cols[K]]]
    json.dump([[list(map(list, co)), r] for co, r in eqs], open(path, 'w'))
    return eqs

def pair_merge(p, L1, L2, a, b):
    """Legal R(lin): from L1 = [e_1..e_w] and L2 = [f_1..f_v] derive OR_{i,j} (a e_i + b f_j).
    For each e (brought first) and each f: one res. About w*v res steps + reorder/dedupe weakenings."""
    E1 = list(p.line(L1)); E2 = list(p.line(L2)); cur = L1; done = []
    for e in E1:
        cur = p.front(cur, e)
        # replace e by its sums with every f
        X = p.res(cur, L2, a, b)                      # [a e + b f1] + rest(cur) + f2..fv
        for f in E2[1:]:
            X = p.front(X, f)
            Y = p.front(cur, e)
            X = p.dedupe(p.res(X, Y, b, a))           # [b f + a e] + ...  + rest(cur)
        cur = X
    return p.dedupe(cur)

if __name__ == '__main__':
    t0 = time.time(); F = list(bphp(m, l)); dom = set(VARS)
    phis = {h: phi(h) for h in (2, 3)}
    t_rep = time.time() - t0
    A = sum(hole_count(h) for h in (2, 3))
    bad = A >= 3; good_both = eval_line(phis[2]) & eval_line(phis[3])
    print(f"Phi(2) width {len(phis[2])}, Phi(3) width {len(phis[3])}  (representation search {t_rep:.0f}s)")
    print(f"sanity: Phi(2)&Phi(3) accepts overloaded points: {int((good_both & bad).sum())} (must be 0)")
    for name, a, b in (('SUM', 1, 1), ('BIG-M', 1, 8)):
        # semantic check first
        merged = set()
        for e in phis[2]:
            for f in phis[3]:
                merged.add(combine(e, f, a, b))
        sat = eval_line(merged); leak = int((sat & bad).sum()); covers = bool((sat | ~good_both).all())
        # legal derivation from the two lines given as hypotheses: take them as derived lines via the template translator
        t1 = time.time(); p = Proof(); ax = [p.ax(c) for c in F]; order = [(i, 1) for i in range(m)] + [(i, 0) for i in range(m)]
        L2 = CT.derive(p, phis[2], ax, order, {}); L3 = CT.derive(p, phis[3], ax, order, {})
        n_children = len(p.steps); size_children = size(check(F, p.steps, dom), 0)
        M = pair_merge(p, L2, L3, a, b); t_merge = time.time() - t1
        Lines = check(F, p.steps, dom)
        merge_size = size(Lines, 0) - size_children
        print(f"{name:6s}: merged width {len(set(p.line(M)))} (semantic {len(merged)}); overloaded points accepted {leak} of {int(bad.sum())}; "
              f"covers all good: {covers}; child derivations {size_children:,}; merge proof {len(Lines)-n_children:,} lines / size {merge_size:,}; checked OK; {t_merge:.0f}s")
