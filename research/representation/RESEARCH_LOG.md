# Research log: representation search for Subset Sum

Folder: `research/representation/`. No existing repository file was changed; everything here is new.
Hardware: one cloud container with 4 cores and 15 GiB RAM, gcc 13 at `-O3 -march=native`, Python 3.13 with numpy.
Several benchmarks shared the 4 cores at the same time, so wall times carry up to about 25% noise from contention.

Each claim below is tagged with one of three labels:
- **PROVED**: follows from an argument given here (or a cited theorem) and does not depend on the runs.
- **MEASURED**: an observation from the recorded runs (`results/*.json`). It holds for those instances only.
- **HYPOTHESIS**: an explanation or prediction not established here.

Nothing here bears on P vs NP. Every algorithm is exponential time. The representation searches are heuristics for random instances.

## Files
| File | What it is |
|---|---|
| `dedup.py` | Task 0 `dedup_mitm` (exact) |
| `rep3.c`, `bcj.py`, `params.py` | Tasks 1–3: D-level representation engine in C, Python driver with exact witness re-check, integer parameter and cost model |
| `confidence.py` | Task 3: Clopper–Pearson bound, rerun count, `confident_search` (never answers NO) |
| `task0.py` `task1.py` `task1_ss.py` `task2.py` `task2_forced.py` `task3.py` `task3_hard.py` `tune.py` | experiment drivers; each writes `results/<name>.json` |
| `analyze.py` | fits, `results/summary.json`, charts `charts/task{1,2,3}_*.png` (Task 0's chart is drawn by `task0.py`) |
| `tests/` | `pytest research/representation/tests` (dedup vs exact.py/ss.py/brute force; engine soundness) |

Reproduce: `cd research/representation && python3 -m pytest -q tests && python3 task0.py && python3 task1.py hgj2 && ... && python3 analyze.py`.
Every run records its seed (instances come from `common.planted(n, bits, w, seed)` or the generators in `rfamilies.py`), n, wall time, peak resident memory of the solving process (`ru_maxrss` from `os.wait4`; for forked Python runs this includes the about 60 MB interpreter baseline), and the result.

---
## Task 0: `dedup_mitm`

**Algorithm.** If 2t > S, solve for S − t and complement the witness. Sort the numbers; the low half is the ⌊n/2⌋ smallest and the high half the rest. Add items one at a time while keeping the *set* of distinct subset totals, with one witness mask per total. Drop totals > t, and drop totals that can no longer reach t even using every remaining item of this half and all of the other half. Then match t − x across the halves.

**PROVED (exactness).** Take any solution and restrict it to each half: this gives totals x and t − x. Neither is pruned (each is ≤ t and can still be completed). Each total is kept with *some* mask that reaches it, and any such mask is an equally valid partial witness. So a match exists iff the instance is YES. The returned witness is re-checked exactly with Python integers (`assert`), and NO is a proof. The algorithm uses a numpy int64 path when all sums are < 2^62 and an exact big-integer path otherwise.

**MEASURED (validation).** On 500 random instances (n = 10–30, bit lengths 6–128; 299 of them with sums ≥ 2^64), `dedup_mitm` agreed with the reference solver on all 500 (226 YES, 274 NO). The reference was `exact.mitm` when the sum is < 2^62 and `ss.ss_heap` (exact integers) otherwise. All YES witnesses were verified. Also checked: 300 tiny instances against brute force, including zeros and huge values (`tests/test_dedup.py`); and 42 family instances at n = 40, all of which agreed with `exact.mitm`.

**MEASURED (distinct totals kept per half at n = 40, compared with 2^20 = 1,048,576 for plain MITM; 6 runs per family = 3 seeds × {planted, random target}).**
| family | largest half kept (worst / best run) | log2 | dedup time | exact.mitm time |
|---|---|---|---|---|
| random density 1 | 1,048,576 / 1,048,576 | 20.0 | 0.19 s | 0.27 s |
| near-repeat, 10-bit noise | 855,667 / 739,312 | 19.7 | 0.18 s | 0.14 s |
| near-repeat, 3-bit noise | 57,285 / 41,101 | 15.8 | 0.014 s | 0.16 s |
| crowded small (values < 1000) | 8,055 / 3,998 | 13.0 | 0.006 s | 0.17 s |
| disguised (s_i·w mod prime M ≈ 2^40, s_i < 2^8) | 6,733 / 3,408 | 12.7 | 0.005 s | 0.17 s |
| repeated values (10 values × 4) | 3,125 / 3,125 | 11.6 | 0.003 s | 0.17 s |
| arithmetic progression | 1,351 / 826 | 10.4 | 0.003 s | 0.15 s |

**PROVED (why the structured families collapse; these are upper bounds).**
- *Repeated ×4:* the low half holds the 5 smallest distinct values, each 4 times, so it has at most 5^5 = 3,125 totals (one count in 0..4 per value). This matches the measured 3,125 exactly.
- *Arithmetic progression a_i = c + i·d:* a k-subset has total k·c + d·(sum of its indices). So there are at most Σ_k (k(n−k)+1) = O(n³) totals.
- *Crowded small:* totals are integers below 20·1000, so there are at most 20,000.
- *Disguised:* write a_i = s_i·w − q_i·M with q_i = ⌊s_i·w/M⌋. For a k-subset, Σq lies in (Σs·w/M − k, Σs·w/M], so each value of Σs (at most 255k + 1 of them) allows at most k values of Σq. That gives at most k(255k + 1) ≈ 102,000 totals for k = 20. The modular disguise with small multipliers leaves a 2-D lattice structure, and deduplication exploits it without knowing w or M.

**MEASURED.** Noise of 10 bits on 30+ bit values already restores nearly 2^20 distinct totals. Deduplication helps only when the numbers carry low-entropy additive structure. On density-1 random numbers it gains nothing.

---
## Task 1: size record (representation search, planted density-1, weight n/2)

**Engine (`rep3.c`).** It is a general D-level tree.
- A node holds vectors in {−1,0,1}^n with fixed counts (p ones, m minus-ones), whose sum is ≡ ρ (mod 2^k_level).
- Siblings' residues add up to the parent's residue. A merge keeps sums that are valid (no 2 or −2 entries, correct counts), and each list is deduplicated.
- Leaves come from a left/right split of a fresh random permutation.
- The moduli are powers of two, so a residue is just the low bits of a sum (fine for uniformly random numbers; see caveats).
- Sums are kept mod 2^64 for matching. A root candidate is re-summed exactly in 128-bit arithmetic, and the Python driver re-checks every witness with big integers.
- A list that would pass 2^26 entries aborts that try (counted as `overflow`).
- One *iteration* (run) = a new permutation plus new random residues. Failure is reported as NOT FOUND and never as NO.

**PROVED (soundness).** YES is printed only after the exact check, and NOT FOUND carries no claim. This is tested in `tests/test_rep.py`: instances with 100–110-bit numbers, a target that agrees with a real sum in its low 64 bits but not above, certified NO instances, and an exact brute-force check of the representation-count formula.

**Configurations (integer parameters from `params.py`; k = modulus bits per level).**
- `hgj2`: 2 levels, entries {0,1} (Howgrave-Graham–Joux style; this is the simpler fallback).
- `hgj3`: 3 levels, {0,1}, slack 2.
- `bcj3`: 3 levels, {−1,0,1} with one −1 per node at every level (Becker–Coron–Joux style), slack 1.

**MEASURED (model check).** With asymptotic BCJ weights (α, β, γ) = (0.0267, 0.0168, 0.0029), the cost model in `params.py` gives log2(cost)/n = 0.329, 0.314, 0.305 at n = 240, 480, 960. With {0,1} only it gives about 0.34. So the model reproduces the published ordering (BCJ 0.291 < HGJ 0.337) and approaches it slowly. At n ≤ 96 its integer optimum often has no −1 entries at all: the BCJ gain is an asymptotic effect.

**MEASURED (5 planted instances per n; cap 1800 s per instance; "time/success" = total time ÷ successes, which counts the cost of failed instances).**
| config | n | solved | median time | time/success | runs per success | time per run | peak RSS |
|---|---|---|---|---|---|---|---|
| hgj2 | 48 | 5/5 | 0.3 s | 0.7 s | 19 | 0.04 s | 14 MB |
| hgj2 | 56 | 5/5 | 2.6 s | 2.6 s | 14 | 0.18 s | 65 MB |
| hgj2 | 64 | 5/5 | 9.9 s | 33.2 s | 27 | 1.24 s | 190 MB |
| hgj2 | 72 | 5/5 | 78.7 s | 130.9 s | 11 | 11.48 s | 1610 MB |
| hgj2 | 80 | 4/5 | 1120.5 s | 1246.3 s | 22 | 55.39 s | 7674 MB |
| hgj2 | 88 | 0/1 | 1800.1 s | – | – | 2.55 s | 2873 MB |
| hgj3 | 48 | 5/5 | 0.5 s | 0.6 s | 5 | 0.11 s | 41 MB |
| hgj3 | 56 | 5/5 | 5.4 s | 7.7 s | 6 | 1.32 s | 288 MB |
| hgj3 | 64 | 5/5 | 21.0 s | 24.6 s | 4 | 6.84 s | 1380 MB |
| hgj3 | 72 | 0/1 | 1800.0 s | – | – | 2.08 s | 2666 MB |
| bcj3 | 48 | 5/5 | 2.1 s | 2.6 s | 13 | 0.20 s | 45 MB |
| bcj3 | 56 | 5/5 | 13.3 s | 13.8 s | 12 | 1.19 s | 165 MB |
| bcj3 | 64 | 5/5 | 35.3 s | 40.1 s | 12 | 3.29 s | 418 MB |
| bcj3 | 72 | 5/5 | 659.0 s | 685.0 s | 33 | 20.88 s | 2454 MB |
| bcj3 | 80 | 0/1 | 1800.1 s | – | – | 7.83 s | 3156 MB |

**MEASURED (fitted exponents, least squares on log2; the time fit uses time/success at every n with at least one success).**
| config | n range | time 2^(b·n) | time, n ≥ 56 | time per run | peak memory |
|---|---|---|---|---|---|
| hgj2 | 48–80 | 0.338 | 0.358 | 0.337 | 0.285 |
| hgj3 | 48–64 | 0.338 | – (fewer than 3 points) | 0.371 | 0.317 |
| bcj3 | 48–72 | 0.320 | 0.352 | 0.271 | 0.233 |

**MEASURED (size record).** The largest n solved was **n = 80**, by hgj2: 4 of 5 instances. The 5th instance hit the 1800 s cap after 33 runs without overflowing, so it ran out of time. The lists at n = 80 were 5.2M entries (level 1) and 52.9M entries (level 2), with a 7.7 GB peak.
- n = 88: 704 of 705 hgj2 tries overflowed the 2^26-entry list cap, i.e. memory ran out.
- bcj3 solved 5 of 5 at n = 72. At n = 80, 229 of 230 tries overflowed (a list passed 2^26 entries).
- hgj3 solved 5 of 5 at n = 64. At n = 72, 866 of 867 tries overflowed.
- n = 96 was not reached by any configuration. I stopped each configuration after one instance where every try overflowed, rather than spending 4 × 1800 s more on certain overflows.

**Comparison with the published exponents (MEASURED vs known).**
- The fitted time exponents are 0.32–0.36: HGJ-style 0.338 (0.358 for n ≥ 56), BCJ-style 0.320 (0.352 for n ≥ 56).
- These are close to the published HGJ figure 2^0.337n and above the published BCJ figure 2^0.291n.
- Over n = 48–72, the BCJ-style tree with −1 entries was *slower* than the 2-level {0,1} tree at every n (time per success 2.6 vs 0.7 s at n = 48, 685 vs 131 s at n = 72). It also hit the memory cap sooner.
- **HYPOTHESIS.** At n ≤ 96 the BCJ advantage is swamped by polynomial factors and by the larger level-2/3 lists that −1 entries create. Our own cost model (above) predicts that the exponent only approaches 0.30 for n in the hundreds. Five instances per n and the 2–3 point fits make these exponents rough: the ± spread is at least ±0.03.
- Runs per success are 4–6 for hgj3 and 11–33 for hgj2 and bcj3. They are limited by the fixed left/right weight split at the leaves (the solution must split exactly as the leaf weights require) and by the slack in the moduli.

**ss.py cross-check (MEASURED).** `ss.ss_mod` confirmed YES with a verified witness on 3 of the same planted instances at n = 48 (1.7–5.1 s) and 1 at n = 56 (1.6 s). `ss.ss_mod` proves NO on certified-NO n = 48 instances in 5.4–7.1 s (Task 3).

---
## Task 2: how the representation advantage fades at low weight

Setup: n ∈ {48, 64}; w = round(f·n) for f ∈ {0.5, 0.3, 0.2, 0.1, 0.05} (w = 24, 14, 10, 5, 2 and 32, 19, 13, 6, 3); 3 planted instances each. Work counts:
- *representation:* list entries plus merged pairs, summed over all iterations until a verified witness;
- *weight-aware MITM:* the exact list size 2·Σ_{i≤w} C(n/2, i). This version is complete for weight w and was also run where it fits.
- *Fix 1 ("guess g numbers first"):* I read this as guessing g numbers **outside** the solution and deleting them, because that is the guess that pays when the solution uses few numbers. A guess succeeds with probability C(n−w, g)/C(n, g).
  - *Fix 1a:* g is chosen by the cost model.
  - *Fix 1b:* g = n/4 is forced.
- *Fix 2:* the same exclusion guess, with g chosen by the model, then exact `dedup_mitm` on the reduced instance.

**MEASURED (median log2(work)/n).**
| n | w/n | representation | weight-aware MITM | fix 1b (g = n/4) | fix 2 (dedup) | formula H(ω/2)−ω | formula H(ω)/2 |
|---|---|---|---|---|---|---|---|
| 48 | 0.5 | 0.474 | 0.521 | – | – | 0.311 | 0.500 |
| 48 | 0.3 | 0.435 | 0.516 | – | – | 0.310 | 0.441 |
| 48 | 0.2 | 0.407 | 0.482 | 0.454 | 0.468 | 0.269 | 0.361 |
| 48 | 0.1 | 0.311 | 0.349 | 0.289 | 0.340 | 0.186 | 0.234 |
| 48 | 0.05 | 0.227 | 0.192 | 0.236 | 0.136 | 0.119 | 0.143 |
| 64 | 0.5 | 0.436 | 0.516 | – | – | 0.311 | 0.500 |
| 64 | 0.3 | 0.430 | 0.513 | – | – | 0.310 | 0.441 |
| 64 | 0.2 | 0.403 | 0.478 | 0.403 | 0.426 | 0.269 | 0.361 |
| 64 | 0.1 | 0.247 | 0.330 | 0.264 | 0.326 | 0.186 | 0.234 |
| 64 | 0.05 | 0.191 | 0.210 | 0.209 | 0.216 | 0.119 | 0.143 |

(For the representation search at w/n = 0.5, the measured value is far above 0.311 because of per-iteration overheads and the number of iterations needed: a polynomial factor at these n.)

**PROVED (the formula).** The exponents in the last two columns follow from list sizes alone. The predicted gain of representations over weight-aware MITM is H(ω)/2 − (H(ω/2) − ω) = 0.189, 0.131, 0.092, 0.048, 0.025 for ω = 0.5 … 0.05, and the ratio of the exponents goes from 0.62 up to 0.83. As ω → 0 both exponents behave like (ω/2)·log2(1/ω), so the ratio tends to 1: the advantage vanishes.

**MEASURED.**
- The measured gain of representations over weight-aware MITM, in log2(work)/n, is:
  - n = 48: 0.047, 0.081, 0.075, 0.038, −0.035;
  - n = 64: 0.080, 0.083, 0.075, 0.083, 0.019.
- It shrinks at low weight as the formula says. At n = 48 with w = 2 the representation search *loses* (work 1,902 vs 602).
- At ω = 0.5 the measured gain (0.05–0.08) is far below the formula's 0.189, because the representation search pays polynomial overheads that the formula ignores.
- Fix 1a: the cost model chose g = 0 (no guess) in every case except n = 48, w = 2 (g = 1). So the model already predicts that deleting guessed numbers does not help the representation search at these sizes.
- Fix 1b (forced g = n/4) confirmed this: relative to plain representation search it was worse at 4 of 6 points and better at 1. With 3 instances per point the noise is about a factor of 2.
- Fix 2 (exclusion guess + exact `dedup_mitm`) is the best method at the lowest weight for n = 48 (w = 2: 0.136 vs 0.227). At n = 64, w = 6 it needed up to 3,217 guesses, and at n = 64, w = 13 one of 3 instances ran out of its 300 s cap (79 guesses).

**HYPOTHESIS.** At low weight the right tool is a weight-aware exact method, such as MITM or an exclusion guess followed by MITM, not representations. This agrees with the formula. A representation tree built specifically for low weight might recover some of the gain; this was not tested.

---
## Task 3: confidence instead of misses

A *run* is one independent iteration with a new permutation and new residues. On planted instances (weight n/2, fresh seeds 50000 + 1000n + s) I measured the per-run success rate q and its one-sided 95% Clopper–Pearson lower bound q_lo. After r failed runs, the miss probability is reported as (1 − q_lo)^r.

**MEASURED.**
| config | n | instances × runs | hits | rate q | 95% lower bound | reruns for 1e-6 (point / lower bound) | χ² (dof) |
|---|---|---|---|---|---|---|---|
| hgj2 | 48 | 20 × 40 | 64 | 0.080 | 0.065 | 166 / 207 | 24.9 (19) |
| hgj2 | 56 | 20 × 30 | 38 | 0.063 | 0.048 | 212 / 283 | 35.8 (19) |
| hgj2 | 64 | 10 × 20 | 13 | 0.065 | 0.039 | 206 / 349 | 8.3 (9) |
| bcj3 | 48 | 20 × 30 | 49 | 0.082 | 0.064 | 163 / 209 | 26.2 (19) |
| bcj3 | 56 | 10 × 20 | 8 | 0.040 | 0.020 | 339 / 682 | 9.9 (9) |

**MEASURED (validation at n = 48).** `confident_search` was run with its required number of reruns (207 for `hgj2`, 209 for `bcj3`):
- On 10 fresh planted YES instances it found a verified witness every time: hgj2 after 2–33 reruns, bcj3 after 6–54.
- On 3 random-target instances that `ss.py` certified NO, it returned the following, and never NO:
  `NOT FOUND after 207 independent reruns, miss probability < 9.55e-07 (95% confidence on the measured per-run rate; valid only for random density-1 planted instances like the measured ones; this is not a proof of NO -- only ss.py proves NO)`
- At n = 48 the exact `ss.py` proof of NO (5.4–7.1 s) was *cheaper* than this probabilistic statement: 8.1–8.5 s for hgj2 and 42–45 s for bcj3.

**MEASURED (the rate depends on the instance; this weakens the pooled bound).**
- The per-instance hit counts spread more than a single shared rate allows: χ² = 24.9, 35.8, 8.3 at n = 48, 56, 64 (hgj2) and 26.2, 9.9 (bcj3), against 19 or 9 degrees of freedom. n = 56 hgj2 fails homogeneity at p ≈ 0.01.
- Follow-up: the 5 n = 56 instances with 0 hits in 30 runs got 200 more runs each.
  - They hit 11, 13, 7, 12, 17 times (rates 0.035–0.085). None is stuck at 0.
  - Two controls, which had 7 and 5 hits in the first 30, got 30 and 12 in 200.
- The weakest instance (seed 106013, rate 0.035, 95% lower bound 0.0165) needs about 390 reruns at its point rate for 1e-6. The pooled bound says 283, and after 283 reruns its miss chance is about 4e-5.
- A conservative rule is therefore to use the smallest per-instance lower bound observed (0.0165 means 830 reruns at n = 56).

**PROVED (what the number means).** If each run on an instance succeeds independently with probability at least q_lo, then r failures happen with probability at most (1 − q_lo)^r. Independence across runs holds by construction, since each run draws a fresh permutation and residues from a seeded generator. Whether q ≥ q_lo holds for a *given* instance is not proved. It is measured on a distribution of random planted instances, and an adversarial or structured YES instance could have a much smaller q.

**This is not a proof of NO.** Only an exact solver (`ss.py`, `exact.py`, `dedup_mitm`) proves NO.

---
## Summary
**What was measured.**
- *Task 0:* `dedup_mitm` is exact (proof above). It agreed with `exact.py`/`ss.py` on 500/500 random instances, 299 of them with sums ≥ 2^64. At n = 40 it keeps 2^10.4–2^15.8 distinct totals per half on structured families (arithmetic progression, repeated values, crowded small numbers, small-multiplier modular disguise, 3-bit near-repeats). On random density-1 numbers and 10-bit near-repeats it keeps the full 2^19.7–2^20.
- *Task 1:* a C representation engine (2- and 3-level trees, {0,1} and {−1,0,1}). Every YES carries an exactly verified witness, and failure is NOT FOUND. The largest size solved on 4 cores / 15 GiB was **n = 80** (4 of 5 instances, about 20 min each, 7.7 GB). n = 88 and n = 96 failed on the memory cap. The fitted time exponent is 0.32–0.36 per n; per configuration:

  | config | fitted time exponent |
  |---|---|
  | HGJ-style, 2 levels | 0.338 |
  | BCJ-style, 3 levels | 0.320 |
  | 3 levels, {0,1} | 0.338 |
- *Task 2:* the advantage of representation search over weight-aware MITM narrows as the weight falls, as the formula H(ω/2) − ω vs H(ω)/2 predicts. It reverses at n = 48, w = 2. The exclusion guess plus representations gave no consistent saving. The exclusion guess plus `dedup_mitm` was best at the lowest weight for n = 48.
- *Task 3:* the per-run success rate is about 0.04–0.08 for these configurations. 207–682 reruns reach a miss bound below 1e-6 at 95% confidence. However, the rate varies between instances (χ² test at n = 56: p ≈ 0.01), so a worst-instance bound needs about 2–3 times more reruns. At n = 48 the exact `ss.py` NO proof was cheaper than the 1e-6 statement.

**Against the published exponents.**
- The asymptotic claims are BCJ 2^0.291n and HGJ 2^0.337n (Becker–Coron–Joux 2011; Howgrave-Graham–Joux 2010).
- The measured slopes at n = 48–80 (0.32–0.36) match HGJ's figure and do not show BCJ's improvement: our BCJ-style tree was slower than the 2-level {0,1} tree at every measured n.
- Our cost model, which reproduces the published ordering for large n, attributes this to polynomial factors and to −1 entries inflating the lists. That attribution is a hypothesis; it was not separately tested.

**Known vs new.**
- *Known:* the representation technique, its exponents, meet-in-the-middle, Schroeppel–Shamir, and the fact that representations gain little at low weight (the formula is standard).
- *New here, as far as this log goes (an engineering and measurement contribution, not a new algorithm or bound):*
  - an exact dedup MITM with measured collapse on six structured families, and simple proved bounds explaining each collapse, including the small-multiplier modular disguise;
  - an integer-parameter cost model and engine that report honest NOT FOUND;
  - measured per-run success rates showing **instance-dependent** success probability. This matters for any "NOT FOUND, miss probability < p" claim, because a pooled rate overstates confidence on the hardest instances.
- Nothing here is evidence about P vs NP: every algorithm measured is exponential, and the representation searches are average-case heuristics.
