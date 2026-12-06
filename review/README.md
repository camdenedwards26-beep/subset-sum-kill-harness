# Review material
- `reference_solver_claims.json`: the claims ledger for the exact reference solver. Each claim records who checked it and how. It went through 5 rounds of adversarial review by ChatGPT; 10 issues were found and fixed (G1–G10).
- `chatgpt_harness_round2_checks.py`: ChatGPT's independent check script from harness review round 2. Some of its assertions check the pre-fix behaviour on purpose (KH5: selective crashes used to pass; KH6: a malformed witness used to crash the harness). On the current code those two assertions fail, which shows the fixes are in.
