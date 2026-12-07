"""Exact checker for OpenGoat's syntactic R(lin) over the integers (L-alg-006),
transcribed from lean/PEqualNP/Defs/SearchQSyn.lean and SearchQ.lean (open-goat/pequalnp-proofs).

Representation (OLDEST line first here; Lean lists newest first, which is only an order flip):
  equation  = (coeffs, rhs), coeffs a dict var -> nonzero int (zero coefficients omitted, so two
              equations are equal exactly when Lean's (V -> Z) x Z pairs are equal)
  line      = list of equations (a disjunction; [] is the empty line = false)
  step      = (line, justification), justification one of
     ('ax', clause)               line has exactly the equations of the clause's literals
     ('bool', v)                  line = [v = 0, v = 1]   (Lean order: litQEq (v,false), litQEq (v,true))
     ('res', i, j, alpha, beta)   line = [alpha*first(L_i) + beta*first(L_j)] + rest(L_i) + rest(L_j)
     ('weaken', i)                every equation of L_i occurs in the line
     ('simp', i)                  line = L_i with equations (0 = c), c != 0, removed (order kept)
Size (resLinQSize): per line 1 + sum over equations of
     1 + sum_{v in V} Nat.size |coeff_v| + Nat.size |rhs|     (Nat.size x = bit length; size 0 = 0)
A clause is a set of literals (var, bool); literal (v, True) reads v = 1, (v, False) reads v = 0.
"""


def eq_norm(coeffs, rhs):
    return (tuple(sorted((v, c) for v, c in coeffs.items() if c != 0)), rhs)


def lit_eq(lit):
    v, b = lit
    return eq_norm({v: 1}, 1 if b else 0)


def combine(e1, e2, a, b):
    d = {}
    for v, c in e1[0]:
        d[v] = d.get(v, 0) + a * c
    for v, c in e2[0]:
        d[v] = d.get(v, 0) + b * c
    return eq_norm(d, a * e1[1] + b * e2[1])


class ProofError(Exception):
    """Raised for any rule violation. (Explicit exceptions, not asserts: python -O strips asserts.)"""


def _require(cond, msg):
    if not cond:
        raise ProofError(msg)


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _valid_eq(e, domain):
    """A canonical equation over the declared variable domain: (sorted tuple of (var, nonzero
    int) with unique vars, int rhs)."""
    if not (isinstance(e, tuple) and len(e) == 2 and isinstance(e[0], tuple) and _is_int(e[1])):
        return False
    if not all(isinstance(p, tuple) and len(p) == 2 for p in e[0]):   # RL7: structure checked first
        return False
    vs = [p[0] for p in e[0]]
    try:
        ordered = list(e[0]) == sorted(e[0])
    except TypeError:
        return False
    return (all(_is_int(p[1]) and p[1] != 0 and p[0] in domain for p in e[0])
            and len(set(vs)) == len(vs) and ordered)


def check(formula, steps, domain=None):
    """Raises ProofError naming the step if any step breaks a rule. formula: clauses
    (iterables of (var, bool) literals). domain: the finite variable set V (default: the
    formula's variables), enforced for every equation and Boolean axiom (review RL3).
    Returns the list of lines."""
    F = {frozenset(c) for c in formula}
    for C in F:
        _require(all(isinstance(l, tuple) and len(l) == 2 and isinstance(l[1], bool) for l in C), 'formula literal is not (var, bool)')
    if domain is None:
        domain = {v for C in F for v, _ in C}
    domain = set(domain)
    _require(all(v in domain for C in F for v, _ in C), 'formula uses a variable outside the domain')
    lines = []

    def idx(i, k):                                    # review RL2: 0 <= i < k, ints only
        _require(_is_int(i) and 0 <= i < k, f'step {k}: bad line index {i!r}')
        return i
    for k, (L, just) in enumerate(steps):
        L = list(L); kind = just[0]
        _require(all(_valid_eq(e, domain) for e in L), f'step {k}: malformed equation or variable outside the domain')
        if kind == 'ax':
            C = frozenset(just[1])
            _require(C in F, f'step {k}: clause not in formula')
            _require(set(L) == {lit_eq(l) for l in C}, f'step {k}: axiom line does not match its clause')
        elif kind == 'bool':
            v = just[1]
            _require(v in domain, f'step {k}: Boolean axiom on a variable outside the domain')
            _require(L == [lit_eq((v, False)), lit_eq((v, True))], f'step {k}: bad Boolean axiom')
        elif kind == 'res':
            i, j, a, b = just[1:]
            idx(i, k); idx(j, k)
            _require(_is_int(a) and _is_int(b), f'step {k}: resolution coefficients must be integers')   # review RL1
            Li, Lj = lines[i], lines[j]
            _require(bool(Li) and bool(Lj), f'step {k}: res needs two nonempty lines')
            _require(L == [combine(Li[0], Lj[0], a, b)] + Li[1:] + Lj[1:], f'step {k}: bad resolution line')
        elif kind == 'weaken':
            i = idx(just[1], k)
            _require(all(e in L for e in lines[i]), f'step {k}: weakening drops an equation')
        elif kind == 'simp':
            i = idx(just[1], k)
            _require(L == [e for e in lines[i] if not (e[0] == () and e[1] != 0)], f'step {k}: bad simplification')
        else:
            raise ProofError(f'step {k}: unknown rule {kind}')
        lines.append(L)
    return lines


def is_refutation(formula, steps, domain=None):
    lines = check(formula, steps, domain)
    return [] in lines


def nat_size(x):
    return abs(x).bit_length()


def size(lines, nvars):
    """resLinQSize. Zero coefficients contribute Nat.size 0 = 0, so only nonzero ones count;
    nvars is kept for clarity (the sum runs over all of V)."""
    return sum(1 + sum(1 + sum(nat_size(c) for _, c in e[0]) + nat_size(e[1]) for e in L) for L in lines)


def bphp(m, l):
    """BPHP m l from ProofComplexityBit.lean: variables (i, b); for pigeons i != i' and hole alpha,
    the clause {((i,b), not alpha_b)} U {((i',b), not alpha_b)}: some bit differs from alpha."""
    F = set()
    for i in range(m):
        for i2 in range(m):
            if i == i2:
                continue
            for a in range(2 ** l):
                al = [(a >> b) & 1 == 1 for b in range(l)]
                F.add(frozenset([((i, b), not al[b]) for b in range(l)] + [((i2, b), not al[b]) for b in range(l)]))
    return F
