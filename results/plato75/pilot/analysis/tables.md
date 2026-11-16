## Summary

| Metric | cuSKY | cuLoRADS | Winner |
|---|---|---|---|
| PLATO-style SGM₁₀ (view A, primary times, node3 errors), s | 13.8 | 241 | cuSKY |
| PLATO-style SGM₁₀ (view A, sum-normalized errors), s | 13.8 | 26.4 | cuSKY |
| PLATO-style SGM₁₀ (view A, solver-reported times as PLATO lists), s | 11.3 | 96 | cuSKY |
| Total wall-clock time, defaults (view A, sum of primary times, no penalties), h | 0.015 | 0.0238 | cuSKY |
| Solved at 1e-4 (view B, of 4) | 3 | 1 | cuSKY |
| Solved at 1e-6 (view C, of 4) | 2 | 0 | cuSKY |
| Solved at 1e-8 (view D, of 4) | 2 | 0 | cuSKY |
| Median per-instance speed-up (view A, instances both finished: 2) | 9.54× (cuLoRADS time / cuSKY time) | | cuSKY |
| Peak GPU memory, max over instances (view A), MiB | 11,635 | 1,431 | cuLoRADS |
| Peak GPU memory, median over instances (view A), MiB | 1,379 | 725 | cuLoRADS |
| Time-outs / failures (view A: t / f) | 0 / 0 | 0 / 1 | cuSKY |
| Inaccurate, flag a (1e-4 < max error ≤ 1e-2; view A) | 0 | 1 | cuSKY |

## The views

| view | normalization | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio (1 = faster) | cuSKY solved / flags | cuLoRADS solved / flags | cuSKY sum, h | cuLoRADS sum, h |
|---|---|---|---|---|---|---|---|---|---|
| A: PLATO-style (each solver's default) | official | 3 | 13.8 | 241 | cuSKY 1, cuLoRADS 17.5 | ok: 3 | ok: 1, a: 1, f: 1 | 0.015 | 3.02 |
| B: accuracy-qualified at 1e-4 | official | 4 | 70.8 | 2,901 | cuSKY 1, cuLoRADS 41 | 3 | 1 | 3.01 | 9.01 |
| C: accuracy-qualified at 1e-6 | official | 4 | 464 | 10,800 | cuSKY 1, cuLoRADS 23.3 | 2 | 0 | 6.01 | 12 |
| D: accuracy-qualified at 1e-8 | official | 4 | 504 | 10,800 | cuSKY 1, cuLoRADS 21.4 | 2 | 0 | 6.01 | 12 |
| A_sum: PLATO-style, sum-normalized errors (alternative) | sum | 3 | 13.8 | 26.4 | cuSKY 1, cuLoRADS 1.92 | ok: 3 | ok: 3 | 0.015 | 0.0238 |
| B_sum: 1e-4, sum-normalized errors (alternative) | sum | 4 | 70.8 | 23.2 | cuSKY 3.05, cuLoRADS 1 | 3 | 4 | 3.01 | 0.0279 |
| C_sum: 1e-6, sum-normalized errors (alternative) | sum | 4 | 10.9 | 36.9 | cuSKY 1, cuLoRADS 3.4 | 4 | 4 | 0.0148 | 0.045 |
| D_sum: 1e-8, sum-normalized errors (alternative) | sum | 4 | 13.6 | 2,419 | cuSKY 1, cuLoRADS 178 | 4 | 1 | 0.0187 | 9 |

View A, other timings: solver-reported times (PLATO lists these): cuSKY 11.3, cuLoRADS 96 s; outer wall time incl. the container's start: cuSKY 13.8, cuLoRADS 242 s; time-outs counted as 3,600 s: cuSKY 13.8, cuLoRADS 241 s.

## Per instance

Times in seconds: the median run's primary time, or 10,800 when the run does not count. Flags (view A): blank = max DIMACS ≤ 1e-4, a ≤ 1e-2, f failed or > 1e-2, t time limit. Views B–D: ✓ solved within the threshold, ✗ not (t: time limit). Errors: the recomputed max |DIMACS|, node3's normalization.

| instance | family | A cuSKY | A cuLoRADS | A err cuSKY | A err cuLoRADS | B (1e-4) cuSKY / cuLoRADS | C (1e-6) cuSKY / cuLoRADS | D (1e-8) cuSKY / cuLoRADS |
|---|---|---|---|---|---|---|---|---|
| 1dc.1024 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| 1et.2048 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| 1tc.2048 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| 1zc.1024 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| BH2_2A1_STO-6GN7r14g1T2 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| Bex2_1_5 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| Bst_jcbpaf2 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| CH2_1A1_STO-6GN8r14g1T2 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G40_mb | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G48_mb | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G48mc | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G55mc | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G59mc | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G60_mb | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| G60mc | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| NH2-.1A1.STO6G.r14 | quantum chemistry | – | 31.3 | – | 1.73e-05 | 4.7 ✓ / 10,800 (unsolved) ✗ | 7.1 ✓ / 10,800 (unsolved) ✗ | 12.6 ✓ / 10,800 (unsolved) ✗ |
| NH3_1-A1_STO-6GN10r16g1T2_5 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| NH4+.1A1.STO6GN.r18 | quantum chemistry | – | – | – | – | – – / – – | – – / – – | – – / – – |
| biggs | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| biomedP | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| broyden25 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| buck5 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| cancer_100 | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| checker_1.5 | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| chs_5000 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| cnhil10 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| cphil12 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| diamond_patch | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| e_moment_quadknap_17_100_0.5_2_2 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| e_moment_stable_17_0.5_2_2 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| fap09 | frequency assignment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| foot | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| hamming_8_3_4 | stable set / theta | 1.0 | 15.5 a | 3.27e-08 | 2.07e-03 | 0.9 ✓ / 10,800 (unsolved) ✗ | 10,800 (unsolved) ✗ / 10,800 (unsolved) ✗ | 10,800 (unsolved) ✗ / 10,800 (unsolved) ✗ |
| hamming_9_5_6 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| hand | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| ice_2.0 | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| inc_1200 | embedding / localization / other | – | – | – | – | – – / – – | – – / – – | – – / – – |
| mater-6 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neosfbr25 | QAP relaxation | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neosfbr30e8 | QAP relaxation | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu1 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu1g | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu2 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu2c | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu2g | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu3 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| neu3g | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| p_auss2_3.0 | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| prob_2_4_0 | hard SDP generator | 15.9 | 47.1 | 6.38e-09 | 2.13e-05 | 14.5 ✓ / 46.9 ✓ | 15.2 ✓ / 10,800 (unsolved) ✗ | 16.4 ✓ / 10,800 (unsolved) ✗ |
| prob_2_4_1 | hard SDP generator | – | – | – | – | – – / – – | – – / – – | – – / – – |
| rabmo | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| reimer5 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| rendl1_2000_1e-6 | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| ros_2000 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| rose15 | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| sensor_1000 | embedding / localization / other | – | – | – | – | – – / – – | – – / – – | – – / – – |
| shmup4 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| shmup5 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| spar060-020-1_LS | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| swissroll | embedding / localization / other | – | – | – | – | – – / – – | – – / – – | – – / – – |
| taha1a | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| taha1b | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| taha1c | polynomial / SOS / moment | – | – | – | – | – – / – – | – – / – – | – – / – – |
| theta12 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| theta102 | stable set / theta | 37.2 | 10,800 (unsolved) f | 4.01e-08 | 0.803 | 10,800 (unsolved) ✗ / 10,800 (unsolved) ✗ | 10,800 (unsolved) ✗ / 10,800 (unsolved) ✗ | 10,800 (unsolved) ✗ / 10,800 (unsolved) ✗ |
| theta123 | stable set / theta | – | – | – | – | – – / – – | – – / – – | – – / – – |
| tiger_texture | image partitioning | – | – | – | – | – – / – – | – – / – – | – – / – – |
| torusg3-15 | max-cut / bisection | – | – | – | – | – – / – – | – – / – – | – – / – – |
| trto4 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| trto5 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| vibra4 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| vibra5 | structural design | – | – | – | – | – – / – – | – – / – – | – – / – – |
| yalsdp | embedding / localization / other | – | – | – | – | – – / – – | – – / – – | – – / – – |

## View A: PLATO-style (each solver's default)

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| theta102 | 290× |  |  |
| hamming_8_3_4 | 16.1× |  |  |
| prob_2_4_0 | 2.96× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| hard SDP generator | 1 | 15.9 | 47.1 | 1 | 0 |
| stable set / theta | 2 | 12.8 | 515 | 2 | 0 |

Solved by cuSKY only (1): theta102  
Solved by cuLoRADS only (0): none  
Solved by neither (0): none

## View B: accuracy-qualified at 1e-4

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| hamming_8_3_4 | 11,538× |  |  |
| NH2-.1A1.STO6G.r14 | 2,305× |  |  |
| prob_2_4_0 | 3.23× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| hard SDP generator | 1 | 14.5 | 46.9 | 1 | 0 |
| quantum chemistry | 1 | 4.69 | 10,800 | 1 | 0 |
| stable set / theta | 2 | 334 | 10,800 | 1 | 0 |

Solved by cuSKY only (2): NH2-.1A1.STO6G.r14, hamming_8_3_4  
Solved by cuLoRADS only (0): none  
Solved by neither (1): theta102

## View C: accuracy-qualified at 1e-6

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| NH2-.1A1.STO6G.r14 | 1,528× |  |  |
| prob_2_4_0 | 709× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| hard SDP generator | 1 | 15.2 | 10,800 | 1 | 0 |
| quantum chemistry | 1 | 7.07 | 10,800 | 1 | 0 |
| stable set / theta | 2 | 10,800 | 10,800 | 0 | 0 |

Solved by cuSKY only (2): NH2-.1A1.STO6G.r14, prob_2_4_0  
Solved by cuLoRADS only (0): none  
Solved by neither (2): hamming_8_3_4, theta102

## View D: accuracy-qualified at 1e-8

Largest margins (ratio of counted times; penalties included):

| cuSKY ahead | ratio | cuLoRADS ahead | ratio |
|---|---|---|---|
| NH2-.1A1.STO6G.r14 | 855× |  |  |
| prob_2_4_0 | 657× |  |  |

Families (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):

| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|
| hard SDP generator | 1 | 16.4 | 10,800 | 1 | 0 |
| quantum chemistry | 1 | 12.6 | 10,800 | 1 | 0 |
| stable set / theta | 2 | 10,800 | 10,800 | 0 | 0 |

Solved by cuSKY only (2): NH2-.1A1.STO6G.r14, prob_2_4_0  
Solved by cuLoRADS only (0): none  
Solved by neither (2): hamming_8_3_4, theta102

## Instances singled out in the brief

| instance | view | cuSKY time | cuSKY err | cuSKY flag | cuLoRADS time | cuLoRADS err | cuLoRADS flag | cuLoRADS re-opt rounds |
|---|---|---|---|---|---|---|---|---|
| theta123 | A | – | – | – | – | – | – | – |
| theta123 | B | – | – | – | – | – | – | – |
| theta123 | C | – | – | – | – | – | – | – |
| theta123 | D | – | – | – | – | – | – | – |
| theta102 | A | 37.2 | 4.01e-08 | (none) | 10,800 (unsolved) | 0.803 | f | 1 |
| theta102 | B | 10,800 (unsolved) | 2.07e-03 | unsolved | 10,800 (unsolved) | 7.89 | unsolved | 0 |
| theta102 | C | 10,800 (unsolved) | 9.10e-06 | unsolved | 10,800 (unsolved) | 0.0224 | unsolved | 2 |
| theta102 | D | 10,800 (unsolved) | 4.01e-08 | unsolved | 10,800 (unsolved) | 2.87e-03 | unsolved | 2 |
| G60_mb | A | – | – | – | – | – | – | – |
| G60_mb | B | – | – | – | – | – | – | – |
| G60_mb | C | – | – | – | – | – | – | – |
| G60_mb | D | – | – | – | – | – | – | – |
| G60mc | A | – | – | – | – | – | – | – |
| G60mc | B | – | – | – | – | – | – | – |
| G60mc | C | – | – | – | – | – | – | – |
| G60mc | D | – | – | – | – | – | – | – |
| NH3_1-A1_STO-6GN10r16g1T2_5 | A | – | – | – | – | – | – | – |
| NH3_1-A1_STO-6GN10r16g1T2_5 | B | – | – | – | – | – | – | – |
| NH3_1-A1_STO-6GN10r16g1T2_5 | C | – | – | – | – | – | – | – |
| NH3_1-A1_STO-6GN10r16g1T2_5 | D | – | – | – | – | – | – | – |
| NH4+.1A1.STO6GN.r18 | A | – | – | – | – | – | – | – |
| NH4+.1A1.STO6GN.r18 | B | – | – | – | – | – | – | – |
| NH4+.1A1.STO6GN.r18 | C | – | – | – | – | – | – | – |
| NH4+.1A1.STO6GN.r18 | D | – | – | – | – | – | – | – |
| biomedP | A | – | – | – | – | – | – | – |
| biomedP | B | – | – | – | – | – | – | – |
| biomedP | C | – | – | – | – | – | – | – |
| biomedP | D | – | – | – | – | – | – | – |
| diamond_patch | A | – | – | – | – | – | – | – |
| diamond_patch | B | – | – | – | – | – | – | – |
| diamond_patch | C | – | – | – | – | – | – | – |
| diamond_patch | D | – | – | – | – | – | – | – |

## Audits

* Runs per configuration: {'L4': 12, 'L5': 12, 'L6': 10, 'L8': 10, 'S4': 16, 'S6': 16, 'S8': 13, 'S8D': 12, 'S8p': 3}
* GPU-hours by solver (sum of outer wall times of the timed runs): cuSKY 0.23, cuLoRADS 0.43
* Nodes: {'holygpu8a12104.rc.fas.harvard.edu': 104}
* cuSKY determinism mismatches (iterations, status, objective must agree across runs, and S8D with S8): 0
* cuLoRADS dual-scale cross-check (b'y of the saved dual / the log's dual objective = 10^k): {'True': 44}
* Instances with results in all four views: 3 of 75
