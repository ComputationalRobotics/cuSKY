## Summary

| Metric | cuSKY | cuLoRADS | Winner |
|---|---|---|---|
| PLATO-style SGM₁₀ (view A, primary times, node3 errors), s | 9.32 | 272 | cuSKY |
| PLATO-style SGM₁₀ (view A, sum-normalized errors), s | 9.32 | 101 | cuSKY |
| PLATO-style SGM₁₀ (view A, solver-reported times as PLATO lists), s | 8.54 | 158 | cuSKY |
| Total wall-clock time, defaults (view A, sum of primary times, no penalties), h | 0.306 | 4.39 | cuSKY |
| Solved at 1e-4 (view B, of 75) | 68 | 10 | cuSKY |
| Solved at 1e-6 (view C, of 75) | 66 | 4 | cuSKY |
| Solved at 1e-8 (view D, of 75) | 53 | 1 | cuSKY |
| Median per-instance speed-up (view A, instances both finished: 56) | 14.2× (cuLoRADS time / cuSKY time) | | cuSKY |
| Median per-instance speed-up on the solvers' reported times (view A, both solved: 56; cuLoRADS faster on 19) | 5.11× | | cuSKY |
| Peak GPU memory, max over instances (view A), MiB | 63,689 | 1,943 | cuLoRADS |
| Peak GPU memory, median over instances (view A), MiB | 959 | 821 | cuLoRADS |
| Time-outs / failures (view A: t / f) | 0 / 0 | 1 / 18 | cuSKY |
| Inaccurate, flag a (1e-4 < max error ≤ 1e-2; view A) | 1 | 35 | cuSKY |

## The views

Primary times: each solver process's end-to-end wall time (reading the input and start-up included). Reported times: the solvers' own (PLATO lists these; cuSKY's excludes reading the input, cuLoRADS's also excludes its start-up, GPU transfer and final evaluation).

| view | normalization | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio (1 = faster) | SGM₁₀ on reported times, cuSKY / cuLoRADS (ratio) | cuSKY solved / flags | cuLoRADS solved / flags | cuSKY sum of counted times, h | cuLoRADS sum of counted times, h |
|---|---|---|---|---|---|---|---|---|---|---|
| A: PLATO-style (each solver's default) | official | 75 | 9.32 | 272 | cuSKY 1, cuLoRADS 29.2 | 8.54 / 158 (18.4) | ok: 74, a: 1 | ok: 21, a: 35, f: 18, t: 1 | 0.306 | 59.8 |
| B: accuracy-qualified at 1e-4 | official | 75 | 19.9 | 5,524 | cuSKY 1, cuLoRADS 278 | 18.6 / 4,930 (264) | 68 | 10 | 21.2 | 196 |
| C: accuracy-qualified at 1e-6 | official | 75 | 27.2 | 8,029 | cuSKY 1, cuLoRADS 295 | 25.7 / 7,743 (301) | 66 | 4 | 27.2 | 213 |
| D: accuracy-qualified at 1e-8 | official | 75 | 105 | 9,945 | cuSKY 1, cuLoRADS 94.6 | 102 / 9,857 (96.9) | 53 | 1 | 66.2 | 222 |
| A_sum: PLATO-style, sum-normalized errors (alternative) | sum | 75 | 9.32 | 101 | cuSKY 1, cuLoRADS 10.9 | 8.54 / 50.2 (5.88) | ok: 75 | ok: 49, a: 21, f: 4, t: 1 | 0.306 | 18.2 |
| B_sum: 1e-4, sum-normalized errors (alternative) | sum | 75 | 9.33 | 756 | cuSKY 1, cuLoRADS 81.1 | 8.49 / 478 (56.2) | 73 | 37 | 6.19 | 115 |
| C_sum: 1e-6, sum-normalized errors (alternative) | sum | 75 | 11 | 2,368 | cuSKY 1, cuLoRADS 216 | 10.1 / 1,833 (182) | 73 | 21 | 6.24 | 162 |
| D_sum: 1e-8, sum-normalized errors (alternative) | sum | 75 | 20.8 | 4,661 | cuSKY 1, cuLoRADS 224 | 19.6 / 4,190 (214) | 69 | 12 | 18.3 | 189 |

View A, other timings: solver-reported times (PLATO lists these): cuSKY 8.54, cuLoRADS 158 s; outer wall time incl. the container's start: cuSKY 9.32, cuLoRADS 273 s; time-outs counted as 3,600 s: cuSKY 9.32, cuLoRADS 268 s.

## Per instance

Primary times in seconds of the median run (end to end). View A: the time, then the flag (a: 1e-4 < max error ≤ 1e-2); f (max error > 1e-2 or failed) and t (time limit) count 10,800 s, and the run's own time is given in parentheses. Views B–D: ✓ and the time when the median run's recomputed max |DIMACS| meets the threshold; otherwise ✗ and that error, or t (time limit). Errors use node3's normalization. m = constraints, n = order of the largest PSD block.

| instance | family | m | n | A cuSKY | A cuLoRADS | A err cuSKY | A err cuLoRADS | B cuSKY | B cuLoRADS | C cuSKY | C cuLoRADS | D cuSKY | D cuLoRADS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1dc.1024 | stable set / theta | 24,064 | 1,024 | 5.3 | f (41.5) | 6.54e-08 | 2.31 | ✗ 1.41e-03 | ✗ 118 | ✗ 5.30e-06 | ✗ 2.36 | ✗ 6.54e-08 | ✗ 0.192 |
| 1et.2048 | stable set / theta | 22,529 | 2,048 | 8.6 | f (47.0) | 2.09e-07 | 6.07 | ✗ 1.17e-03 | ✗ 198 | ✗ 1.41e-05 | ✗ 0.664 | ✗ 2.09e-07 | ✗ 0.512 |
| 1tc.2048 | stable set / theta | 18,945 | 2,048 | 11.0 | f (30.6) | 2.68e-08 | 97.7 | ✗ 1.33e-03 | ✗ 200 | ✗ 7.90e-06 | ✗ 2.42 | ✗ 2.68e-08 | ✗ 0.253 |
| 1zc.1024 | stable set / theta | 16,641 | 1,024 | 5.5 | f (28.2) | 2.71e-09 | 11.3 | ✓ 5.0 | ✗ 126 | ✓ 5.7 | ✗ 0.684 | ✓ 5.9 | ✗ 0.0433 |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | quantum chemistry | 7,230 | 1,450 | 43.2 | 58.0 | 1.49e-09 | 1.73e-05 | ✓ 23.3 | ✗ 1.80e-04 | ✓ 31.0 | ✗ 2.63e-05 | ✓ 43.3 | ✗ 2.40e-05 |
| BH2_2A1_STO-6GN7r14g1T2 | quantum chemistry | 1,743 | 490 | 12.3 | 34.4 | 1.37e-09 | 7.86e-05 | ✓ 5.3 | ✗ 2.07e-04 | ✓ 8.8 | ✗ 5.72e-05 | ✓ 12.3 | ✗ 9.21e-04 |
| Bex2_1_5 | polynomial / SOS / moment | 3,002 | 66 | 2.7 | f (38.3) | 9.85e-09 | 0.0531 | ✓ 2.8 | ✗ 3.85e-03 | ✓ 2.8 | ✗ 3.94e-05 | ✓ 3.2 | ✗ 1.41e-06 |
| Bst_jcbpaf2 | polynomial / SOS / moment | 3,002 | 66 | 3.1 | 110.5 | 1.39e-08 | 2.00e-05 | ✓ 2.7 | ✗ 9.94e-03 | ✓ 2.9 | ✗ 1.00e-05 | ✗ 1.39e-08 | ✗ 1.39e-06 |
| CH2_1A1_STO-6GN8r14g1T2 | quantum chemistry | 1,743 | 490 | 10.1 | 37.0 a | 3.35e-09 | 3.65e-04 | ✓ 5.2 | ✗ 2.96e-04 | ✓ 7.2 | ✗ 1.42e-05 | ✓ 10.0 | ✗ 7.07e-05 |
| G40_mb | max-cut / bisection | 2,001 | 2,000 | 7.2 | 28.1 a | 2.17e-09 | 6.51e-04 | ✓ 6.5 | ✗ 6.92e-04 | ✓ 6.7 | ✗ 0.0122 | ✓ 7.2 | ✗ 4.58e-06 |
| G48_mb | max-cut / bisection | 3,001 | 3,000 | 12.3 | 21.5 | 2.99e-10 | 8.91e-06 | ✓ 12.4 | ✓ 21.3 | ✓ 12.5 | ✓ 22.3 | ✓ 12.4 | ✗ 9.43e-08 |
| G48mc | max-cut / bisection | 3,000 | 3,000 | 0.3 | 12.8 a | 2.23e-09 | 6.70e-04 | ✗ 1.42e-04 | ✗ 6.06e-04 | ✓ 0.2 | ✗ 5.49e-04 | ✓ 0.3 | ✗ 3.37e-07 |
| G55mc | max-cut / bisection | 5,000 | 5,000 | 0.8 | 15.3 a | 2.73e-10 | 4.27e-04 | ✓ 0.5 | ✗ 5.61e-04 | ✓ 0.6 | ✗ 3.35e-04 | ✓ 0.8 | ✗ 2.17e-04 |
| G59mc | max-cut / bisection | 5,000 | 5,000 | 1.5 | 19.7 a | 2.49e-09 | 2.79e-04 | ✓ 1.2 | ✗ 2.79e-04 | ✓ 1.3 | ✗ 2.78e-04 | ✓ 1.5 | ✗ 2.79e-04 |
| G60_mb | max-cut / bisection | 7,001 | 7,000 | 67.3 | 60.3 a | 2.48e-09 | 5.65e-04 | ✓ 57.4 | ✗ 1.75e-03 | ✓ 60.1 | ✗ 8.97e-04 | ✓ 69.5 | ✗ 4.51e-04 |
| G60mc | max-cut / bisection | 7,001 | 7,000 | 70.1 | 56.6 a | 2.48e-09 | 9.16e-04 | ✓ 59.0 | ✗ 8.08e-04 | ✓ 60.8 | ✗ 8.60e-04 | ✓ 76.7 | ✗ 4.51e-04 |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | 2,964 | 736 | 13.6 | 34.7 | 1.94e-09 | 8.03e-05 | ✓ 8.2 | ✗ 2.02e-04 | ✓ 12.2 | ✗ 4.34e-04 | ✓ 13.5 | ✗ 1.54e-05 |
| NH2-.1A1.STO6G.r14 | quantum chemistry | 1,743 | 490 | 12.7 | 24.6 | 3.40e-09 | 5.81e-05 | ✓ 4.7 | ✗ 1.80e-04 | ✓ 7.1 | ✗ 7.76e-06 | ✓ 12.6 | ✗ 1.58e-05 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | 2,964 | 736 | 14.1 | 38.5 a | 1.45e-10 | 3.49e-04 | ✓ 8.2 | ✗ 9.67e-04 | ✓ 11.5 | ✗ 2.78e-05 | ✓ 14.4 | ✗ 3.75e-05 |
| NH4+.1A1.STO6GN.r18 | quantum chemistry | 4,743 | 1,053 | 36.8 | 32.0 | 4.39e-08 | 4.05e-05 | ✓ 14.2 | ✗ 3.10e-04 | ✓ 22.4 | ✗ 3.62e-05 | ✗ 4.39e-08 | ✗ 1.68e-05 |
| biggs | polynomial / SOS / moment | 1,819 | 91 | 0.8 | f (200.2) | 5.41e-09 | 4,529 | ✓ 0.7 | ✗ 2,395 | ✓ 0.8 | ✗ 980 | ✓ 0.8 | ✗ 2,404 |
| biomedP | max-cut / bisection | 6,515 | 6,514 | 103.8 | 106.4 a | 6.93e-08 | 3.24e-04 | ✓ 60.4 | ✗ 1.71e-03 | ✓ 62.0 | ✗ 1.21e-03 | ✗ 6.93e-08 | ✗ 6.49e-06 |
| broyden25 | polynomial / SOS / moment | 15,971 | 120 | 11.8 | f (141.5) | 1.53e-11 | 1 | ✓ 10.4 | ✗ 0.0685 | ✓ 11.2 | ✗ 0.0409 | ✓ 11.8 | ✗ 0.0103 |
| buck5 | structural design | 3,280 | 1,761 | 32.5 | 1035.0 a | 2.95e-09 | 4.11e-03 | ✓ 11.9 | ✗ 0.0253 | ✗ 2.45e-06 | ✗ 5.05e-04 | ✓ 32.8 | ✗ 0.0251 |
| cancer_100 | image partitioning | 10,469 | 569 | 4.7 | 46.9 | 4.38e-05 | 6.59e-05 | ✓ 4.5 | ✗ 0.631 | ✗ 2.81e-05 | ✗ 1.88e-03 | ✗ 4.38e-05 | ✗ 5.90e-04 |
| checker_1.5 | image partitioning | 3,970 | 3,970 | 0.5 | 14.6 | 9.83e-13 | 6.44e-06 | ✓ 0.3 | ✓ 15.6 | ✓ 0.4 | ✓ 16.1 | ✓ 0.5 | ✗ 8.64e-08 |
| chs_5000 | polynomial / SOS / moment | 99,974 | 10 | 3.2 | 24.4 a | 8.85e-10 | 7.67e-04 | ✓ 2.8 | ✗ 7.57e-03 | ✓ 3.1 | ✗ 0.0128 | ✓ 3.3 | ✗ 3.19e-05 |
| cnhil10 | polynomial / SOS / moment | 5,005 | 220 | 0.2 | 59.3 a | 4.02e-09 | 3.09e-03 | ✓ 0.2 | ✗ 4.34e-03 | ✓ 0.2 | ✗ 3.17e-03 | ✓ 0.2 | ✗ 0.0522 |
| cphil12 | polynomial / SOS / moment | 12,376 | 364 | 0.2 | 11.3 | 1.65e-09 | 3.50e-05 | ✓ 0.2 | ✗ 1.30e-04 | ✓ 0.2 | ✗ 2.44e-06 | ✓ 0.2 | ✓ 12.3 |
| diamond_patch | image partitioning | 5,478 | 5,477 | 79.5 | 121.4 a | 1.30e-08 | 8.02e-04 | ✓ 62.3 | ✗ 3.85e-03 | ✓ 73.6 | ✗ 5.75e-04 | ✗ 1.30e-08 | ✗ 3.91e-04 |
| e_moment_quadknap_17_100_0.5_2_2 | polynomial / SOS / moment | 5,984 | 171 | 1.8 | 168.8 a | 1.75e-10 | 3.72e-04 | ✓ 1.3 | ✗ 3.41e-04 | ✓ 1.7 | ✗ 7.51e-04 | ✓ 1.9 | ✗ 7.87e-04 |
| e_moment_stable_17_0.5_2_2 | polynomial / SOS / moment | 5,984 | 171 | 0.8 | 40.6 a | 2.10e-10 | 1.77e-03 | ✓ 0.7 | ✗ 2.68e-04 | ✓ 0.7 | ✗ 8.54e-06 | ✓ 0.8 | ✗ 6.27e-07 |
| fap09 | frequency assignment | 30,276 | 174 | 5.9 | 112.1 | 8.75e-10 | 8.16e-05 | ✓ 4.9 | ✗ 0.0598 | ✓ 5.4 | ✗ 3.10e-05 | ✓ 6.1 | ✗ 3.00e-05 |
| foot | image partitioning | 2,209 | 2,208 | 15.0 a | 118.1 a | 1.34e-04 | 8.77e-04 | ✓ 9.3 | ✗ 8.57e-04 | ✓ 9.5 | ✗ 9.76e-04 | ✗ 1.34e-04 | ✗ 9.76e-04 |
| hamming_8_3_4 | stable set / theta | 16,129 | 256 | 0.9 | 16.2 a | 3.27e-08 | 1.06e-03 | ✓ 0.9 | ✗ 4.71e-04 | ✗ 2.94e-06 | ✗ 8.37e-04 | ✗ 3.27e-08 | ✗ 1.33e-04 |
| hamming_9_5_6 | stable set / theta | 53,761 | 512 | 2.3 | 16.3 | 3.81e-10 | 8.03e-05 | ✓ 2.3 | ✓ 15.4 | ✓ 2.3 | ✗ 4.59e-04 | ✓ 2.3 | ✗ 2.74e-07 |
| hand | image partitioning | 1,297 | 1,296 | 4.4 | 31.0 a | 5.39e-09 | 6.93e-04 | ✓ 3.8 | ✗ 8.04e-04 | ✓ 4.4 | ✗ 1.70e-04 | ✓ 4.3 | ✗ 0.0363 |
| ice_2.0 | image partitioning | 8,113 | 8,113 | 1.7 | 18.3 | 2.13e-12 | 8.02e-06 | ✓ 0.9 | ✓ 16.3 | ✓ 0.9 | ✗ 2.24e-06 | ✓ 1.8 | ✗ 1.58e-08 |
| inc_1200 | embedding / localization / other | 5,175 | 1,200 | 26.0 | f (210.5) | 3.52e-05 | 0.1 | ✓ 17.5 | ✗ 0.0951 | ✓ 18.7 | ✗ 0.0842 | ✗ 3.52e-05 | t |
| mater-6 | structural design | 20,463 | 11 | 4.5 | 3053.4 a | 2.09e-11 | 4.36e-03 | ✓ 3.6 | ✗ 1.14e-03 | ✓ 3.8 | t | ✓ 4.2 | t |
| neosfbr25 | QAP relaxation | 14,376 | 577 | 7.1 | 68.2 a | 8.74e-10 | 1.73e-03 | ✓ 5.6 | ✗ 0.0128 | ✓ 6.3 | ✗ 1.38e-03 | ✓ 7.2 | ✗ 1.41e-04 |
| neosfbr30e8 | QAP relaxation | 25,201 | 842 | 63.0 | 106.4 a | 5.60e-10 | 1.78e-03 | ✓ 57.9 | ✗ 0.0139 | ✓ 60.6 | ✗ 8.86e-04 | ✓ 63.7 | ✗ 7.85e-04 |
| neu1 | polynomial / SOS / moment | 3,003 | 252 | 0.3 | 94.1 a | 7.13e-09 | 4.42e-03 | ✓ 0.3 | ✗ 6.21e-03 | ✓ 0.3 | ✗ 2.25e-04 | ✓ 0.3 | ✗ 5.93e-04 |
| neu1g | polynomial / SOS / moment | 3,002 | 252 | 0.3 | 104.6 a | 3.88e-09 | 3.00e-03 | ✓ 0.3 | ✗ 5.76e-03 | ✓ 0.3 | ✗ 6.09e-04 | ✓ 0.3 | ✗ 1.21e-05 |
| neu2 | polynomial / SOS / moment | 3,003 | 252 | 0.3 | f (68.9) | 4.92e-09 | 0.0137 | ✓ 0.3 | ✗ 6.95e-04 | ✓ 0.3 | ✗ 5.66e-03 | ✓ 0.3 | ✗ 2.86e-06 |
| neu2c | polynomial / SOS / moment | 3,002 | 252 | 5.4 | f (263.5) | 5.56e-09 | 254,298 | ✓ 4.2 | ✗ 146,187 | ✓ 5.0 | ✗ 436,400 | ✓ 5.7 | ✗ 377,132 |
| neu2g | polynomial / SOS / moment | 3,002 | 252 | 0.3 | 250.0 a | 1.77e-08 | 1.26e-03 | ✓ 0.3 | ✗ 3.09e-03 | ✓ 0.3 | ✗ 9.50e-04 | ✗ 1.77e-08 | ✗ 2.22e-04 |
| neu3 | polynomial / SOS / moment | 7,364 | 418 | 0.2 | 44.8 a | 5.79e-09 | 8.58e-04 | ✓ 0.2 | ✓ 43.4 | ✓ 0.2 | ✗ 1.66e-06 | ✓ 0.2 | t |
| neu3g | polynomial / SOS / moment | 8,007 | 462 | 0.3 | 62.0 a | 8.17e-09 | 3.47e-04 | ✓ 0.3 | ✗ 8.77e-04 | ✓ 0.2 | ✗ 1.56e-03 | ✓ 0.3 | ✗ 8.35e-06 |
| p_auss2_3.0 | image partitioning | 9,115 | 9,115 | 3.6 | 18.4 | 2.47e-12 | 5.13e-06 | ✓ 0.6 | ✓ 19.3 | ✓ 3.5 | ✓ 18.1 | ✓ 3.6 | ✗ 8.38e-08 |
| prob_2_4_0 | hard SDP generator | 200 | 400 | 15.4 | 45.0 | 6.38e-09 | 3.19e-05 | ✓ 14.4 | ✓ 45.7 | ✓ 14.5 | ✗ 2.60e-06 | ✓ 15.9 | ✗ 3.71e-06 |
| prob_2_4_1 | hard SDP generator | 200 | 400 | 15.2 | 44.7 | 7.42e-09 | 2.11e-05 | ✓ 12.7 | ✓ 45.6 | ✓ 14.6 | ✗ 7.32e-06 | ✓ 15.2 | ✗ 3.20e-06 |
| rabmo | polynomial / SOS / moment | 5,004 | 220 | 3.3 | 150.5 a | 9.32e-11 | 4.08e-04 | ✓ 3.0 | ✗ 5.78e-03 | ✓ 3.1 | ✗ 2.75e-05 | ✓ 3.4 | ✗ 6.42e-07 |
| reimer5 | polynomial / SOS / moment | 6,187 | 462 | 7.5 | 1062.8 | 1.96e-10 | 3.21e-05 | ✓ 6.9 | ✗ 3.42e-04 | ✓ 7.1 | ✗ 4.23e-05 | ✓ 7.5 | t |
| rendl1_2000_1e-6 | max-cut / bisection | 2,001 | 2,000 | 7.6 | 67.0 a | 2.27e-07 | 6.36e-04 | ✓ 6.1 | ✗ 9.96e-04 | ✓ 6.4 | ✗ 7.37e-04 | ✗ 2.27e-07 | ✗ 1.64e-04 |
| ros_2000 | polynomial / SOS / moment | 19,988 | 6 | 0.6 | 20.6 | 3.79e-09 | 4.83e-05 | ✓ 0.5 | ✗ 0.0135 | ✓ 0.6 | ✗ 4.98e-04 | ✓ 0.8 | ✗ 1.02e-05 |
| rose15 | polynomial / SOS / moment | 3,860 | 135 | 2.2 | f (124.2) | 4.85e-08 | 0.0356 | ✓ 1.4 | ✗ 1.89e-03 | ✓ 1.6 | ✗ 4.40e-04 | ✗ 4.85e-08 | t |
| sensor_1000 | embedding / localization / other | 5,549 | 982 | 10.8 | f (39.4) | 3.92e-09 | 0.256 | ✓ 9.0 | ✗ 0.233 | ✓ 9.6 | ✗ 4.69e-04 | ✓ 10.6 | ✗ 4.69e-04 |
| shmup4 | structural design | 800 | 1,681 | 10.9 | 130.4 | 5.72e-07 | 3.64e-05 | ✓ 5.6 | ✗ 2.30e-04 | ✓ 6.7 | ✗ 1.61e-03 | ✗ 5.72e-07 | ✗ 2.34e-07 |
| shmup5 | structural design | 1,800 | 3,721 | 73.2 | f (222.6) | 5.49e-09 | 0.0801 | ✓ 23.0 | ✗ 0.0226 | ✓ 28.7 | ✗ 0.0787 | ✓ 71.0 | t |
| spar060-020-1_LS | polynomial / SOS / moment | 7,261 | 61 | 0.6 | 110.7 a | 1.44e-09 | 6.52e-04 | ✓ 0.6 | ✗ 0.553 | ✓ 0.6 | ✗ 6.64e-04 | ✓ 0.6 | ✗ 4.93e-04 |
| swissroll | embedding / localization / other | 3,380 | 800 | 25.7 | f (141.3) | 1.42e-05 | 0.0108 | ✗ 1.93e-03 | ✗ 0.0134 | ✗ 1.42e-05 | ✗ 0.0169 | ✗ 1.42e-05 | ✗ 0.0236 |
| taha1a | polynomial / SOS / moment | 3,002 | 252 | 4.1 | 208.7 | 6.47e-10 | 2.58e-05 | ✓ 3.3 | ✗ 6.43e-04 | ✓ 3.8 | ✗ 7.16e-05 | ✓ 4.2 | t |
| taha1b | polynomial / SOS / moment | 8,007 | 286 | 1.4 | 791.8 | 3.46e-10 | 9.65e-06 | ✓ 1.0 | ✓ 449.6 | ✓ 1.2 | ✗ 1.44e-05 | ✓ 1.4 | t |
| taha1c | polynomial / SOS / moment | 6,187 | 462 | 14.0 | t (3624.2) | 4.05e-10 | 3.69e-04 | ✓ 10.1 | ✓ 2831.2 | ✓ 12.3 | t | ✓ 14.1 | ✗ 2.57e-04 |
| theta12 | stable set / theta | 17,979 | 600 | 13.7 | f (35.7) | 9.87e-08 | 0.903 | ✓ 23.0 | ✗ 70.7 | ✓ 19.1 | ✗ 2.31 | ✗ 9.87e-08 | ✗ 0.102 |
| theta102 | stable set / theta | 37,467 | 500 | 36.8 | f (22.3) | 4.01e-08 | 0.732 | ✗ 2.07e-03 | ✗ 2.38 | ✗ 9.10e-06 | ✗ 0.324 | ✗ 4.01e-08 | ✗ 2.47e-03 |
| theta123 | stable set / theta | 90,020 | 600 | 73.1 | f (45.2) | 2.63e-08 | 13.8 | ✗ 1.26e-03 | ✗ 14.5 | ✗ 4.90e-06 | ✗ 0.342 | ✗ 2.63e-08 | ✗ 0.192 |
| tiger_texture | image partitioning | 1,802 | 1,801 | 10.9 | 53.9 a | 1.68e-07 | 4.43e-04 | ✓ 6.6 | ✗ 2.49e-03 | ✓ 8.8 | ✗ 2.43e-04 | ✗ 1.68e-07 | ✗ 2.44e-04 |
| torusg3-15 | max-cut / bisection | 3,375 | 3,375 | 1.6 | 35.3 a | 2.81e-09 | 2.11e-04 | ✓ 1.1 | ✗ 7.45e-04 | ✓ 1.3 | ✗ 2.54e-04 | ✓ 1.6 | ✗ 6.61e-08 |
| trto4 | structural design | 1,200 | 673 | 2.4 | 284.2 a | 2.63e-07 | 9.87e-03 | ✓ 0.8 | ✗ 0.016 | ✓ 1.7 | ✗ 6.64e-03 | ✗ 2.63e-07 | ✗ 2.97e-03 |
| trto5 | structural design | 3,280 | 1,761 | 12.8 | f (282.4) | 5.63e-08 | 0.0163 | ✓ 5.3 | ✗ 0.0913 | ✓ 7.1 | ✗ 0.0114 | ✗ 5.63e-08 | ✗ 8.15e-03 |
| vibra4 | structural design | 1,200 | 673 | 6.9 | 108.1 a | 1.85e-10 | 4.64e-03 | ✓ 2.3 | ✗ 4.31e-03 | ✓ 2.7 | ✗ 6.50e-04 | ✓ 7.0 | ✗ 5.04e-04 |
| vibra5 | structural design | 3,280 | 1,761 | 28.5 | 688.0 a | 4.10e-09 | 9.15e-04 | ✓ 8.8 | ✗ 1.18e-03 | ✓ 25.0 | ✗ 4.54e-04 | ✓ 27.4 | t |
| yalsdp | embedding / localization / other | 5,051 | 100 | 3.9 | 72.7 a | 1.05e-09 | 1.41e-04 | ✓ 3.8 | ✗ 7.88e-03 | ✓ 3.9 | ✓ 119.6 | ✓ 3.9 | ✗ 2.76e-08 |

## View A: PLATO-style (each solver's default)

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| neu2 | 34,839× | G60mc | 1.24× |
| biggs | 13,918× | NH4+.1A1.STO6GN.r18 | 1.15× |
| rose15 | 4,874× | G60_mb | 1.12× |
| Bex2_1_5 | 4,043× |  |  |
| 1dc.1024 | 2,044× |  |  |
| neu2c | 2,007× |  |  |
| 1zc.1024 | 1,975× |  |  |
| 1et.2048 | 1,261× |  |  |
| sensor_1000 | 998× |  |  |
| 1tc.2048 | 984× |  |  |

Largest margins where both solved (56 instances; ratio of the median runs' primary times, no penalty):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| neu2g | 839× | G60mc | 1.24× |
| mater-6 | 679× | NH4+.1A1.STO6GN.r18 | 1.15× |
| taha1b | 557× | G60_mb | 1.12× |
| neu1g | 367× |  |  |
| cnhil10 | 288× |  |  |
| neu1 | 277× |  |  |
| neu3g | 242× |  |  |
| neu3 | 197× |  |  |
| spar060-020-1_LS | 174× |  |  |
| reimer5 | 142× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| QAP relaxation | 2 | 25.3 | 85.4 | 2 | 0 |
| embedding / localization / other | 4 | 14.7 | 3,187 | 4 | 0 |
| frequency assignment | 1 | 5.86 | 112 | 1 | 0 |
| hard SDP generator | 2 | 15.3 | 44.8 | 2 | 0 |
| image partitioning | 8 | 8.94 | 41.5 | 8 | 0 |
| max-cut / bisection | 10 | 14.3 | 35.6 | 8 | 2 |
| polynomial / SOS / moment | 24 | 2.34 | 416 | 24 | 0 |
| quantum chemistry | 7 | 18.2 | 36.2 | 6 | 1 |
| stable set / theta | 9 | 11.9 | 2,826 | 9 | 0 |
| structural design | 8 | 15.8 | 1,021 | 8 | 0 |

Solved by cuSKY only (19): 1dc.1024, 1et.2048, 1tc.2048, 1zc.1024, Bex2_1_5, biggs, broyden25, inc_1200, neu2, neu2c, rose15, sensor_1000, shmup5, swissroll, taha1c, theta12, theta102, theta123, trto5  
Solved by cuLoRADS only (0): none  
Solved by neither (0): none

Faster but markedly less accurate (both finished; the faster run's error ≥ 10× the slower's and > 1e-6):

| instance | faster | time ratio | error of the faster | error of the slower |
|---|---|---|---|---|
| G60mc | cuLoRADS | 1.24× | 9.16e-04 | 2.48e-09 |
| G60_mb | cuLoRADS | 1.12× | 5.65e-04 | 2.48e-09 |
| NH4+.1A1.STO6GN.r18 | cuLoRADS | 1.15× | 4.05e-05 | 4.39e-08 |

## View B: accuracy-qualified at 1e-4

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| cnhil10 | 65,455× |  |  |
| cphil12 | 52,174× |  |  |
| neu3g | 42,188× |  |  |
| neu2g | 38,028× |  |  |
| neu2 | 36,364× |  |  |
| neu1g | 35,644× |  |  |
| neu1 | 34,286× |  |  |
| G55mc | 20,000× |  |  |
| ros_2000 | 19,817× |  |  |
| spar060-020-1_LS | 18,981× |  |  |

Largest margins where both solved (10 instances; ratio of the median runs' primary times, no penalty):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| taha1b | 438× |  |  |
| taha1c | 279× |  |  |
| neu3 | 196× |  |  |
| checker_1.5 | 50.9× |  |  |
| p_auss2_3.0 | 34× |  |  |
| ice_2.0 | 17.9× |  |  |
| hamming_9_5_6 | 6.77× |  |  |
| prob_2_4_1 | 3.58× |  |  |
| prob_2_4_0 | 3.18× |  |  |
| G48_mb | 1.72× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| QAP relaxation | 2 | 22.6 | 10,800 | 2 | 0 |
| embedding / localization / other | 4 | 83.9 | 10,800 | 3 | 0 |
| frequency assignment | 1 | 4.91 | 10,800 | 1 | 0 |
| hard SDP generator | 2 | 13.5 | 45.6 | 2 | 0 |
| image partitioning | 8 | 6.51 | 1,132 | 8 | 0 |
| max-cut / bisection | 10 | 34.1 | 6,017 | 9 | 0 |
| polynomial / SOS / moment | 24 | 2 | 7,175 | 24 | 0 |
| quantum chemistry | 7 | 9.07 | 10,800 | 7 | 0 |
| stable set / theta | 9 | 588 | 5,508 | 4 | 0 |
| structural design | 8 | 6.64 | 10,800 | 8 | 0 |

Solved by cuSKY only (58): 1zc.1024, AlH_1-Sigma+_STO-6GN14r20g1T2_5, BH2_2A1_STO-6GN7r14g1T2, Bex2_1_5, Bst_jcbpaf2, CH2_1A1_STO-6GN8r14g1T2, G40_mb, G55mc, G59mc, G60_mb, G60mc, H3O+_1-A1_STO-6GN10r16g1T2_5, NH2-.1A1.STO6G.r14, NH3_1-A1_STO-6GN10r16g1T2_5, NH4+.1A1.STO6GN.r18, biggs, biomedP, broyden25, buck5, cancer_100, chs_5000, cnhil10, cphil12, diamond_patch, e_moment_quadknap_17_100_0.5_2_2, e_moment_stable_17_0.5_2_2, fap09, foot, hamming_8_3_4, hand, inc_1200, mater-6, neosfbr25, neosfbr30e8, neu1, neu1g, neu2, neu2c, neu2g, neu3g, rabmo, reimer5, rendl1_2000_1e-6, ros_2000, rose15, sensor_1000, shmup4, shmup5, spar060-020-1_LS, taha1a, theta12, tiger_texture, torusg3-15, trto4, trto5, vibra4, vibra5, yalsdp  
Solved by cuLoRADS only (0): none  
Solved by neither (7): 1dc.1024, 1et.2048, 1tc.2048, G48mc, swissroll, theta102, theta123

## View C: accuracy-qualified at 1e-6

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| cnhil10 | 55,385× |  |  |
| neu3 | 54,000× |  |  |
| cphil12 | 51,923× |  |  |
| neu3g | 47,788× |  |  |
| G48mc | 44,444× |  |  |
| neu1g | 38,434× |  |  |
| neu2g | 37,241× |  |  |
| neu1 | 35,179× |  |  |
| neu2 | 34,395× |  |  |
| G55mc | 18,589× |  |  |

Largest margins where both solved (4 instances; ratio of the median runs' primary times, no penalty):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| checker_1.5 | 42.6× |  |  |
| yalsdp | 30.4× |  |  |
| p_auss2_3.0 | 5.12× |  |  |
| G48_mb | 1.78× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| QAP relaxation | 2 | 23.9 | 10,800 | 2 | 0 |
| embedding / localization / other | 4 | 85.9 | 3,567 | 3 | 0 |
| frequency assignment | 1 | 5.44 | 10,800 | 1 | 0 |
| hard SDP generator | 2 | 14.5 | 10,800 | 2 | 0 |
| image partitioning | 8 | 30.5 | 2,409 | 7 | 0 |
| max-cut / bisection | 10 | 12.3 | 6,034 | 10 | 0 |
| polynomial / SOS / moment | 24 | 2.18 | 10,800 | 24 | 0 |
| quantum chemistry | 7 | 13.1 | 10,800 | 7 | 0 |
| stable set / theta | 9 | 1,265 | 10,800 | 3 | 0 |
| structural design | 8 | 31.3 | 10,800 | 7 | 0 |

Solved by cuSKY only (62): 1zc.1024, AlH_1-Sigma+_STO-6GN14r20g1T2_5, BH2_2A1_STO-6GN7r14g1T2, Bex2_1_5, Bst_jcbpaf2, CH2_1A1_STO-6GN8r14g1T2, G40_mb, G48mc, G55mc, G59mc, G60_mb, G60mc, H3O+_1-A1_STO-6GN10r16g1T2_5, NH2-.1A1.STO6G.r14, NH3_1-A1_STO-6GN10r16g1T2_5, NH4+.1A1.STO6GN.r18, biggs, biomedP, broyden25, chs_5000, cnhil10, cphil12, diamond_patch, e_moment_quadknap_17_100_0.5_2_2, e_moment_stable_17_0.5_2_2, fap09, foot, hamming_9_5_6, hand, ice_2.0, inc_1200, mater-6, neosfbr25, neosfbr30e8, neu1, neu1g, neu2, neu2c, neu2g, neu3, neu3g, prob_2_4_0, prob_2_4_1, rabmo, reimer5, rendl1_2000_1e-6, ros_2000, rose15, sensor_1000, shmup4, shmup5, spar060-020-1_LS, taha1a, taha1b, taha1c, theta12, tiger_texture, torusg3-15, trto4, trto5, vibra4, vibra5  
Solved by cuLoRADS only (0): none  
Solved by neither (9): 1dc.1024, 1et.2048, 1tc.2048, buck5, cancer_100, hamming_8_3_4, swissroll, theta102, theta123

## View D: accuracy-qualified at 1e-8

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| cnhil10 | 54,822× |  |  |
| neu3 | 52,427× |  |  |
| neu3g | 42,688× |  |  |
| G48mc | 37,762× |  |  |
| neu2 | 35,410× |  |  |
| neu1g | 34,286× |  |  |
| neu1 | 31,034× |  |  |
| checker_1.5 | 23,377× |  |  |
| spar060-020-1_LS | 17,170× |  |  |
| biggs | 14,343× |  |  |

Largest margins where both solved (1 instances; ratio of the median runs' primary times, no penalty):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| cphil12 | 55.6× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| QAP relaxation | 2 | 25.6 | 10,800 | 2 | 0 |
| embedding / localization / other | 4 | 418 | 10,800 | 2 | 0 |
| frequency assignment | 1 | 6.05 | 10,800 | 1 | 0 |
| hard SDP generator | 2 | 15.6 | 10,800 | 2 | 0 |
| image partitioning | 8 | 357 | 10,800 | 4 | 0 |
| max-cut / bisection | 10 | 63.5 | 10,800 | 8 | 0 |
| polynomial / SOS / moment | 24 | 19.1 | 8,345 | 21 | 0 |
| quantum chemistry | 7 | 51.5 | 10,800 | 6 | 0 |
| stable set / theta | 9 | 2,455 | 10,800 | 2 | 0 |
| structural design | 8 | 272 | 10,800 | 5 | 0 |

Solved by cuSKY only (52): 1zc.1024, AlH_1-Sigma+_STO-6GN14r20g1T2_5, BH2_2A1_STO-6GN7r14g1T2, Bex2_1_5, CH2_1A1_STO-6GN8r14g1T2, G40_mb, G48_mb, G48mc, G55mc, G59mc, G60_mb, G60mc, H3O+_1-A1_STO-6GN10r16g1T2_5, NH2-.1A1.STO6G.r14, NH3_1-A1_STO-6GN10r16g1T2_5, biggs, broyden25, buck5, checker_1.5, chs_5000, cnhil10, e_moment_quadknap_17_100_0.5_2_2, e_moment_stable_17_0.5_2_2, fap09, hamming_9_5_6, hand, ice_2.0, mater-6, neosfbr25, neosfbr30e8, neu1, neu1g, neu2, neu2c, neu3, neu3g, p_auss2_3.0, prob_2_4_0, prob_2_4_1, rabmo, reimer5, ros_2000, sensor_1000, shmup5, spar060-020-1_LS, taha1a, taha1b, taha1c, torusg3-15, vibra4, vibra5, yalsdp  
Solved by cuLoRADS only (0): none  
Solved by neither (22): 1dc.1024, 1et.2048, 1tc.2048, Bst_jcbpaf2, NH4+.1A1.STO6GN.r18, biomedP, cancer_100, diamond_patch, foot, hamming_8_3_4, inc_1200, neu2g, rendl1_2000_1e-6, rose15, shmup4, swissroll, theta12, theta102, theta123, tiger_texture, trto4, trto5

## Instances singled out in the brief

| instance | view | cuSKY time | cuSKY err | cuSKY flag | cuLoRADS time | cuLoRADS err | cuLoRADS flag | cuLoRADS re-opt rounds |
|---|---|---|---|---|---|---|---|---|
| theta123 | A | 73.1 | 2.63e-08 | (none) | 10,800 (unsolved) | 13.8 | f | 2 |
| theta123 | B | 10,800 (unsolved) | 1.26e-03 | unsolved | 10,800 (unsolved) | 14.5 | unsolved | 2 |
| theta123 | C | 10,800 (unsolved) | 4.90e-06 | unsolved | 10,800 (unsolved) | 0.342 | unsolved | 3 |
| theta123 | D | 10,800 (unsolved) | 2.63e-08 | unsolved | 10,800 (unsolved) | 0.192 | unsolved | 3 |
| theta102 | A | 36.8 | 4.01e-08 | (none) | 10,800 (unsolved) | 0.732 | f | 1 |
| theta102 | B | 10,800 (unsolved) | 2.07e-03 | unsolved | 10,800 (unsolved) | 2.38 | unsolved | 1 |
| theta102 | C | 10,800 (unsolved) | 9.10e-06 | unsolved | 10,800 (unsolved) | 0.324 | unsolved | 1 |
| theta102 | D | 10,800 (unsolved) | 4.01e-08 | unsolved | 10,800 (unsolved) | 2.47e-03 | unsolved | 2 |
| G60_mb | A | 67.3 | 2.48e-09 | (none) | 60.3 | 5.65e-04 | a | 0 |
| G60_mb | B | 57.4 | 9.28e-06 | ok | 10,800 (unsolved) | 1.75e-03 | unsolved | 0 |
| G60_mb | C | 60.1 | 3.62e-07 | ok | 10,800 (unsolved) | 8.97e-04 | unsolved | 0 |
| G60_mb | D | 69.5 | 2.48e-09 | ok | 10,800 (unsolved) | 4.51e-04 | unsolved | 3 |
| G60mc | A | 70.1 | 2.48e-09 | (none) | 56.6 | 9.16e-04 | a | 0 |
| G60mc | B | 59.0 | 9.28e-06 | ok | 10,800 (unsolved) | 8.08e-04 | unsolved | 0 |
| G60mc | C | 60.8 | 3.62e-07 | ok | 10,800 (unsolved) | 8.60e-04 | unsolved | 0 |
| G60mc | D | 76.7 | 2.48e-09 | ok | 10,800 (unsolved) | 4.51e-04 | unsolved | 3 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | A | 14.1 | 1.45e-10 | (none) | 38.5 | 3.49e-04 | a | 2 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | B | 8.2 | 1.69e-05 | ok | 10,800 (unsolved) | 9.67e-04 | unsolved | 0 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | C | 11.5 | 1.89e-07 | ok | 10,800 (unsolved) | 2.78e-05 | unsolved | 3 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | D | 14.4 | 1.45e-10 | ok | 10,800 (unsolved) | 3.75e-05 | unsolved | 3 |
| NH4+.1A1.STO6GN.r18 | A | 36.8 | 4.39e-08 | (none) | 32.0 | 4.05e-05 | (none) | 1 |
| NH4+.1A1.STO6GN.r18 | B | 14.2 | 1.53e-05 | ok | 10,800 (unsolved) | 3.10e-04 | unsolved | 0 |
| NH4+.1A1.STO6GN.r18 | C | 22.4 | 1.80e-07 | ok | 10,800 (unsolved) | 3.62e-05 | unsolved | 3 |
| NH4+.1A1.STO6GN.r18 | D | 10,800 (unsolved) | 4.39e-08 | unsolved | 10,800 (unsolved) | 1.68e-05 | unsolved | 3 |
| biomedP | A | 103.8 | 6.93e-08 | (none) | 106.4 | 3.24e-04 | a | 0 |
| biomedP | B | 60.4 | 2.11e-05 | ok | 10,800 (unsolved) | 1.71e-03 | unsolved | 0 |
| biomedP | C | 62.0 | 9.49e-07 | ok | 10,800 (unsolved) | 1.21e-03 | unsolved | 0 |
| biomedP | D | 10,800 (unsolved) | 6.93e-08 | unsolved | 10,800 (unsolved) | 6.49e-06 | unsolved | 0 |
| diamond_patch | A | 79.5 | 1.30e-08 | (none) | 121.4 | 8.02e-04 | a | 3 |
| diamond_patch | B | 62.3 | 9.78e-06 | ok | 10,800 (unsolved) | 3.85e-03 | unsolved | 3 |
| diamond_patch | C | 73.6 | 2.04e-08 | ok | 10,800 (unsolved) | 5.75e-04 | unsolved | 3 |
| diamond_patch | D | 10,800 (unsolved) | 1.30e-08 | unsolved | 10,800 (unsolved) | 3.91e-04 | unsolved | 3 |

## Audits

* Runs per configuration: {'L4': 175, 'L5': 157, 'L6': 125, 'L8': 107, 'S4': 296, 'S6': 288, 'S8': 286, 'S8D': 211, 'S8p': 12}
* GPU-hours by solver (sum of the outer wall times of all runs, cuSKY's verification runs included; warm-ups and job set-up excluded): cuSKY 3.24, cuLoRADS 33.46
* Nodes: {'holygpu8a12203.rc.fas.harvard.edu': 331, 'holygpu8a12601.rc.fas.harvard.edu': 763, 'holygpu8a12604.rc.fas.harvard.edu': 563}
* cuSKY determinism mismatches (iterations, status, objective must agree across runs, and S8D with S8): 0
* cuLoRADS dual-scale cross-check (b'y of the saved dual / the log's dual objective = the factor 10^j removed, 0 <= j <= k re-optimization rounds; True = consistent): {'True': 564}
* Instances with results in all four views: 75 of 75
