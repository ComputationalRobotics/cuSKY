# Structured Direct IPM: working plan and state (2026-11-23)

Branch `feat/structured-direct-ipm` (from `Direct-IPM` 28f7ec0d; PR target `main`). Brief: the attached
`cusky_structured_direct_ipm_claude_prompt_updated.txt` (phases P1-P10).

| Phase | What | State |
|---|---|---|
| P1 | audit + baseline with the structured path off | build d10 off == d9 bitwise (logs, X, y) on 5 cases (x1, A100 and H200); full A arm in the campaign |
| P2 | structure detection, structured order, GPU numeric factorization, validation, fallback, switch, instrumentation | gpu/cusky_struct.c, gpu/cusky_spchol.cu, tools/apply_struct_hooks.py; unit tests tools/test_spgpu.c |
| P3 | improvements + ablations | pinned staged transfers, skipped values copy, lazy factor download, two-level blocking (x3); ablations after the campaign |
| P4 | checker | fixed 2026-11-23 (results/dimacs_checker_fix_2026-11-23); more tests tools/test_dimacs_check_more.py; historical recheck job 63190159 |
| P5/P6 | A/B campaign on H200 (PLATO75 x S4/S6/S8, PushT N=5..80, PushBox N=20..300) | bench/structured_direct_ipm/{campaign.conf, run_queue.sh, queue_*.txt} |
| P7 | results/structured_direct_ipm deliverables | |
| P8 | website (PLATO only) | |
| P9/P10 | integrity, commits, PR | |

Dev builds: x1 (first), x2 (hook after the tree build), x3 (transfers, blocking). Final: d10.
