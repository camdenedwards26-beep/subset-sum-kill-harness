"""Reusable syntactic R(lin) derivation routines. Every line produced is a real proof step
(ax / bool / res / weaken / simp) recorded for the exact checker, so anything built here is
checked rule by rule. No extension variables, no semantic weakening."""
from reslin_syn import lit_eq, combine, eq_norm


class Proof:
    """intern=True (RL12, proposed by the user via ChatGPT): an identical line is stored once
    and every later request returns the earlier index. Sound: the earlier line is already a
    legal derivation, and rules only ever refer to earlier lines."""
    def __init__(self, intern=False):
        self.steps = []; self.intern = intern; self._seen = {}; self.reused = 0

    def _add(self, line, just):
        line = list(line)
        if self.intern:
            key = tuple(line)
            if key in self._seen:
                self.reused += 1; return self._seen[key]
        self.steps.append((line, just)); i = len(self.steps) - 1
        if self.intern:
            self._seen[tuple(line)] = i
        return i

    def line(self, i):
        return self.steps[i][0]

    def ax(self, clause):
        return self._add([lit_eq(l) for l in sorted(clause, key=str)], ('ax', frozenset(clause)))

    def boolax(self, v):
        return self._add([lit_eq((v, False)), lit_eq((v, True))], ('bool', v))

    def front(self, i, e):
        """Weakening used as reordering: same equations, e first (also drops duplicates)."""
        L = self.line(i); assert e in L
        return self._add([e] + [x for x in dict.fromkeys(L) if x != e], ('weaken', i))

    def res(self, i, j, a, b):
        Li, Lj = self.line(i), self.line(j)
        return self._add([combine(Li[0], Lj[0], a, b)] + Li[1:] + Lj[1:], ('res', i, j, a, b))

    def simp(self, i):
        return self._add([e for e in self.line(i) if not (e[0] == () and e[1] != 0)], ('simp', i))

    def dedupe(self, i):
        return self._add(list(dict.fromkeys(self.line(i))), ('weaken', i))

    # ---- arithmetic routines ------------------------------------------------------------
    def split_on(self, T, e, x, c):
        """In line T, replace equation e = (S = v) by the two equations S + c*x = v and
        S + c*x = v + c (x Boolean). 10 recorded steps (review: not 8):
          T1 = e first;  P = T1 + c*(x=0)  -> (S+cx = v)   :: rest ++ [x=1]
                         Q = T1 + c*(x=1)  -> (S+cx = v+c) :: rest ++ [x=0]
          then resolve P, Q on x: (x=1) - (x=0) = (0 = 1), simplify it away, dedupe."""
        T1 = self.front(T, e)
        B0 = self.boolax(x)                                  # [x=0, x=1]
        B1 = self.front(B0, lit_eq((x, True)))               # [x=1, x=0]
        P = self.res(T1, B0, 1, c); Q = self.res(T1, B1, 1, c)
        P1 = self.front(P, lit_eq((x, True))); Q1 = self.front(Q, lit_eq((x, False)))
        Z = self.res(P1, Q1, 1, -1)                          # first eq: 0 = 1
        return self.dedupe(self.simp(Z))

    def range_line(self, xs, weights):
        """Derive  OR_{v in reachable sums} ( sum_k weights[k]*xs[k] = v )  from Boolean axioms
        only: the possible values of a weighted sum of 0/1 variables. For weights 1,2,4,... this
        is 'H = 0 OR H = 1 OR ... OR H = 2^l - 1' for the hole number H of one pigeon."""
        if not xs or len(xs) != len(weights) or len(set(xs)) != len(xs):   # RL7: no silent zip truncation
            raise ValueError('range_line needs equal-length, nonempty inputs with distinct variables')
        if weights[0] != 1:
            raise ValueError('first weight must be 1 in this simple version')
        T = self.boolax(xs[0])                               # x0 = 0 OR x0 = 1
        for x, c in zip(xs[1:], weights[1:]):
            for e in list(self.line(T)):
                if x not in dict(e[0]):                      # not yet extended by x
                    T = self.split_on(T, e, x, c)
        return T


def H_eq(i, l, v):
    """The equation  sum_b 2^b x_(i,b) = v."""
    return eq_norm({(i, b): 2 ** b for b in range(l)}, v)


# ---- Step B, by ChatGPT (reslin review round 2, RL4 / RL5), adopted ------------------------
from reslin_syn import eq_norm as _eqn


def mismatch(p, i, j, l, a):
    """RL4: from the BPHP clause 'pigeons i, j not both in hole a', derive
    OR_{h != a} (H_i = h)  OR  OR_{h != a} (H_j = h)."""
    C = frozenset(((k, b), not bool(a >> b & 1)) for k in (i, j) for b in range(l))
    t = p.ax(C)
    for v, pol in sorted(C):
        e = lit_eq((v, pol)); k, b = v
        if e not in p.line(t):
            continue
        t = p.front(t, e)
        t = p.dedupe(p.res(t, t, 2 ** b, 0))
        active = {_eqn({v: 2 ** b}, 2 ** b * int(pol))}
        for d in range(l):
            if d == b:
                continue
            nxt = set()
            for z in sorted(active):
                if z not in p.line(t):
                    continue
                t = p.split_on(t, z, (k, d), 2 ** d)
                coeff = dict(z[0]); coeff[k, d] = 2 ** d
                nxt.update(_eqn(coeff, z[1] + r * 2 ** d) for r in (0, 1))
            active = nxt
    goal = [H_eq(k, l, h) for k in (i, j) for h in range(2 ** l) if h != a]
    if not set(p.line(t)) <= set(goal):
        raise ValueError('mismatch produced an unexpected equation')
    return p._add(goal, ('weaken', t))


def clash(p, A, eA, B, eB):
    """Multi-valued resolution: from A containing (H = h) and B containing (H = h'), h != h',
    derive (A - eA) ++ (B - eB): (H = h) - (H = h') is 0 = h - h', simplified away."""
    return p.dedupe(p.simp(p.res(p.front(A, eA), p.front(B, eB), 1, -1)))


def intersect_fast(p, A, B, coeff):
    """RL8, by ChatGPT (reslin round 3), adopted. From A = Ctx_A OR (H in S1) and
    B = Ctx_B OR (H in S2) derive Ctx_A OR Ctx_B OR (H in S1 ∩ S2), where the H equations are
    those with coefficient vector `coeff`. Key idea: to delete one value e of the current T,
    clash e against every S2-only value of a FRESH copy of B while T is held fixed, so
    already-deleted values never come back. At most |S1 \\ S2| * |S2| clashes: polynomial."""
    S = {e for e in p.line(A) if e[0] == coeff}; U = {e for e in p.line(B) if e[0] == coeff}
    T = A
    for e in sorted(S - U):
        V = B
        for f in sorted(U - S):
            V = clash(p, T, e, V, f)
        goal = [z for z in dict.fromkeys(p.line(T) + p.line(B)) if z != e and (z[0] != coeff or z in S - {e})]
        if not set(p.line(V)) <= set(goal):
            raise ValueError('intersect_fast: unexpected equation')
        T = p._add(goal, ('weaken', V)); S.remove(e)
    goal = list(dict.fromkeys(z for z in p.line(A) + p.line(B) if z[0] != coeff or z in S & U))
    if not set(p.line(T)) <= set(goal):
        raise ValueError('intersect_fast: unexpected equation')
    return p._add(goal, ('weaken', T))


def refute_hole_level(l):
    """Complete refutation by a DPLL tree over hole values (RL9: my original single-clash
    combination was wrong for N >= 4 and was rejected by the checker; repaired with
    intersect_fast). Exponential: enumerates ordered assignments."""
    N = 2 ** l; m = N + 1; p = Proof(); E = {}
    R = [p.range_line([(i, b) for b in range(l)], [2 ** b for b in range(l)]) for i in range(m)]
    def node(sigma):
        k = len(sigma); T = R[k]; coeff = H_eq(k, l, 0)[0]
        for h in range(N):
            if h in sigma:
                key = (sigma.index(h), k, h)
                if key not in E:
                    E[key] = mismatch(p, key[0], key[1], l, h)
                child = E[key]
            else:
                child = node(sigma + [h])
            T = intersect_fast(p, T, child, coeff)
        return T
    return p, node([])


def hall_refute(l, intern=False):
    """RL10, by ChatGPT (reslin round 3), adopted: the shared Hall-clause refutation.
    D(S) = OR_{i <= |S|} (H_i not in S): the first |S|+1 pigeons cannot all sit in S. Built
    from D(S - {h}), the exclusion lines and intersect_fast; D(all holes) is the empty line.
    Size 2^N * poly(N): it shares work across subsets instead of orderings, but is still
    exponential. The open problem is to replace the 2^N subset family by counting."""
    from itertools import combinations
    N = 2 ** l; p = Proof(intern=intern); E = {}
    R = [p.range_line([(i, b) for b in range(l)], [2 ** b for b in range(l)]) for i in range(N + 1)]
    D = {frozenset(): R[0]}
    for s in range(1, N + 1):
        for S0 in combinations(range(N), s):
            S = frozenset(S0); T = R[s]
            for h in S0:
                V = D[S - {h}]
                for i in range(s):
                    key = (i, s, h)
                    if key not in E:
                        E[key] = mismatch(p, i, s, l, h)
                    V = intersect_fast(p, V, E[key], H_eq(i, l, 0)[0])
                T = intersect_fast(p, T, V, H_eq(s, l, 0)[0])
            D[S] = T
    return p, D[frozenset(range(N))]
