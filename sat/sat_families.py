"""CNF families with known answers, for killing SAT candidates.

Truth sources, strongest first:
  analytic  - provably UNSAT by a short argument (Tseitin with odd total charge, bit PHP)
  2-solver  - random 3-CNF: CaDiCaL and Glucose must agree (else the instance is dropped)
Each family(size, seed) -> dict(clauses, nvars, truth, source, xors, family, size).
`xors` (when present) lists the same constraints as native parity constraints
[(vars, rhs)], for candidates that accept them.
"""
import itertools, random
from pysat.solvers import Solver


def two_solver_truth(clauses):
    ans = []
    for name in ('cadical153', 'glucose4'):
        with Solver(name=name, bootstrap_with=clauses) as s:
            ans.append('sat' if s.solve() else 'unsat')
    return ans[0] if ans[0] == ans[1] else None


def xor_cnf(vs, rhs):
    """CNF of x_v1 + ... + x_vk = rhs (mod 2): forbid every assignment with the wrong parity."""
    out = []
    for signs in itertools.product((0, 1), repeat=len(vs)):
        if sum(signs) % 2 != rhs:           # assignment 'signs' violates parity -> forbid it
            out.append([(-v if b else v) for v, b in zip(vs, signs)])
    return out


def random_cubic(n, r):
    """Random 3-regular simple graph on n (even) vertices, by pairing with restarts."""
    while True:
        pts = [v for v in range(n) for _ in range(3)]; r.shuffle(pts)
        edges = {tuple(sorted(pts[i:i + 2])) for i in range(0, len(pts), 2)}
        if len(edges) == len(pts) // 2 and all(a != b for a, b in edges):
            return sorted(edges)


def tseitin(n, seed):
    """Tseitin on a random 3-regular graph (an expander with high probability), odd total
    charge. Analytic UNSAT: summing all vertex parities counts every edge twice (= 0), but
    the charges sum to 1. Hard for resolution (Ben-Sasson–Wigderson); EASY for Gaussian
    elimination. This is the CONTROL family for the parity candidate."""
    r = random.Random(f'ts{n}-{seed}'); n += n % 2
    edges = random_cubic(n, r); var = {e: i + 1 for i, e in enumerate(edges)}
    charge = [0] * n; charge[r.randrange(n)] = 1
    clauses, xors = [], []
    for v in range(n):
        vs = [var[e] for e in edges if v in e]
        clauses += xor_cnf(vs, charge[v]); xors.append((vs, charge[v]))
    return dict(clauses=clauses, nvars=len(edges), truth='unsat', source='analytic', xors=xors, family='tseitin', size=n)


def bit_php(l, seed=0):
    """Bit pigeonhole: 2^l + 1 pigeons, 2^l holes, each pigeon names its hole with l bits;
    no two pigeons may name the same hole. Analytic UNSAT (pigeonhole). The family on which
    the preprint arXiv:2609.23015 claims dag-like Res(+) needs exponential size."""
    P, H = 2 ** l + 1, 2 ** l
    var = lambda p, b: p * l + b + 1
    clauses = []
    for p, q in itertools.combinations(range(P), 2):
        for h in range(H):
            # NOT(pigeon p names h AND pigeon q names h)
            c = []
            for b in range(l):
                bit = (h >> b) & 1
                c += [(-var(p, b) if bit else var(p, b)), (-var(q, b) if bit else var(q, b))]
            clauses.append(c)
    return dict(clauses=clauses, nvars=P * l, truth='unsat', source='analytic', xors=None, family='bit_php', size=l)


def random_3cnf_unsat(n, seed):
    """Random 3-CNF at clause density 4.26 (the threshold), resampled until both reference
    solvers agree it is UNSAT. The family on which arXiv:2610.00837 claims dag-like Res(+)
    needs exponential size."""
    r = random.Random(f'r3{n}-{seed}')
    while True:
        cl = [[v * r.choice((1, -1)) for v in r.sample(range(1, n + 1), 3)] for _ in range(round(4.26 * n))]
        if two_solver_truth(cl) == 'unsat':
            return dict(clauses=cl, nvars=n, truth='unsat', source='2-solver', xors=None, family='random_3cnf', size=n)


def random_3cnf_sat(n, seed):
    """Satisfiable control: random 3-CNF below threshold (density 3.5), both solvers say SAT."""
    r = random.Random(f'r3s{n}-{seed}')
    while True:
        cl = [[v * r.choice((1, -1)) for v in r.sample(range(1, n + 1), 3)] for _ in range(round(3.5 * n))]
        if two_solver_truth(cl) == 'sat':
            return dict(clauses=cl, nvars=n, truth='sat', source='2-solver', xors=None, family='random_3cnf_sat', size=n)


FAMILIES = dict(tseitin=tseitin, bit_php=bit_php, random_3cnf=random_3cnf_unsat, random_3cnf_sat=random_3cnf_sat)
