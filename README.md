# Subset-sum candidate-killing harness

A tool for OpenGoat-style "P = NP algorithm search" on Subset Sum: plug in a candidate
fast algorithm, and the harness tries to kill it.

- **Correctness kill (decisive):** a certified instance where the candidate answers wrong. YES answers are certified by a witness; NO answers by the reviewed exact solver (meet-in-the-middle / Schroeppel–Shamir, which passed 5 rounds of independent review; see `../collab/claims.json`).
- **Growth evidence (empirical only):** how the candidate's self-counted work grows with input length on certified families. A rising local exponent is reported as a *super-polynomial signature*, never as a proof. A flat exponent is reported as "polynomial-looking on this range", also never as a proof.

## Add a candidate
Write `def my_algo(a, t, steps): ... return ('yes', witness_or_None) or ('no', None)` in `candidates.py`, call `steps.tick(k)` for your work, add it to `CANDIDATES`, then run `python harness.py --candidate my_algo`. It must answer yes or no, never "unknown". The harness writes `records/my_algo.json` and `records/my_algo.md`.

## Families (all certified)
`hard_planted` (density 1, planted weight n/2), `hard_no` (density 1, central target, certified NO), `hard_central`, `low_density_no` (2n-bit numbers, certified NO), `bit_growth` (fixed n = 12, growing bit length: catches pseudo-polynomial algorithms), `cardinality_mod_trap` (KH4: provably NO, but every fixed-modulus and cardinality check passes).

## Safeguards (v2, after ChatGPT harness review round 1)
Each candidate call runs in its own process with a 20 s wall limit and a 2 GiB memory limit. Timeouts, memory-outs, step-budget stops and crashes are recorded separately and never counted as wrong answers or fitted. Status is one of REFUTED, PASSED COMPLETED TESTS, INSUFFICIENT COMPLETED TESTS, RESOURCE LIMIT or EXECUTION ERROR, with attempted, completed, correct, incorrect, censored and error counts. Growth labels are descriptive (RISING / FLAT / IRREGULAR local exponent), because a polynomial with a late crossover can look like it is rising and a late exponential can look flat (KH1, KH2). Steps are self-reported, so wall time is recorded too. `--holdout` adds fresh random seeds, which are recorded in the output.

## Results so far (records/)
| Candidate | Result |
|---|---|
| greedy (largest first) | REFUTED: 8-number instance, false NO |
| modular_fingerprint (reachable modulo 7 primes ⇒ reachable) | REFUTED: certified-NO 12-number instance, false YES |
| local_consistency (AJRC-style: sound reductions + overlapping k = 6 groups made consistent ⇒ "yes") | REFUTED: smallest killer 11 numbers under 1,000; about 25% false YES at n = 12 with 12-bit numbers; proof-backed family (KH4) at every even n from 8 to 40 |
| cardinality_modular (ChatGPT: residues tracked per cardinality, intersected across primes) | REFUTED: random 12-number false YES; proof-backed family (KH4) |
| joint_envelope (ChatGPT: exact min/max sum per cardinality and joint residue) | REFUTED: proof-backed family (KH7) at n = 8–40 |
| bitset_dp (pseudo-polynomial DP) | PASSED COMPLETED TESTS, LOW COVERAGE (stopped by limits on large targets); rising local exponent in bit length |
| meet_in_the_middle (reference) | PASSED COMPLETED TESTS (181/181); rising local exponent in n; flat in bit length |

## The trap construction, and its exact scope
Items alternate 2P+1 and 4P+1, target t = P·B + n/2 with B odd and P > n. Every subset sum equals P·(even number) + (number of items chosen). So hitting t would force exactly n/2 items and then an even number equal to the odd B, which is impossible. Yet when P is a multiple of every modulus an algorithm checks, the target passes range, gcd, cardinality and every modular test, and (KH7) even lies inside the exact min/max envelope for its cardinality and joint residue.
**Proven claim:** for any fixed finite set of moduli, these global necessary conditions can all hold on a NO instance, for all sufficiently large even n. **Not claimed:** that every algorithm using them fails. Branching, further exact deductions or adaptive arithmetic (for example, noticing the "P·even + count" structure) can solve this family easily. The open question is whether such hidden structure can be found efficiently on general hard random instances.

## Caveats
- Growth labels are descriptive; finite data does not determine complexity (KH1, KH2).
- Steps are self-reported; wall time is recorded too.
- Growth rows average completed runs only, so they can carry survivor bias. Censored runs are listed separately.
- Process isolation with limits is resource control, not a security sandbox. Run untrusted candidates only on a disposable machine.
- Replay a holdout run exactly with `--seeds a,b`.

## Review history
Built with an adversarial review loop: Claude builds, ChatGPT independently re-runs and attacks, and every finding is fixed and kept as a test. The exact reference solver passed 5 review rounds (10 issues found and fixed, including one critical false NO). The harness has had 2 rounds (5 harness issues: KH1–KH3, KH5, KH6); ChatGPT also contributed the KH4 and KH7 candidates and their proof-backed killer families.

## What this is not
It does not prove P ≠ NP, or that no polynomial algorithm exists. It kills specific candidates quickly and reproducibly, which is what an algorithm-search program needs. Every recorded counterexample has been re-checked by brute force.
