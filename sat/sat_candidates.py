"""SAT candidates. Interface: cand(inst, steps) -> ('sat', model) | ('unsat', None).
Steps are each solver's own CONFLICT count (the standard work measure for CDCL).
"""
import pycryptosat
from pysat.solvers import Solver


class StepLimit(Exception):
    pass


class Steps:
    def __init__(self, budget=None):
        self.n = 0; self.budget = budget

    def tick(self, k=1):
        self.n += k
        if self.budget is not None and self.n > self.budget:
            raise StepLimit


def cdcl_resolution(inst, steps):
    """CLAIM under test: plain clause learning (CaDiCaL), i.e. a resolution-based method,
    decides SAT in polynomial time. (Expected to die on Tseitin, bit PHP and random 3-CNF:
    resolution lower bounds are known for all three.)"""
    with Solver(name='cadical153', bootstrap_with=inst['clauses']) as s:
        ok = s.solve(); steps.tick(s.accum_stats().get('conflicts', 0))
        return ('sat', s.get_model()) if ok else ('unsat', None)


def recover_xors(clauses, max_k=6):
    """Standard XOR recovery: a set of 2^(k-1) clauses over the same k variables that forbids
    exactly the assignments of one parity is the parity constraint itself. Returns
    (xors, leftover_clauses)."""
    groups = {}
    for c in clauses:
        groups.setdefault(tuple(sorted(abs(l) for l in c)), []).append(c)
    xors, rest = [], []
    for vs, cs in groups.items():
        k = len(vs)
        if 1 < k <= max_k and len(set(vs)) == k and len(cs) == 2 ** (k - 1):
            # a clause forbids the assignment that falsifies it: var v is True iff it appears negated
            pars = {sum(1 for l in c if l < 0) % 2 for c in cs}
            distinct = {tuple(sorted(c)) for c in cs}
            if len(pars) == 1 and len(distinct) == len(cs):
                bad = pars.pop()                  # forbidden parity of the number of True variables
                xors.append((list(vs), 1 - bad)); continue
        rest += cs
    return xors, rest


def _cms(inst, steps, native_xors, extra_clauses=False):
    limit = 64
    while True:
        s = pycryptosat.Solver(confl_limit=limit)
        if native_xors and inst.get('xors') is not None:
            for vs, rhs in inst['xors']:
                s.add_xor_clause(vs, bool(rhs))
            if extra_clauses:
                s.add_clauses(inst['clauses'])
        else:
            xs, rest = recover_xors(inst['clauses'])   # parity recovery from plain CNF
            for vs, rhs in xs:
                s.add_xor_clause(vs, bool(rhs))
            if rest:
                s.add_clauses(rest)
        ok, model = s.solve()
        if ok is not None:
            steps.tick(limit)               # charge the final budget in full
            if ok:
                return 'sat', [v if model[v] else -v for v in range(1, len(model))]
            return 'unsat', None
        steps.tick(limit); limit *= 2       # doubling restarts: we charge every budget (2B-64 total); NOT a bound on conflicts performed


def cdcl_parity(inst, steps):
    """CLAIM under test (OpenGoat L-alg-001, attempt 3): clause learning combined with
    Gaussian elimination over parities decides SAT in polynomial time. Implementation:
    standard XOR recovery from the CNF (recover_xors), then CryptoMiniSat with the recovered
    parity constraints (Gauss-Jordan) plus the remaining clauses. Steps = cumulative conflict BUDGETS charged by doubling
    restarts; not an estimate of conflicts actually performed, and excludes Gauss-Jordan work."""
    return _cms(inst, steps, native_xors=False)


def cdcl_parity_native(inst, steps):
    """Same as cdcl_parity, but parity constraints are handed over natively when the family
    provides them (best case for parity reasoning)."""
    return _cms(inst, steps, native_xors=True)


def propagation_only(inst, steps):
    """CLAIM (a typical 'fast' heuristic): unit propagation plus failed-literal probing finds
    a contradiction in every unsatisfiable formula; otherwise answer SAT. Polynomial time."""
    clauses = inst['clauses']; n = inst['nvars']

    def propagate(assign):
        changed = True
        while changed:
            changed = False
            for c in clauses:
                steps.tick()
                if any(assign.get(abs(l)) == (l > 0) for l in c):
                    continue
                free = [l for l in c if abs(l) not in assign]
                if not free:
                    return False
                if len(free) == 1:
                    assign[abs(free[0])] = free[0] > 0; changed = True
        return True
    base = {}
    if not propagate(base):
        return 'unsat', None
    progress = True
    while progress:
        progress = False
        for v in range(1, n + 1):
            if v in base:
                continue
            for val in (True, False):
                trial = dict(base); trial[v] = val
                if not propagate(trial):
                    base[v] = not val; progress = True
                    if not propagate(base):
                        return 'unsat', None
                    break
    return 'sat', None


def derive_parities(clauses, width, steps, max_sets=200000, info=None):
    """SH2 (proposed by ChatGPT, sat review round 1): bounded-width SEMANTIC parity extraction.
    For each small variable window S (|S| <= width) that is a union of overlapping clauses,
    take the clauses inside S, enumerate S's local satisfying assignments, and keep every
    parity equation that holds on all of them. Sound: a parity that holds on every local
    model holds on every global model. Returns (rows, local_unsat), rows = [(var_bitmask, rhs)].
    Completeness (ChatGPT, round 2): when NOT truncated, Gaussian closure of the rows equals
    that of exhaustive all-subsets extraction (local models factor over connected components).
    `info['truncated']` reports whether the window cap was hit (SH4); the cap is enforced at
    insertion. An empty clause is an immediate contradiction (SH5)."""
    if info is None:
        info = {}
    info['truncated'] = False
    if any(len(cl) == 0 for cl in clauses):
        return [], True                                     # SH5: empty clause
    by_var = {}
    for i, cl in enumerate(clauses):
        for l in cl:
            by_var.setdefault(abs(l), []).append(i)
    vsets = [frozenset(abs(l) for l in cl) for cl in clauses]
    windows, frontier = set(), []
    for s in vsets:
        if len(s) <= width and s not in windows:
            if len(windows) >= max_sets:
                info['truncated'] = True; break
            windows.add(s); frontier.append(s)
    while frontier and not info['truncated']:
        nxt = []
        for S in frontier:
            for v in S:
                for i in by_var.get(v, ()):
                    U = S | vsets[i]
                    if len(U) <= width and U not in windows:
                        if len(windows) >= max_sets:          # SH4: cap enforced at insertion
                            info['truncated'] = True; break
                        windows.add(U); nxt.append(U)
                if info['truncated']: break
            if info['truncated']: break
        frontier = nxt
    info['windows'] = len(windows)
    rows = set()
    for S in windows:
        vs = sorted(S); pos = {v: j for j, v in enumerate(vs)}; k = len(vs)
        local = [cl for i in set(i for v in vs for i in by_var.get(v, ())) for cl in [clauses[i]] if vsets[i] <= S]
        sols = []
        for a in range(1 << k):
            steps.tick(len(local))
            if all(any(((a >> pos[abs(l)]) & 1) == (l > 0) for l in cl) for cl in local):
                sols.append(a)
        if not sols:
            return [], True                                 # a window with no local model: UNSAT
        for mask in range(1, 1 << k):
            par = {bin(a & mask).count('1') & 1 for a in sols}
            if len(par) == 1:
                rows.add((sum(1 << (vs[j] - 1) for j in range(k) if mask >> j & 1), par.pop()))
    return sorted(rows), False


def gauss_gf2(rows, steps):
    """Row-reduce parity equations over GF(2). Returns (basis, contradiction)."""
    basis = {}
    for m, b in rows:
        while m:
            top = m.bit_length()
            if top not in basis:
                basis[top] = (m, b); break
            q, c = basis[top]; m ^= q; b ^= c; steps.tick()
        else:
            if b:
                return list(basis.values()), True           # derived 0 = 1
    return list(basis.values()), False


def semantic_parity(inst, steps, width=4):
    """CLAIM under test (strengthened candidate 3, ChatGPT's SH2): derive every parity implied
    inside windows of `width` variables, combine them by Gaussian elimination (UNSAT on 0 = 1),
    then run parity-aware CDCL (CryptoMiniSat) on the clauses plus the derived parities.
    Polynomial extraction for fixed width; the CDCL fallback is not polynomial."""
    rows, local_unsat = derive_parities(inst['clauses'], width, steps)
    if local_unsat:
        return 'unsat', None
    basis, contra = gauss_gf2(rows, steps)
    if contra:
        return 'unsat', None
    xs = [([v + 1 for v in range(m.bit_length()) if m >> v & 1], b) for m, b in basis]
    return _cms(dict(inst, xors=xs + (recover_xors(inst['clauses'])[0])), steps, native_xors=True, extra_clauses=True)


CANDIDATES = dict(semantic_parity=semantic_parity, propagation_only=propagation_only, cdcl_resolution=cdcl_resolution,
                  cdcl_parity=cdcl_parity, cdcl_parity_native=cdcl_parity_native)
