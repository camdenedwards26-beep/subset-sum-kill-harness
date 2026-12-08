"""Count-indexed refutation of BPHP in resolution + symmetry (renaming) rule, built and checked.

Variables x[p][b] (pigeon p, bit b; b = l-1 is the top bit). Literal ((p,b), v) means "x[p][b] = v"; a clause is a set of
literals (true if any literal is true). BPHP axiom (pigeons i<j, hole h): {((i,b), not h_b)} U {((j,b), not h_b)}.
Symmetries of BPHP (map axioms to axioms): any permutation of pigeons, and flipping the value of a bit position b for all
pigeons (relabeling holes). RENAME rule: from clause C derive sigma(C) for such a symmetry sigma.

Canonical lemma L_d (level d, k = N >> (d+1), pigeons 0..2k, top d bits all 0):
   L_d = { ((p,b), True) : p <= 2k, b in top d bits }      ("some pigeon among 0..2k has a top-d bit equal to 1")
L_l is the axiom for pigeons 0,1 and hole 0. L_0 is the empty clause.
Derivation of L_d over bit beta = l-1-d with count-indexed nodes N(a,b), a,b <= k:
   N(a,b) = L_d  U  {((p,beta),True) : p < a}  U  {((p,beta),False) : a <= p < a+b}
   N(k+1,b) := L_{d+1} (pigeons 0..k already share beta=0)            [a subset of the intended clause]
   N(a,k+1) := rename(L_{d+1}: pigeons 0..k -> a..a+k, flip beta)    [pigeons a..a+k share beta=1]
   N(a,b)   := resolve( rename(N(a+1,b): pigeon a -> q, a+1..a+b -> a..a+b-1),  N(a,b+1) ) on (q,beta), q = a+b
Root N(0,0) = L_d. Lines: about sum_d (k_d+1)^2 nodes, each 1 resolution + at most 1 rename."""
import sys, time


def build(l):
    N = 2 ** l; m = N + 1; lines = []   # (clause, rule, args)
    def add(c, rule, *args):
        lines.append((frozenset(c), rule, args)); return len(lines) - 1
    top = lambda d: [l - 1 - t for t in range(d)]
    # base L_l: axiom for pigeons 0,1 and hole 0
    Lidx = {l: add({((0, b), True) for b in range(l)} | {((1, b), True) for b in range(l)}, 'ax')}
    for d in range(l - 1, -1, -1):
        k = N >> (d + 1); beta = l - 1 - d; child = Lidx[d + 1]
        node = {}
        for a in range(k + 1, -1, -1):
            for b in range(k + 1, -1, -1):
                if a == k + 1 and b == k + 1: continue
                if a == k + 1:
                    node[(a, b)] = child; continue
                if b == k + 1:
                    perm = {p: p for p in range(m)}
                    src = list(range(0, k + 1)); dst = list(range(a, a + k + 1))
                    # permutation mapping src -> dst, completing the rest arbitrarily but bijectively
                    perm = complete_perm(dict(zip(src, dst)), m)
                    node[(a, b)] = add(rename(lines[child][0], perm, {beta}), 'ren', child, tuple(sorted(perm.items())), (beta,))
                    continue
                q = a + b
                mp = {a: q}; mp.update({a + 1 + i: a + i for i in range(b)})
                perm = complete_perm(mp, m)
                c0 = node[(a + 1, b)]
                if any(perm[p] != p for p in perm):
                    c0 = add(rename(lines[c0][0], perm, set()), 'ren', c0, tuple(sorted(perm.items())), ())
                c1 = node[(a, b + 1)]
                piv = (q, beta)
                C0, C1 = lines[c0][0], lines[c1][0]
                assert (piv, True) in C0 and (piv, False) in C1, (d, a, b)
                node[(a, b)] = add((C0 - {(piv, True)}) | (C1 - {(piv, False)}), 'res', c0, c1, piv)
        Lidx[d] = node[(0, 0)]
    return lines, Lidx[0]


def complete_perm(partial, m):
    used_dst = set(partial.values()); free_dst = [p for p in range(m) if p not in used_dst]
    perm = dict(partial); it = iter(free_dst)
    for p in range(m):
        if p not in perm: perm[p] = next(it)
    assert sorted(perm.values()) == list(range(m))
    return perm


def rename(C, perm, flips):
    return frozenset(((perm[p], b), (not v) if b in flips else v) for (p, b), v in C)


def is_axiom(C, l, m):
    pig = {}
    for (p, b), v in C: pig.setdefault(p, {})[b] = v
    if len(pig) != 2: return False
    (i, A), (j, B) = sorted(pig.items())
    return len(A) == l and len(B) == l and A == B and 0 <= i < j < m   # same hole h with h_b = not v


def check(lines, root, l):
    """Independent checker: every line is an axiom, a resolvent, or a symmetric image of an earlier line."""
    m = 2 ** l + 1
    for idx, (C, rule, args) in enumerate(lines):
        if rule == 'ax':
            assert is_axiom(C, l, m), idx
        elif rule == 'res':
            i, j, piv = args; assert i < idx and j < idx
            A, B = lines[i][0], lines[j][0]
            assert (piv, True) in A and (piv, False) in B, idx
            assert C == (A - {(piv, True)}) | (B - {(piv, False)}), idx
        elif rule == 'ren':
            i, perm, flips = args; assert i < idx
            perm = dict(perm); assert sorted(perm) == list(range(m)) and sorted(perm.values()) == list(range(m)), idx
            assert all(0 <= b < l for b in flips)
            assert C == rename(lines[i][0], perm, set(flips)), idx
        else:
            raise AssertionError(rule)
    assert lines[root][0] == frozenset(), 'root is not the empty clause'
    return True


if __name__ == '__main__':
    print(" N | lines | resolutions | renames | literals (total size) | max clause | checked | secs")
    for l in map(int, sys.argv[1:] or ['1', '2', '3', '4', '5', '6', '7']):
        t = time.time(); lines, root = build(l); ok = check(lines, root, l)
        size = sum(len(c) for c, _, _ in lines); mx = max(len(c) for c, _, _ in lines)
        nres = sum(r == 'res' for _, r, _ in lines); nren = sum(r == 'ren' for _, r, _ in lines)
        print(f" {2**l} | {len(lines):,} | {nres:,} | {nren:,} | {size:,} | {mx} | {ok} | {time.time()-t:.1f}", flush=True)
