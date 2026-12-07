"""Translate an ordinary (tree-like, DPLL-derived) resolution refutation into a syntactic
R(lin) refutation, as a validation of the checker and a size baseline. Each resolution step on
variable v: weaken both parents so the literal comes first, combine (v = 0) - (v = 1) giving
(0 = -1) :: rest, simplify it away, then weaken to drop duplicate equations."""
from reslin_syn import lit_eq, check, is_refutation, size, bphp


def dpll_refutation(F):
    """Tree-like resolution refutation of UNSAT clause set F via DPLL. Returns list of
    (clause, ('ax',) | ('res', i, j, var))."""
    proof = []; idx = {}
    def add(c, just):
        proof.append((c, just)); return len(proof) - 1
    def solve(assign):
        # find a clause falsified by assign
        for c in F:
            if all(((v, not b) in assign) for v, b in c):
                key = ('ax', c)
                if key not in idx: idx[key] = add(c, ('ax',))
                return idx[key]
        vars_ = sorted({v for c in F for v, _ in c} - {v for v, _ in assign})
        v = vars_[0]
        i0 = solve(assign | {(v, False)}); i1 = solve(assign | {(v, True)})
        c0, c1 = proof[i0][0], proof[i1][0]
        if (v, True) not in c0: return i0        # v not used: reuse
        if (v, False) not in c1: return i1
        return add(frozenset((c0 - {(v, True)}) | (c1 - {(v, False)})), ('res', i0, i1, v))
    root = solve(frozenset())
    assert proof[root][0] == frozenset()
    return proof


def translate(F, rproof):
    steps = []; where = {}
    for k, (c, just) in enumerate(rproof):
        if just[0] == 'ax':
            steps.append(([lit_eq(l) for l in sorted(c, key=str)], ('ax', c))); where[k] = len(steps) - 1
            continue
        _, i0, i1, v = just
        A, B = steps[where[i0]][0], steps[where[i1]][0]
        eA, eB = lit_eq((v, True)), lit_eq((v, False))
        LA = [eA] + [e for e in A if e != eA]; steps.append((LA, ('weaken', where[i0]))); a = len(steps) - 1
        LB = [eB] + [e for e in B if e != eB]; steps.append((LB, ('weaken', where[i1]))); b = len(steps) - 1
        # (v = 1) - (v = 0) = (0 = 1)
        R = [((), 1)] + LA[1:] + LB[1:]; steps.append((R, ('res', a, b, 1, -1))); r = len(steps) - 1
        S = R[1:]; steps.append((S, ('simp', r))); s = len(steps) - 1
        D = list(dict.fromkeys(S)); steps.append((D, ('weaken', s))); where[k] = len(steps) - 1
    return steps


if __name__ == '__main__':
    import time
    for l in (1, 2):
        m = 2 ** l + 1; F = bphp(m, l); t0 = time.time()
        rp = dpll_refutation(F); steps = translate(F, rp)
        lines = check(F, steps)
        print(f'BPHP l={l} ({m} pigeons, {m*l} vars, {len(F)} clauses): resolution steps {len(rp)}, '
              f'R(lin) lines {len(steps)}, refutation={[] in lines}, resLinQSize={size(lines, m*l)} ({time.time()-t0:.1f}s)')
    # the checker must REJECT broken proofs
    F = bphp(3, 1); steps = translate(F, dpll_refutation(F))
    bad = list(steps); L, j = bad[-1]; bad[-1] = (L + [((), 5)], j)      # sneak an extra equation into a weaken step... allowed (weakening may add)
    bad2 = list(steps); k = next(i for i, s in enumerate(steps) if s[1][0] == 'res'); L, j = bad2[k]; bad2[k] = (L, ('res', j[1], j[2], 2, -1))
    try:
        check(F, bad2); print('ERROR: checker accepted a wrong resolution coefficient')
    except Exception as e:
        print('checker correctly rejects a forged step:', e)
