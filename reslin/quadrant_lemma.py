"""Small, checkable fact about the conditional-counting obstacle (not a proof-size bound).

Claim 1 (separable forms are blind to quadrant counts). Take two pigeons with two bits each.
Configurations P = {(1,1), (0,0)} and Q = {(1,0), (0,1)} have different numbers of pigeons in
quadrant (1,1): one vs zero. Every SYMMETRIC separable linear form g = f(pigeon_1) + f(pigeon_2),
with f(a, b) = alpha*a + beta*b + gamma the SAME affine function for every pigeon, takes equal
values on P and Q: f(1,1)+f(0,0) = alpha+beta+2gamma = f(1,0)+f(0,1). So no collection of such
'count-style' forms (the kind the range-line method builds) can tell P from Q, and none of
them determines the quadrant count.

Claim 2 (non-symmetric forms escape it). If pigeon 1 and pigeon 2 get different coefficients,
a single linear form can separate P from Q (e.g. x_(2,0) alone). R(lin) lines may use such
forms. So Claim 1 is NOT a lower bound for R(lin). It only says that counting conditional
occupancy must use pigeon-specific coefficients, which is where the 2^N subset information
tends to come back in.
"""
from itertools import product
import random

P = [(1, 1), (0, 0)]; Q = [(1, 0), (0, 1)]
quad = lambda cfg: sum(1 for a, b in cfg if a == 1 and b == 1)
assert quad(P) == 1 and quad(Q) == 0
r = random.Random(0); checked = 0
for _ in range(20000):
    al, be, ga = (r.randint(-50, 50) for _ in range(3))
    f = lambda a, b: al * a + be * b + ga
    for cP, cQ in ((P, Q), (P, Q[::-1]), (P[::-1], Q)):          # every pairing of pigeons
        assert sum(f(*c) for c in cP) == sum(f(*c) for c in cQ)
    checked += 1
# Claim 2: a pigeon-specific form separates them
g = lambda cfg: cfg[1][1]                                           # bit 0 of pigeon 2
assert g(P) != g(Q)
print(f'Claim 1 checked on {checked:,} random symmetric affine forms (every pigeon pairing): never separates P from Q.')
print('Claim 2: a pigeon-specific form (bit 0 of pigeon 2) does separate them.')
