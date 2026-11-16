## View A flags (node3 and sum normalizations)

* cusky A: **a** 1: foot (1.34e-04)
* cusky A_sum: no flags
* culorads A: **a** 35: CH2_1A1_STO-6GN8r14g1T2 (3.65e-04), G40_mb (6.51e-04), G48mc (6.70e-04), G55mc (4.27e-04), G59mc (2.79e-04), G60_mb (5.65e-04), G60mc (9.16e-04), NH3_1-A1_STO-6GN10r16g1T2_5 (3.49e-04), biomedP (3.24e-04), buck5 (4.11e-03), chs_5000 (7.67e-04), cnhil10 (3.09e-03), diamond_patch (8.02e-04), e_moment_quadknap_17_100_0.5_2_2 (3.72e-04), e_moment_stable_17_0.5_2_2 (1.77e-03), foot (8.77e-04), hamming_8_3_4 (1.06e-03), hand (6.93e-04), mater-6 (4.36e-03), neosfbr25 (1.73e-03), neosfbr30e8 (1.78e-03), neu1 (4.42e-03), neu1g (3.00e-03), neu2g (1.26e-03), neu3 (8.58e-04), neu3g (3.47e-04), rabmo (4.08e-04), rendl1_2000_1e-6 (6.36e-04), spar060-020-1_LS (6.52e-04), tiger_texture (4.43e-04), torusg3-15 (2.11e-04), trto4 (9.87e-03), vibra4 (4.64e-03), vibra5 (9.15e-04), yalsdp (1.41e-04); **f** 18: 1dc.1024 (2.31), 1et.2048 (6.07), 1tc.2048 (97.7), 1zc.1024 (11.3), Bex2_1_5 (0.0531), biggs (4,529), broyden25 (1), inc_1200 (0.1), neu2 (0.0137), neu2c (254,298), rose15 (0.0356), sensor_1000 (0.256), shmup5 (0.0801), swissroll (0.0108), theta12 (0.903), theta102 (0.732), theta123 (13.8), trto5 (0.0163); **t** 1: taha1c (3.69e-04)
* culorads A_sum: **a** 21: Bex2_1_5 (1.16e-03), buck5 (2.35e-03), cnhil10 (3.09e-03), diamond_patch (8.02e-04), e_moment_quadknap_17_100_0.5_2_2 (3.71e-04), e_moment_stable_17_0.5_2_2 (8.84e-04), fap09 (4.36e-04), mater-6 (4.36e-03), neu1 (2.95e-03), neu1g (3.00e-03), neu2 (9.17e-03), neu2g (1.26e-03), neu3 (8.58e-04), neu3g (3.47e-04), sensor_1000 (3.06e-03), swissroll (3.56e-03), tiger_texture (4.43e-04), trto4 (5.64e-03), trto5 (9.32e-03), vibra4 (2.65e-03), vibra5 (2.71e-04); **f** 4: biggs (388), broyden25 (1), neu2c (29,870), rose15 (0.0356); **t** 1: taha1c (3.69e-04)

## Time outside the solvers' own reported times (view A median runs)

* cusky: process wall − reported time: median 0.412 s, 10th–90th percentile 0.15–2.41 s, max 16.8 s (n = 75)
* culorads: process wall − reported time: median 26.9 s, 10th–90th percentile 14.9–86.2 s, max 220 s (n = 75)
* cuLoRADS: container start (outer wall − process wall): median 0.383 s, max 0.705 s
* instances where cuSKY's whole run took < 10 s: 44; cuLoRADS's minimum process time over all view-A median runs: 11.3 s; minimum reported time: 0.49 s

* A, reported times, both solved (56): median cuLoRADS/cuSKY 5.11; cuLoRADS faster on 19: G60mc 40.42x, G60_mb 35.51x, prob_2_4_0 18.00x, prob_2_4_1 16.28x, NH4+.1A1.STO6GN.r18 13.47x, G48_mb 12.01x, NH2-.1A1.STO6G.r14 6.41x, G40_mb 4.61x, hamming_9_5_6 4.08x, biomedP 2.99x, AlH_1-Sigma+_STO-6GN14r20g1T2_5 2.16x, H3O+_1-A1_STO-6GN10r16g1T2_5 1.85x, NH3_1-A1_STO-6GN10r16g1T2_5 1.62x, hamming_8_3_4 1.54x, BH2_2A1_STO-6GN7r14g1T2 1.54x, G59mc 1.53x, G55mc 1.19x, p_auss2_3.0 1.04x, CH2_1A1_STO-6GN8r14g1T2 1.03x
* A_sum, reported times, both solved (70): median cuLoRADS/cuSKY 3.87; cuLoRADS faster on 21: G60mc 40.42x, G60_mb 35.51x, prob_2_4_0 18.00x, prob_2_4_1 16.28x, NH4+.1A1.STO6GN.r18 13.47x, G48_mb 12.01x, NH2-.1A1.STO6G.r14 6.41x, G40_mb 4.61x, theta102 4.60x, hamming_9_5_6 4.08x, biomedP 2.99x, theta123 2.42x, AlH_1-Sigma+_STO-6GN14r20g1T2_5 2.16x, H3O+_1-A1_STO-6GN10r16g1T2_5 1.85x, NH3_1-A1_STO-6GN10r16g1T2_5 1.62x, hamming_8_3_4 1.54x, BH2_2A1_STO-6GN7r14g1T2 1.54x, G59mc 1.53x, G55mc 1.19x, p_auss2_3.0 1.04x, CH2_1A1_STO-6GN8r14g1T2 1.03x

## Run-to-run variation (configurations run three times)

* S8: 68 instances with 3 runs; (max − min) / median of the times: median 1.9%, max 34%; instances whose runs disagree on max |DIMACS| ≤ 0.0001: 0 
* S8D: 68 instances with 3 runs; (max − min) / median of the times: median 2.2%, max 31%; instances whose runs disagree on max |DIMACS| ≤ 1e-08: 0 
* S4: 73 instances with 3 runs; (max − min) / median of the times: median 3.9%, max 322%; instances whose runs disagree on max |DIMACS| ≤ 0.0001: 0 
* S6: 69 instances with 3 runs; (max − min) / median of the times: median 3.0%, max 101%; instances whose runs disagree on max |DIMACS| ≤ 1e-06: 0 
* L5: 41 instances with 3 runs; (max − min) / median of the times: median 9.5%, max 87%; instances whose runs disagree on max |DIMACS| ≤ 0.0001: 7 BH2_2A1_STO-6GN7r14g1T2, CH2_1A1_STO-6GN8r14g1T2, NH3_1-A1_STO-6GN10r16g1T2_5, cancer_100, e_moment_stable_17_0.5_2_2, fap09, ros_2000
* L4: 50 instances with 3 runs; (max − min) / median of the times: median 11.3%, max 296%; instances whose runs disagree on max |DIMACS| ≤ 0.0001: 9 CH2_1A1_STO-6GN8r14g1T2, NH3_1-A1_STO-6GN10r16g1T2_5, checker_1.5, hamming_9_5_6, neu3, neu3g, p_auss2_3.0, prob_2_4_1, yalsdp
* L6: 25 instances with 3 runs; (max − min) / median of the times: median 6.0%, max 282%; instances whose runs disagree on max |DIMACS| ≤ 1e-06: 2 G48_mb, cphil12
* L8: 16 instances with 3 runs; (max − min) / median of the times: median 4.5%, max 15%; instances whose runs disagree on max |DIMACS| ≤ 1e-08: 0 

## cuLoRADS re-optimization rounds (all runs)

* k distribution: {0: 165, 1: 96, 2: 74, 3: 163, 4: 36, 6: 1, 7: 3, 9: 3, 12: 23}; dual-scale cross-check: {'True': 564}

## Objectives where the input or the reference needed attention

| instance | reference (our BRISK 1.6.5, same file) | PLATO BRISK / MOSEK / COPT | view | cuSKY ⟨C,X⟩ | cuSKY max err | cuLoRADS ⟨C,X⟩ | cuLoRADS max err |
|---|---|---|---|---|---|---|---|
| hamming_8_3_4 | -25.599999984 (OPTIMAL) | -25.599999984 / 25.6 / 25.600004844 | A | -25.599999984118742 | 3.27e-08 | -25.599988088515875 | 1.06e-03 |
| hamming_8_3_4 |  |  | D | -25.599999984118742 | 3.27e-08 | -25.60000000531716 | 1.33e-04 |
| neu2 | -604.01864621 (OPTIMAL) | -2.7865171432e-05 / 6.1450948948e-07 / 0.00019138097082 | A | -604.0186462107397 | 4.92e-09 | -604.0311450970294 | 0.0137 |
| neu2 |  |  | D | -604.0186462107397 | 4.92e-09 | -604.0220923911671 | 2.86e-06 |
| swissroll | -472911.62153 (NUMERICAL DIFFICULTIES) | -470403.25059 / 534186.94294 / 585518.37177 | A | -472324.16726021114 | 1.42e-05 | -567274.6355476222 | 0.0108 |
| swissroll |  |  | D | -472324.16726021114 | 1.42e-05 | -567528.5845822516 | 0.0236 |
| diamond_patch | 16.25984976 (NUMERICAL DIFFICULTIES) | 16.259999303 / -16.260677539 / -16.260778363 | A | 16.25626144682173 | 1.30e-08 | 16.20456191651985 | 8.02e-04 |
| diamond_patch |  |  | D | 16.25626144682173 | 1.30e-08 | 16.23435324042855 | 3.91e-04 |
| inc_1200 | -1.1574334989 (SOLVED TO REDUCED ACCURACY) | -1.1574555445 / 1.1574205785 / 1.1573271637 | A | -1.1574469433463945 | 3.52e-05 | -1.1577078564295582 | 0.1 |
| inc_1200 |  |  | D | -1.1574469433463945 | 3.52e-05 | -1.1574923797817482 | 0.974 |
| prob_2_4_0 | 201818060520.0 (OPTIMAL) | 201818060520.0 / 160666931490.0 / -201818055360.0 | A | 201818060516.7097 | 6.38e-09 | 201818245011.07312 | 3.19e-05 |
| prob_2_4_0 |  |  | D | 201818060516.7097 | 6.38e-09 | 201818076031.65256 | 3.71e-06 |
| prob_2_4_1 | 322581504520.0 (OPTIMAL) | 322581504520.0 / -322581274830.0 / -322581482010.0 | A | 322581504523.36176 | 7.42e-09 | 322581454297.0237 | 2.11e-05 |
| prob_2_4_1 |  |  | D | 322581504523.36176 | 7.42e-09 | 322581539566.7787 | 3.20e-06 |

## Objective error against the reference (view A median runs; references that are OPTIMAL and agree with PLATO's MOSEK/COPT to 1e-6)

* cusky: n = 61, median 5.06e-12, 90th percentile 6.77e-10, max 4.42e-07; > 1e-6: 0, > 1e-4: 0, > 1e-2: 0
* culorads: n = 61, median 4.83e-05, 90th percentile 0.0135, max 50,309,894; > 1e-6: 53, > 1e-4: 19, > 1e-2: 7
* reference agreement classes over the 75: {'agrees <= 1e-6': 66, 'agrees <= 1e-4': 5, 'differs (solver outcome)': 2, "iteration table identical to PLATO's BRISK log": 2}; reference statuses: {'OPTIMAL': 66, 'SOLVED TO REDUCED ACCURACY': 7, 'NUMERICAL DIFFICULTIES': 2}

## Memory (view A median runs)

* cusky: peak GPU memory median 959 MiB, max 63,689 MiB; host peak RSS median 799 MiB, max 62,467 MiB; largest GPU use: theta123 63,689, theta102 11,635, AlH_1-Sigma+_STO-6GN14r20g1T2_5 9,961, neosfbr30e8 7,855, diamond_patch 5,457
* culorads: peak GPU memory median 821 MiB, max 1,943 MiB; host peak RSS median 2,210 MiB, max 7,863 MiB; largest GPU use: biomedP 1,943, taha1b 1,813, shmup5 1,493, torusg3-15 1,461, prob_2_4_0 1,431

## Runs and GPU time

* runs per configuration: {'L4': 175, 'L5': 157, 'L6': 125, 'L8': 107, 'S4': 296, 'S6': 288, 'S8': 286, 'S8D': 211, 'S8p': 12}; total 1657
* GPU-hours by solver (outer wall of all runs): cuSKY 3.24, cuLoRADS 33.46
* nodes: {'holygpu8a12203.rc.fas.harvard.edu': 331, 'holygpu8a12601.rc.fas.harvard.edu': 763, 'holygpu8a12604.rc.fas.harvard.edu': 563}; instances complete in all four views: 75
* cuSKY determinism mismatches: 0

## Families, view A

| family | n | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|---|
| quantum chemistry | 7 | 18.2 | 36.2 | 1.98 | 6 | 1 |
| max-cut / bisection | 10 | 14.3 | 35.6 | 2.5 | 8 | 2 |
| hard SDP generator | 2 | 15.3 | 44.8 | 2.93 | 2 | 0 |
| QAP relaxation | 2 | 25.3 | 85.4 | 3.37 | 2 | 0 |
| image partitioning | 8 | 8.94 | 41.5 | 4.64 | 8 | 0 |
| frequency assignment | 1 | 5.86 | 112 | 19.1 | 1 | 0 |
| structural design | 8 | 15.8 | 1,021 | 64.5 | 8 | 0 |
| polynomial / SOS / moment | 24 | 2.34 | 416 | 178 | 24 | 0 |
| embedding / localization / other | 4 | 14.7 | 3,187 | 217 | 4 | 0 |
| stable set / theta | 9 | 11.9 | 2,826 | 238 | 9 | 0 |

## Families, view B

| family | n | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|---|
| hard SDP generator | 2 | 13.5 | 45.6 | 3.37 | 2 | 0 |
| stable set / theta | 9 | 588 | 5,508 | 9.36 | 4 | 0 |
| embedding / localization / other | 4 | 83.9 | 10,800 | 129 | 3 | 0 |
| image partitioning | 8 | 6.51 | 1,132 | 174 | 8 | 0 |
| max-cut / bisection | 10 | 34.1 | 6,017 | 177 | 9 | 0 |
| QAP relaxation | 2 | 22.6 | 10,800 | 478 | 2 | 0 |
| quantum chemistry | 7 | 9.07 | 10,800 | 1.19e+03 | 7 | 0 |
| structural design | 8 | 6.64 | 10,800 | 1.63e+03 | 8 | 0 |
| frequency assignment | 1 | 4.91 | 10,800 | 2.2e+03 | 1 | 0 |
| polynomial / SOS / moment | 24 | 2 | 7,175 | 3.59e+03 | 24 | 0 |

## Families, view C

| family | n | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|---|
| stable set / theta | 9 | 1,265 | 10,800 | 8.54 | 3 | 0 |
| embedding / localization / other | 4 | 85.9 | 3,567 | 41.5 | 3 | 0 |
| image partitioning | 8 | 30.5 | 2,409 | 78.9 | 7 | 0 |
| structural design | 8 | 31.3 | 10,800 | 345 | 7 | 0 |
| QAP relaxation | 2 | 23.9 | 10,800 | 452 | 2 | 0 |
| max-cut / bisection | 10 | 12.3 | 6,034 | 490 | 10 | 0 |
| hard SDP generator | 2 | 14.5 | 10,800 | 743 | 2 | 0 |
| quantum chemistry | 7 | 13.1 | 10,800 | 823 | 7 | 0 |
| frequency assignment | 1 | 5.44 | 10,800 | 1.99e+03 | 1 | 0 |
| polynomial / SOS / moment | 24 | 2.18 | 10,800 | 4.95e+03 | 24 | 0 |

## Families, view D

| family | n | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | cuSKY wins | cuLoRADS wins |
|---|---|---|---|---|---|---|
| stable set / theta | 9 | 2,455 | 10,800 | 4.4 | 2 | 0 |
| embedding / localization / other | 4 | 418 | 10,800 | 25.8 | 2 | 0 |
| image partitioning | 8 | 357 | 10,800 | 30.3 | 4 | 0 |
| structural design | 8 | 272 | 10,800 | 39.8 | 5 | 0 |
| max-cut / bisection | 10 | 63.5 | 10,800 | 170 | 8 | 0 |
| quantum chemistry | 7 | 51.5 | 10,800 | 210 | 6 | 0 |
| QAP relaxation | 2 | 25.6 | 10,800 | 423 | 2 | 0 |
| polynomial / SOS / moment | 24 | 19.1 | 8,345 | 437 | 21 | 0 |
| hard SDP generator | 2 | 15.6 | 10,800 | 693 | 2 | 0 |
| frequency assignment | 1 | 6.05 | 10,800 | 1.78e+03 | 1 | 0 |

## Structure and relative speed (view A, both ended by themselves)

* Spearman of log10(cuLoRADS time / cuSKY time) with: m -0.05 (n 74), psd_max -0.54 (n 74), psd_sum -0.41 (n 74), psd_blocks +0.07 (n 74), lp_size +0.28 (n 74), nnz_A -0.36 (n 74), culorads_max_rank +0.27 (n 74), culorads_rank_ratio +0.53 (n 74), m_over_psd_max +0.31 (n 74)
* closest 12 (smallest cuLoRADS/cuSKY): theta102 0.61× (n 500, m 37467, rank/n 0.548); theta123 0.62× (n 600, m 90020, rank/n 0.383); G60mc 0.81× (n 7000, m 7001, rank/n 2.57e-03); NH4+.1A1.STO6GN.r18 0.87× (n 1053, m 4743, rank/n 0.0133); G60_mb 0.90× (n 7000, m 7001, rank/n 2.57e-03); biomedP 1.03× (n 6514, m 6515, rank/n 2.76e-03); AlH_1-Sigma+_STO-6GN14r20g1T2_5 1.34× (n 1450, m 7230, rank/n 0.0159); diamond_patch 1.53× (n 5477, m 5478, rank/n 0.0192); neosfbr30e8 1.69× (n 842, m 25201, rank/n 0.192); G48_mb 1.74× (n 3000, m 3001, rank/n 5.67e-03); NH2-.1A1.STO6G.r14 1.94× (n 490, m 1743, rank/n 0.0265); H3O+_1-A1_STO-6GN10r16g1T2_5 2.54× (n 736, m 2964, rank/n 0.0285)
* farthest 12: neu2g 839× (n 252, m 3002, rank/n 0.31); mater-6 679× (n 11, m 20463, rank/n 0.455); taha1b 557× (n 286, m 8007, rank/n 0.444); neu1g 367× (n 252, m 3002, rank/n 0.31); cnhil10 288× (n 220, m 5005, rank/n 0.459); neu1 277× (n 252, m 3003, rank/n 0.31); biggs 258× (n 91, m 1819, rank/n 0.67); neu3g 242× (n 462, m 8007, rank/n 0.275); neu2 222× (n 252, m 3003, rank/n 0.31); neu3 197× (n 418, m 7364, rank/n 0.292); spar060-020-1_LS 174× (n 61, m 7261, rank/n 1); reimer5 142× (n 462, m 6187, rank/n 0.242)

## cuSKY time breakdown (S8 first runs, summed)

* dense 262 s (23.9%), other 160 s (14.6%), step 114 s (10.4%), schur 101 s (9.3%), presolve 94 s (8.6%), matrix_free_first 92 s (8.4%), chol_solve 84 s (7.7%), outside_solver 51 s (4.7%), postsolve 51 s (4.6%), setup 43 s (4.0%), read 42 s (3.8%)
* longest: biomedP 103.8 s (dense 29.6, schur 6.4, chol 0.3, step 6.8, mf 0.0, presolve 10.4, other 31.3); diamond_patch 79.5 s (dense 22.9, schur 3.8, chol 0.7, step 13.3, mf 0.0, presolve 1.3, other 34.7); shmup5 73.2 s (dense 12.1, schur 9.0, chol 0.8, step 16.3, mf 0.0, presolve 3.3, other 29.7); theta123 73.1 s (dense 1.9, schur 4.0, chol 42.5, step 0.4, mf 19.8, presolve 0.2, other 0.3); G60mc 70.1 s (dense 16.4, schur 5.0, chol 0.2, step 5.2, mf 0.0, presolve 11.1, other 0.3); G60_mb 67.3 s (dense 16.3, schur 5.0, chol 0.2, step 5.2, mf 0.0, presolve 10.9, other 0.3); neosfbr30e8 63.0 s (dense 7.5, schur 4.8, chol 2.3, step 1.2, mf 41.3, presolve 0.7, other 1.7); AlH_1-Sigma+_STO-6GN14r20g1T2_5 43.0 s (dense 20.8, schur 10.7, chol 0.5, step 7.2, mf 0.0, presolve 0.2, other 1.2); theta102 36.8 s (dense 1.1, schur 3.5, chol 6.3, step 0.4, mf 23.2, presolve 0.1, other 0.2); NH4+.1A1.STO6GN.r18 36.8 s (dense 11.9, schur 4.2, chol 7.8, step 4.0, mf 0.0, presolve 0.1, other 7.0)
