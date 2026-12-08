"""Cost of eliminating auxiliary membership variables from the aggregate lines the count-indexed proof needs.
Extended line (with aux m_i = [pigeon i has the d-bit prefix]):  OR_{c<=tau} (sum_i m_i = c)   -> width tau+1.
Original variables: m_i = 1 iff r_i = d, where r_i = sum of the d prefix-match literals (linear in x).
 (1) Generic elimination (big-M digits: sum_i M^i r_i = V lists every allowed vector of r's): exact equation count.
 (2) Best known original-variable widths (rounds 3, 9) and the proved floor 2(tau+1).
 (3) Exact-count version (sum_i m_i = c as one linear form): level-2 lemma gives >= 2^floor(k/2) values."""
import math
print("level-1 quarter line in an N-hole problem: k = N/2+1 pigeons, d = 2 prefix bits, tau = N/4")
print(f"{'N':>5} {'k':>4} {'tau':>4} | {'extended width':>14} | {'generic elimination':>20} | {'floor 2(tau+1)':>14} | {'exact count >= 2^(k/2)':>22}")
for N in (4,8,16,32,64,128):
    k=N//2+1; tau=N//4; d=2
    gen=sum(math.comb(k,c)*d**(k-c) for c in range(tau+1))
    print(f"{N:>5} {k:>4} {tau:>4} | {tau+1:>14} | {gen:>20,} | {2*(tau+1):>14} | {2**(k//2):>22,}")
print("\nhole-level line at N = 4 (k = 5, d = 2, tau = 1): generic", sum(math.comb(5,c)*2**(5-c) for c in range(2)),
      "| best found (round 9 search) 20 | floor 4")
