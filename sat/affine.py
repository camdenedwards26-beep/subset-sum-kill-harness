"""Bounded affine-clause saturation: a small, bounded fragment of Res(lin).

A clause is an OR of affine equations over GF(2): (mask, rhs) means XOR of the variables
in `mask` equals rhs. An ordinary literal x_v is (bit v, 1); NOT x_v is (bit v, 0).

Rule (proposed by ChatGPT, sat review round 2), sound for every assignment:
    from  C OR (u = b)  and  D OR (v = c)   derive   C OR D OR (u XOR v = b XOR c)
(if C and D are both false, both equations hold, so their XOR holds). Simplifications:
(0 = 1) is dropped from a clause; a clause containing (0 = 0), or both (m = 0) and
(m = 1), is a tautology and is discarded. Ordinary resolution is the special case
u = v = x_v with b != c.

Bounds (this is what keeps each round polynomial for fixed W, S):
  * at most W equations per clause (disjunction width);
  * each equation in a clause of 2+ equations has at most S variables;
  * single-equation clauses (pure parity facts) have UNBOUNDED support: combining them is
    Gaussian elimination, which is polynomial.
Saturation runs rounds until closure, contradiction (empty clause) or a budget is hit.
Returns 'unsat' (sound), or 'closed' / 'budget' (no conclusion).
"""
from itertools import combinations


def lit_eq(l):
    return (1 << (abs(l) - 1), 1 if l > 0 else 0)


def canon(eqs):
    """Canonical clause, or None if tautological.
    A clause OR_i (f_i = b_i) is false exactly on the affine subspace {x : f_i(x) = 1 - b_i for
    all i}. Row-reducing that system (fully reduced echelon form, unique) gives an equivalent,
    canonical clause: dependent equations vanish (width shrinks), and an inconsistent system
    means the clause can never be false, i.e. a tautology. This is the algebraic simplification
    Res(lin) relies on; without it, bounded-width combination can stall (it did on Tseitin)."""
    piv = {}                                  # pivot bit -> (mask, rhs) of the NEGATED system
    for m, b in eqs:
        r = 1 - b
        for p, (pm, pr) in piv.items():
            if m >> p & 1:
                m ^= pm; r ^= pr
        if m == 0:
            if r == 1:
                return None                   # negated system inconsistent: clause always true
            continue
        p = m.bit_length() - 1
        for q in list(piv):                    # keep fully reduced
            qm, qr = piv[q]
            if qm >> p & 1:
                piv[q] = (qm ^ m, qr ^ r)
        piv[p] = (m, r)
    return frozenset((m, 1 - r) for m, r in piv.values())


def allowed(cl, W, S):
    if len(cl) > W:
        return False
    if len(cl) >= 2 and any(bin(m).count('1') > S for m, _ in cl):
        return False
    return True


def decompositions(cl):
    """All ways to write clause `cl` as  REST OR (f = b)  with f in the span of its equations.
    The clause is false exactly on {x : g(x) = 1 - c for every (g = c) in cl}. Any nonzero
    combination f of those g's has a fixed value on that set; swapping one of the combined
    g's for f gives an equivalent description, so REST = the other rows. (Res(lin) treats such
    rewritings as free; without them bounded combination cannot even derive Tseitin parities.)"""
    rows = [(m, 1 - b) for m, b in cl]                 # the negated (false-set) system
    k = len(rows); out = []
    for T in range(1, 1 << k):
        f = r = 0
        for i in range(k):
            if T >> i & 1:
                f ^= rows[i][0]; r ^= rows[i][1]
        for t in range(k):
            if T >> t & 1:
                rest = [(m, 1 - rr) for j, (m, rr) in enumerate(rows) if j != t]
                out.append(((f, 1 - r), rest))
    return out


def saturate(clauses, W=3, S=3, max_clauses=20000, max_rounds=50, stats=None, span=True):
    st = stats if stats is not None else {}
    db = set()
    for c in clauses:
        cl = canon(lit_eq(l) for l in c)
        if cl is not None:
            if len(cl) == 0:
                st.update(derived=0, rounds=0, result='unsat'); return 'unsat'
            db.add(cl)
    st.update(initial=len(db), derived=0, rounds=0, pair_checks=0, max_support=0)
    frontier = set(db)
    for rnd in range(max_rounds):
        st['rounds'] = rnd + 1
        new = set(); old = list(db)
        dec = {}
        for A in frontier:
            dA = dec.setdefault(A, decompositions(A) if span else [(e, list(A - {e})) for e in A])
            for Bc in old:
                st['pair_checks'] += 1
                dB = dec.setdefault(Bc, decompositions(Bc) if span else [(e, list(Bc - {e})) for e in Bc])
                for e1, restA in dA:
                    for e2, restB in dB:
                        if A is Bc and e1 == e2 and restA == restB:
                            continue
                        m, b = e1[0] ^ e2[0], e1[1] ^ e2[1]
                        cl = canon(restA + restB + [(m, b)])
                        if cl is None or cl in db or cl in new or not allowed(cl, W, S):
                            continue
                        if len(cl) == 0:
                            st['derived'] += len(new) + 1; st['result'] = 'unsat'; return 'unsat'
                        new.add(cl)
                        st['max_support'] = max(st['max_support'], max(bin(x).count('1') for x, _ in cl))
                        if len(db) + len(new) > max_clauses:
                            st['derived'] += len(new); st['result'] = 'budget'; return 'budget'
        if not new:
            st['result'] = 'closed'; return 'closed'
        st['derived'] += len(new); db |= new; frontier = new
    st['result'] = 'budget'
    return 'budget'


# ---------------------------------------------------------------------------
# Semantic affine resolution (v2). A clause is identified with its FALSE SET, an affine
# subspace given by a reduced system {g(x) = r}. For clauses A, B with row spaces RA, RB,
# let U = RA + RB. Weaken A to A'' by also fixing, with B's values, the rows of a complement
# of RA inside U taken from RB (and B to B'' symmetrically). A'' and B'' are cosets of the
# same subspace U-perp, so their union is ONE affine subspace of codimension dim(U) - 1:
# the rows of U that vanish on the difference d of their points, with values read at A''s
# point. Every x falsifying the derived clause falsifies A or B, so it is implied (sound).
# This is pairwise Res(lin) resolution with free rewriting and weakening, in one step.

def _reduce(rows):
    """Reduced echelon form of a list of (mask, rhs); returns (piv dict, consistent)."""
    piv = {}
    for m, r in rows:
        for p, (pm, pr) in piv.items():
            if m >> p & 1:
                m ^= pm; r ^= pr
        if m == 0:
            if r:
                return piv, False
            continue
        p = m.bit_length() - 1
        for q in list(piv):
            qm, qr = piv[q]
            if qm >> p & 1:
                piv[q] = (qm ^ m, qr ^ r)
        piv[p] = (m, r)
    return piv, True


def _point(piv):
    """A point satisfying a consistent reduced system (free variables = 0)."""
    x = 0
    for p, (m, r) in piv.items():
        if r:
            x |= 1 << p
    return x                                  # reduced form: pivot var appears only in its row


def false_rows(cl):
    return [(m, 1 - b) for m, b in cl]


def resolve_affine(A, Bc):
    RA, RB = false_rows(A), false_rows(Bc)
    pa, _ = _reduce(RA); pb, _ = _reduce(RB)
    # complement of RA inside U, taken from RB rows (and vice versa)
    extraA = []; cur = dict(pa)
    for m, r in RB:
        mm = m
        for p, (pm, _) in cur.items():
            if mm >> p & 1:
                mm ^= pm
        if mm:
            extraA.append((m, r)); cur, _ = _reduce(list(cur.values()) + [(m, 0)])
    extraB = []; cur = dict(pb)
    for m, r in RA:
        mm = m
        for p, (pm, _) in cur.items():
            if mm >> p & 1:
                mm ^= pm
        if mm:
            extraB.append((m, r)); cur, _ = _reduce(list(cur.values()) + [(m, 0)])
    A2, okA = _reduce(RA + extraA); B2, okB = _reduce(RB + extraB)
    if not (okA and okB):
        return None
    xa, xb = _point(A2), _point(B2); d = xa ^ xb
    if d == 0:
        return None                           # same set: nothing new
    U = [m for m, _ in A2.values()]
    # rows of U vanishing on d: take a basis of U, fix one row with g(d)=1, add it to the others with g(d)=1
    odd = [m for m in U if bin(m & d).count('1') & 1]
    keep = [m for m in U if not bin(m & d).count('1') & 1]
    if odd:
        h = odd[0]; keep += [m ^ h for m in odd[1:]]
    newrows = [(m, bin(m & xa).count('1') & 1) for m in keep]
    piv, ok = _reduce(newrows)
    if not ok:
        return None
    return frozenset((m, 1 - r) for m, r in piv.values())


def saturate_v2(clauses, W=3, S=None, max_clauses=20000, max_rounds=50, stats=None):
    """Saturation with resolve_affine. Width = codimension of the false set <= W. Optional
    support bound S on clauses of width >= 2 (pure equations unbounded)."""
    st = stats if stats is not None else {}
    db = set()
    for c in clauses:
        cl = canon(lit_eq(l) for l in c)
        if cl is not None:
            if len(cl) == 0:
                st.update(result='unsat', derived=0); return 'unsat'
            db.add(cl)
    st.update(initial=len(db), derived=0, rounds=0, pair_checks=0, max_support=0)
    frontier = set(db)
    for rnd in range(max_rounds):
        st['rounds'] = rnd + 1; new = set(); old = list(db)
        for A in frontier:
            for Bc in old:
                st['pair_checks'] += 1
                K = resolve_affine(A, Bc)
                if K is None or K in db or K in new or len(K) > W:
                    continue
                if S is not None and len(K) >= 2 and any(bin(m).count('1') > S for m, _ in K):
                    continue
                if len(K) == 0:
                    st['derived'] += len(new) + 1; st['result'] = 'unsat'; return 'unsat'
                new.add(K); st['max_support'] = max(st['max_support'], max(bin(m).count('1') for m, _ in K))
                if len(db) + len(new) > max_clauses:
                    st['derived'] += len(new); st['result'] = 'budget'; return 'budget'
        if not new:
            st['result'] = 'closed'; return 'closed'
        st['derived'] += len(new); db |= new; frontier = new
    st['result'] = 'budget'; return 'budget'


def saturate_v3(clauses, W=3, max_clauses=20000, stats=None):
    # SH9: max_clauses here counts DERIVED clauses, checked before admission (same as the others)
    """Narrowest-first saturation with resolve_affine (same sound rule as v2). Every derived
    single-equation clause (a pure parity fact) also goes into a GF(2) basis, which reports
    0 = 1 as soon as the facts are inconsistent. Returns 'unsat' | 'closed' | 'budget'."""
    import heapq
    st = stats if stats is not None else {}
    db = set(); heap = []; basis = {}
    def add_fact(m, b):                       # GF(2) basis of pure equations; True on 0 = 1
        r = 1 - b                             # stored as false-set rows; fact is m = b
        while m:
            p = m.bit_length() - 1
            if p not in basis:
                basis[p] = (m, b); return False
            qm, qb = basis[p]; m ^= qm; b ^= qb
        return b == 1
    def push(cl):
        db.add(cl); heapq.heappush(heap, (len(cl), len(db), cl))
        if len(cl) == 1:
            (m, b), = cl
            return add_fact(m, b)
        return False
    for c in clauses:
        cl = canon(lit_eq(l) for l in c)
        if cl is None:
            continue
        if len(cl) == 0 or push(cl):
            st.update(result='unsat', derived=0); return 'unsat'
    st.update(initial=len(db), derived=0, pair_checks=0)
    done = []
    while heap:
        _, _, A = heapq.heappop(heap); done.append(A)
        for Bc in done:
            st['pair_checks'] += 1
            K = resolve_affine(A, Bc)
            if K is None or K in db or len(K) > W:
                continue
            if len(K) and st['derived'] >= max_clauses:
                st['result'] = 'budget'; return 'budget'
            st['derived'] += 1
            if len(K) == 0 or push(K):
                st['result'] = 'unsat'; return 'unsat'
    st['result'] = 'closed'; return 'closed'


# ---------------------------------------------------------------------------
# Round-3 additions (ChatGPT review): clean resolution baseline, alternative resolvents
# (SH7), explicit budgets (SH8), and GAUSSIAN SUBSTITUTION.
#
# Budget convention (SH8): W bounds DERIVED clauses only; input clauses may be wider.
# `max_derived` counts derived clauses only (the input database is not capped).

def resolution_saturate(clauses, W=3, max_derived=20000, stats=None):
    """Clean baseline: ordinary Boolean resolution, narrowest-first, resolvents of width <= W.
    Clauses are sets of literals; no parity reasoning of any kind."""
    import heapq
    st = stats if stats is not None else {}
    db = set(); heap = []; done = []
    for c in clauses:
        cl = frozenset(c)
        if any(-l in cl for l in cl):
            continue
        if not cl:
            st.update(result='unsat', derived=0); return 'unsat'
        if cl not in db:
            db.add(cl); heapq.heappush(heap, (len(cl), len(db), cl))
    st.update(initial=len(db), derived=0, pair_checks=0)
    while heap:
        _, _, A = heapq.heappop(heap); done.append(A)
        for B in done:
            st['pair_checks'] += 1
            for l in A:
                if -l in B:
                    R = (A - {l}) | (B - {-l})
                    if len(R) > W or any(-x in R for x in R) or R in db:
                        continue
                    if not R:
                        st['derived'] += 1; st['result'] = 'unsat'; return 'unsat'
                    if st['derived'] >= max_derived:          # SH9: checked before admitting
                        st['result'] = 'budget'; return 'budget'
                    st['derived'] += 1
                    db.add(R); heapq.heappush(heap, (len(R), len(db), R))
    st['result'] = 'closed'; return 'closed'


def alt_resolvents(A, Bc, W):
    """SH7: extra resolvents from the general XOR-combination rule over all equivalent forms
    (decompositions), keeping only those of width <= W. Sound: each is C OR D OR (f+g = b+c)."""
    out = set()
    for e1, ra in decompositions(A):
        for e2, rb in decompositions(Bc):
            K = canon(ra + rb + [(e1[0] ^ e2[0], e1[1] ^ e2[1])])
            if K is not None and len(K) <= W:
                out.add(K)
    return out


class Facts:
    """Fully reduced GF(2) basis of unconditional parity facts (mask = rhs)."""
    def __init__(self):
        self.piv = {}

    def reduce(self, m, b):
        for p, (pm, pb) in self.piv.items():
            if m >> p & 1:
                m ^= pm; b ^= pb
        return m, b

    def add(self, m, b):
        """Returns 'new', 'known' or 'contradiction'."""
        m, b = self.reduce(m, b)
        if m == 0:
            return 'contradiction' if b else 'known'
        p = m.bit_length() - 1
        for q in list(self.piv):
            qm, qb = self.piv[q]
            if qm >> p & 1:
                self.piv[q] = (qm ^ m, qb ^ b)
        self.piv[p] = (m, b)
        return 'new'


def substitute(cl, facts):
    """GAUSSIAN SUBSTITUTION: rewrite each equation of a clause modulo the known facts.
    Sound because the facts are implied by the formula. An equation that becomes 0 = 1 is
    dropped (it can never hold); 0 = 0 makes the whole clause true (returns None)."""
    return canon(facts.reduce(m, b) for m, b in cl)


def saturate_subst(clauses, W=3, max_derived=20000, alt=False, stats=None):
    """Affine saturation (resolve_affine, narrowest-first) WITH Gaussian substitution: every
    time a new unconditional fact is learned, the WHOLE database is rewritten modulo all
    facts, so clauses shrink, vanish (satisfied) or turn into new facts. Optional `alt`
    adds SH7's alternative resolvents. Returns 'unsat' | 'closed' | 'budget'."""
    import heapq
    st = stats if stats is not None else {}
    st.update(derived=0, pair_checks=0, substitutions=0, facts=0, satisfied_removed=0)
    facts = Facts(); db = set(); heap = []; done = []; dirty = []; seq = [0]   # SH10: deterministic order

    def learn(cl):
        """Insert a (substituted) clause; returns True on contradiction."""
        if cl is None or cl in db:
            return False
        if len(cl) == 0:
            return True
        if len(cl) == 1:
            (m, b), = cl
            r = facts.add(m, b)
            if r == 'contradiction':
                return True
            if r == 'new':
                st['facts'] += 1; dirty.append(1)
            return False
        db.add(cl); seq[0] += 1; heapq.heappush(heap, (len(cl), seq[0], cl))
        return False

    def resimplify():
        """Rewrite every stored clause modulo the facts (the step you prioritized)."""
        nonlocal db, done
        while dirty:
            dirty.clear(); st['substitutions'] += 1
            old = list(db); db = set(); newdone = []
            for cl in old:
                s = substitute(cl, facts)
                if s is None:
                    st['satisfied_removed'] += 1; continue
                if learn(s):
                    return True
            done = [c for c in (substitute(c, facts) for c in done) if c is not None and len(c) >= 2 and c in db]
        return False

    for c in clauses:
        if learn(canon(lit_eq(l) for l in c)):
            st['result'] = 'unsat'; return 'unsat'
    if resimplify():
        st['result'] = 'unsat'; return 'unsat'
    st['initial'] = len(db)
    while heap:
        _, _, A = heapq.heappop(heap)
        if A not in db:
            continue                             # removed or rewritten by substitution
        done.append(A)
        for Bc in list(done):
            st['pair_checks'] += 1
            cands = set()
            K = resolve_affine(A, Bc)
            if K is not None:
                cands.add(K)
            if alt:
                cands |= alt_resolvents(A, Bc, W)
            for K in cands:
                K = substitute(K, facts)
                if K is None or K in db or len(K) > W:
                    continue
                if len(K) and st['derived'] >= max_derived:   # SH9: checked before admitting
                    st['result'] = 'budget'; return 'budget'
                st['derived'] += 1
                if learn(K) or resimplify():
                    st['result'] = 'unsat'; return 'unsat'
            if A not in db:
                break
    st['result'] = 'closed'; return 'closed'
