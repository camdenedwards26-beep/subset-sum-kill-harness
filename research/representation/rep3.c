/* rep3.c -- D-level representation search for Subset Sum (HGJ 2010 / BCJ 2011 style).
 *
 * Finds e in {0,1}^n, |e| = w0, a.e = T, by building a binary tree of lists.
 * Node v (heap index, root = 1) holds vectors in {-1,0,1}^n with exactly p_v ones and
 * m_v minus-ones whose sum is congruent to rho_v modulo 2^k_level(v). Siblings' residues
 * add up to the parent's residue, so every sum of two sibling entries is a candidate for
 * the parent. Leaves are built by a left/right split of a random permutation.
 * One "iteration" = one random permutation + one random choice of residues.
 *
 * Soundness: a YES is only printed after an exact 128-bit recomputation of the sum from
 * the witness mask (and the Python wrapper re-checks it with big integers). Failure to
 * find is reported as NOTFOUND, never as NO.
 *
 * Input (stdin, whitespace separated):
 *   n  a_0 .. a_{n-1}  T  (decimal, < 2^127)
 *   D  then for v = 1 .. 2^(D+1)-1:  p_v m_v
 *   then for each leaf v = 2^D .. 2^(D+1)-1:  pL mL pR mR
 *   then k_1 .. k_D  (k_1 >= ... >= k_D, each <= 64)
 *   seed  max_iters  time_limit_s  max_list_entries  first_iter
 * Output lines: "ITER i status secs L... P..." per iteration, then
 *   "FOUND i idx..." or "NOTFOUND iters".
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

typedef unsigned __int128 u128;
typedef __int128 i128;
typedef struct { uint64_t s, p0, p1, m0, m1; } Elem;   /* s = sum mod 2^64; p/m = +1/-1 masks (128 bits) */

static int n, D, h, w0;
static i128 A[128]; static uint64_t A64[128];
static i128 T;
static int P[64], M[64];             /* per node */
static int LP[64][4];                /* leaf split: pL mL pR mR */
static int K[8];                     /* K[j] for level j = 1..D; K[0] = 64 (root: exact) */
static uint64_t rho[64];
static int perm[128];
static long long maxlist;
static uint64_t rng_state;
static double t_start, tlimit;
/* stats per iteration */
static long long Lsize[8], Pairs[8], Dups[8];
static int overflow;

static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + 1e-9 * ts.tv_nsec; }
static uint64_t rnd64(void) {          /* splitmix64 */
  uint64_t z = (rng_state += 0x9E3779B97F4A7C15ULL);
  z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL; return z ^ (z >> 31);
}
static uint64_t maskk(int k) { return k >= 64 ? ~0ULL : ((1ULL << k) - 1); }
static int level(int v) { int l = 0; while (v > 1) { v >>= 1; l++; } return l; }
static i128 parse128(const char *s) { i128 x = 0; int neg = 0; if (*s == '-') { neg = 1; s++; } while (*s >= '0' && *s <= '9') x = x * 10 + (*s++ - '0'); return neg ? -x : x; }
static int popc(uint64_t x) { return __builtin_popcountll(x); }

typedef struct { Elem *e; long long len, cap; } List;
static void push(List *L, Elem x) {
  if (L->len == L->cap) {
    long long nc = L->cap ? L->cap * 2 : 1024;
    if (nc > maxlist) nc = maxlist;
    if (L->len >= nc) { overflow = 1; return; }
    Elem *ne = realloc(L->e, nc * sizeof(Elem));
    if (!ne) { overflow = 1; return; }
    L->e = ne; L->cap = nc;
  }
  L->e[L->len++] = x;
}
static void lfree(List *L) { free(L->e); L->e = NULL; L->len = L->cap = 0; }

/* sort key: rotate right by k so that the low k bits of the sum become the top bits;
 * entries are then ordered by (sum mod 2^k), and equal full sums are adjacent. */
static inline uint64_t key_of(uint64_t s, int k) { return k >= 64 ? s : ((s >> k) | (s << (64 - k))); }

static void radix_sort(List *L, int k) {
  long long nn = L->len; if (nn < 2) return;
  Elem *tmp = malloc(nn * sizeof(Elem));
  if (!tmp) { overflow = 1; return; }
  Elem *src = L->e, *dst = tmp;
  static long long cnt[65536];
  for (int pass = 0; pass < 4; pass++) {
    int sh = 16 * pass;
    memset(cnt, 0, sizeof cnt);
    for (long long i = 0; i < nn; i++) cnt[(key_of(src[i].s, k) >> sh) & 0xFFFF]++;
    long long acc = 0; for (int b = 0; b < 65536; b++) { long long c = cnt[b]; cnt[b] = acc; acc += c; }
    for (long long i = 0; i < nn; i++) dst[cnt[(key_of(src[i].s, k) >> sh) & 0xFFFF]++] = src[i];
    Elem *t = src; src = dst; dst = t;
  }
  /* 4 passes: result is back in L->e */
  free(tmp);
}

/* remove duplicate vectors (same masks); list must be sorted by key_of(s,k) */
static long long dedup(List *L, int k) {
  /* sorted by key_of(s,k), a bijection of s: equal sums are contiguous */
  long long w = 0, removed = 0;
  for (long long a = 0; a < L->len; a++) {
    Elem *x = &L->e[a]; int dup = 0;
    for (long long b = w - 1; b >= 0 && L->e[b].s == x->s; b--) {
      Elem *y = &L->e[b];
      if (x->p0 == y->p0 && x->p1 == y->p1 && x->m0 == y->m0 && x->m1 == y->m1) { dup = 1; break; }
    }
    if (dup) removed++; else L->e[w++] = *x;
  }
  (void)k; L->len = w; return removed;
}

/* binary search: first index with key >= x */
static long long lower(List *L, int k, uint64_t x) {
  long long lo = 0, hi = L->len;
  while (lo < hi) { long long mid = (lo + hi) / 2; if (key_of(L->e[mid].s, k) < x) lo = mid + 1; else hi = mid; }
  return lo;
}
/* range of entries whose sum mod 2^k equals r */
static void range_r(List *L, int k, uint64_t r, long long *a, long long *b) {
  if (k >= 64) { *a = lower(L, 64, r); *b = (r == ~0ULL) ? L->len : lower(L, 64, r + 1); return; }
  if (k == 0) { *a = 0; *b = L->len; return; }
  uint64_t lo = r << (64 - k);
  *a = lower(L, k, lo);
  if (r == maskk(k)) *b = L->len; else *b = lower(L, k, (r + 1) << (64 - k));
}

/* ---- leaves: enumerate base vectors on a half ---- */
static void enum_half(List *out, const int *pos, int len, int i, int p, int m, uint64_t s, uint64_t p0, uint64_t p1, uint64_t m0, uint64_t m1) {
  if (overflow) return;
  if (p == 0 && m == 0) { Elem e = { s, p0, p1, m0, m1 }; push(out, e); return; }
  if (len - i < p + m) return;
  int g = pos[i]; uint64_t b0 = g < 64 ? 1ULL << g : 0, b1 = g >= 64 ? 1ULL << (g - 64) : 0;
  if (p) enum_half(out, pos, len, i + 1, p - 1, m, s + A64[g], p0 | b0, p1 | b1, m0, m1);
  if (m) enum_half(out, pos, len, i + 1, p, m - 1, s - A64[g], p0, p1, m0 | b0, m1 | b1);
  enum_half(out, pos, len, i + 1, p, m, s, p0, p1, m0, m1);
}

/* base list cache (per iteration) */
typedef struct { int side, p, m; List L; int valid; } Base;
static Base bcache[32]; static int nb;
static List *base_list(int side, int p, int m, int kD) {
  for (int i = 0; i < nb; i++) if (bcache[i].valid && bcache[i].side == side && bcache[i].p == p && bcache[i].m == m) return &bcache[i].L;
  Base *b = &bcache[nb++]; b->side = side; b->p = p; b->m = m; b->valid = 1; memset(&b->L, 0, sizeof b->L);
  enum_half(&b->L, perm + (side ? h : 0), side ? n - h : h, 0, p, m, 0, 0, 0, 0, 0);
  radix_sort(&b->L, kD);
  return &b->L;
}

static int found; static uint64_t W0, W1;

/* exact check of a candidate root solution */
static int exact_ok(uint64_t p0, uint64_t p1) {
  i128 s = 0; for (int g = 0; g < n; g++) if (g < 64 ? (p0 >> g & 1) : (p1 >> (g - 64) & 1)) s += A[g];
  return s == T;
}

static List build(int v);

/* merge children lists of node v (level j) into v's list (or check the root) */
static List merge(int v, List *LA, List *LB) {
  int j = level(v); int kp = j == 0 ? 64 : K[j];     /* parent modulus bits */
  List out = { 0 };          /* LB is already sorted by this key (see build) */
  uint64_t mk = maskk(kp);
  for (long long i = 0; i < LA->len && !found && !overflow; i++) {
    Elem *a = &LA->e[i];
    uint64_t need = (rho[v] - a->s) & mk;
    long long lo, hi; range_r(LB, kp, need, &lo, &hi);
    Pairs[j] += hi - lo;
    for (long long q = lo; q < hi; q++) {
      Elem *b = &LB->e[q];
      if ((a->p0 & b->p0) | (a->p1 & b->p1) | (a->m0 & b->m0) | (a->m1 & b->m1)) continue;
      uint64_t pp0 = (a->p0 | b->p0) & ~(a->m0 | b->m0), pp1 = (a->p1 | b->p1) & ~(a->m1 | b->m1);
      uint64_t mm0 = (a->m0 | b->m0) & ~(a->p0 | b->p0), mm1 = (a->m1 | b->m1) & ~(a->p1 | b->p1);
      if (popc(pp0) + popc(pp1) != P[v] || popc(mm0) + popc(mm1) != M[v]) continue;
      if (j == 0) {
        if (exact_ok(pp0, pp1)) { found = 1; W0 = pp0; W1 = pp1; break; }
        continue;
      }
      Elem e = { a->s + b->s, pp0, pp1, mm0, mm1 };
      push(&out, e);
    }
    if ((i & 1023) == 0 && now() - t_start > tlimit) overflow = 2;
  }
  return out;
}

static List build(int v) {
  int j = level(v);
  List out = { 0 };
  if (j == D) {                                         /* leaf: left half x right half */
    List *BL = base_list(0, LP[v][0], LP[v][1], K[D]);
    List *BR = base_list(1, LP[v][2], LP[v][3], K[D]);
    if (overflow) return out;
    uint64_t mk = maskk(K[D]);
    for (long long i = 0; i < BL->len && !overflow; i++) {
      Elem *a = &BL->e[i]; long long lo, hi;
      range_r(BR, K[D], (rho[v] - a->s) & mk, &lo, &hi);
      Pairs[D] += hi - lo;
      for (long long q = lo; q < hi; q++) {
        Elem *b = &BR->e[q];
        Elem e = { a->s + b->s, a->p0 | b->p0, a->p1 | b->p1, a->m0 | b->m0, a->m1 | b->m1 };
        push(&out, e);
      }
      if ((i & 1023) == 0 && now() - t_start > tlimit) overflow = 2;
    }
  } else {
    List LA = build(2 * v);
    if (overflow || found) { lfree(&LA); return out; }
    List LB = build(2 * v + 1);
    if (overflow || found) { lfree(&LA); lfree(&LB); return out; }
    out = merge(v, &LA, &LB);
    lfree(&LA); lfree(&LB);
  }
  if (j >= 1 && !overflow) {                            /* dedup (sort by parent key) */
    int kp = j == 1 ? 64 : K[j - 1];
    radix_sort(&out, kp);
    Dups[j] += dedup(&out, kp);
    if (out.len > Lsize[j]) Lsize[j] = out.len;
  }
  return out;
}

int main(void) {
  static char buf[256];
  if (scanf("%d", &n) != 1 || n < 2 || n > 128) { fprintf(stderr, "bad n\n"); return 2; }
  h = n / 2;
  for (int i = 0; i < n; i++) { if (scanf("%255s", buf) != 1) return 2; A[i] = parse128(buf); A64[i] = (uint64_t)(u128)A[i]; }
  if (scanf("%255s", buf) != 1) return 2;
  T = parse128(buf);
  if (scanf("%d", &D) != 1 || D < 1 || D > 4) return 2;
  for (int v = 1; v < (2 << D); v++) if (scanf("%d %d", &P[v], &M[v]) != 2) return 2;
  w0 = P[1];
  for (int v = 1 << D; v < (2 << D); v++) if (scanf("%d %d %d %d", &LP[v][0], &LP[v][1], &LP[v][2], &LP[v][3]) != 4) return 2;
  K[0] = 64; for (int j = 1; j <= D; j++) if (scanf("%d", &K[j]) != 1) return 2;
  unsigned long long seed; long long iters, first; double tl;
  if (scanf("%llu %lld %lf %lld %lld", &seed, &iters, &tl, &maxlist, &first) != 5) return 2;
  tlimit = tl; t_start = now();
  for (long long it = first; it < first + iters; it++) {
    rng_state = seed * 0x100000001B3ULL + (uint64_t)it * 0x9E3779B97F4A7C15ULL + 12345;
    for (int i = 0; i < n; i++) perm[i] = i;
    for (int i = n - 1; i > 0; i--) { int r = rnd64() % (i + 1); int t = perm[i]; perm[i] = perm[r]; perm[r] = t; }
    rho[1] = (uint64_t)(u128)T;
    for (int v = 2; v < (2 << D); v++) {
      int j = level(v); uint64_t mk = maskk(K[j]);
      rho[v] = (v % 2 == 0) ? (rnd64() & mk) : ((rho[v / 2] - rho[v - 1]) & mk);
    }
    memset(Lsize, 0, sizeof Lsize); memset(Pairs, 0, sizeof Pairs); memset(Dups, 0, sizeof Dups);
    overflow = 0; found = 0; nb = 0;
    double t0 = now();
    List top = build(1); lfree(&top);
    long long bmax = 0; for (int i = 0; i < nb; i++) { if (bcache[i].L.len > bmax) bmax = bcache[i].L.len; lfree(&bcache[i].L); }
    printf("ITER %lld %s %.4f base=%lld", it, found ? "found" : (overflow == 2 ? "time" : overflow ? "overflow" : "miss"), now() - t0, bmax);
    for (int j = 1; j <= D; j++) printf(" L%d=%lld", j, Lsize[j]);
    for (int j = 0; j <= D; j++) printf(" P%d=%lld", j, Pairs[j]);
    for (int j = 1; j <= D; j++) printf(" dup%d=%lld", j, Dups[j]);
    printf("\n"); fflush(stdout);
    if (found) {
      printf("FOUND %lld", it);
      for (int g = 0; g < n; g++) if (g < 64 ? (W0 >> g & 1) : (W1 >> (g - 64) & 1)) printf(" %d", g);
      printf("\n"); return 0;
    }
    if (overflow == 2 || now() - t_start > tlimit) { printf("NOTFOUND %lld time\n", it - first + 1); return 0; }
  }
  printf("NOTFOUND %lld iters\n", iters);
  return 0;
}
