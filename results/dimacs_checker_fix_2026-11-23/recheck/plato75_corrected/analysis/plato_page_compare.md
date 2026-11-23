# cuLoRADS on our H200 vs PLATO's B200 (reported solve times, defaults)

* instances with a time on the page (>= 1 s) and ours: 72; ratio ours / PLATO: geometric mean 0.914, median 0.903, 10th-90th percentile 0.42-1.79, min 0.10, max 21.93
* PLATO's failure flags (f/t/m) vs ours (f/t): agree on 59 of 75 with node3 errors, 71 with sum errors
* differing: broyden25 PLATO 'a' ours 'f'/'f'; neu2c PLATO 'a' ours 'f'/'f'; sensor_1000 PLATO 't' ours 'f'/'a'; taha1c PLATO 'a' ours 't'/'t'

| instance | PLATO cuLoRADS (B200) | ours L5 reported (H200), s | ratio | our flag (node3 / sum) |
|---|---|---|---|---|
| mater-6 | 138a | 3025.88 | 21.93 | a / a |
| reimer5 | 214 | 1044.66 | 4.88 | (none) / (none) |
| fap09 | 21 | 93.88 | 4.47 | (none) / a |
| NH3_1-A1_STO-6GN10r16g1T2_5 | 2 | 8.4 | 4.20 | a / (none) |
| BH2_2A1_STO-6GN7r14g1T2 | 3a | 7.81 | 2.60 | (none) / (none) |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | 3a | 7.81 | 2.60 | (none) / (none) |
| shmup5 | 90 | 163.53 | 1.82 | f / (none) |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | 11a | 19.67 | 1.79 | (none) / (none) |
| neosfbr30e8 | 46 | 78.62 | 1.71 | a / (none) |
| 1tc.2048 | 7 | 11.83 | 1.69 | f / (none) |
| hand | 6 | 8.9 | 1.48 | a / (none) |
| G60_mb | 1 | 1.48 | 1.48 | a / (none) |
| G60mc | 1 | 1.32 | 1.32 | a / (none) |
| CH2_1A1_STO-6GN8r14g1T2 | 8a | 9.54 | 1.19 | a / (none) |
| G40_mb | 1 | 1.19 | 1.19 | a / (none) |
| 1zc.1024 | 10a | 11.58 | 1.16 | f / (none) |
| theta102 | 7 | 7.92 | 1.13 | f / (none) |
| ros_2000 | 6 | 6.78 | 1.13 | (none) / (none) |
| 1et.2048 | 23 | 25.86 | 1.12 | f / (none) |
| neu2c | 139a | 153.41 | 1.10 | f / f |
| 1dc.1024 | 20a | 21.79 | 1.09 | f / (none) |
| buck5 | 870a | 940.09 | 1.08 | a / a |
| Bex2_1_5 | 14a | 15.12 | 1.08 | f / a |
| p_auss2_3.0 | 3 | 3.22 | 1.07 | (none) / (none) |
| chs_5000 | 6 | 6.38 | 1.06 | a / (none) |
| taha1c | 3389a | 3569.66 | 1.05 | t / t |
| NH4+.1A1.STO6GN.r18 | 2 | 2.09 | 1.04 | (none) / (none) |
| torusg3-15 | 7 | 6.88 | 0.98 | a / (none) |
| neu1g | 72a | 70.4 | 0.98 | a / a |
| cancer_100 | 26 | 25.03 | 0.96 | (none) / (none) |
| spar060-020-1_LS | 95 | 88.58 | 0.93 | a / (none) |
| Bst_jcbpaf2 | 95a | 87.79 | 0.92 | (none) / (none) |
| G59mc | 1 | 0.91 | 0.91 | a / (none) |
| ice_2.0 | 8 | 7.27 | 0.91 | (none) / (none) |
| NH2-.1A1.STO6G.r14 | 2a | 1.81 | 0.91 | (none) / (none) |
| neu1 | 63a | 56.88 | 0.90 | a / a |
| neu2g | 239a | 215.73 | 0.90 | a / a |
| biomedP | 35 | 31.56 | 0.90 | a / (none) |
| cphil12 | 1 | 0.9 | 0.90 | (none) / (none) |
| theta12 | 21 | 18.83 | 0.90 | f / (none) |
| G48_mb | 1 | 0.89 | 0.89 | (none) / (none) |
| yalsdp | 56 | 49.81 | 0.89 | a / (none) |
| tiger_texture | 40a | 34.94 | 0.87 | a / a |
| neosfbr25 | 50 | 43.6 | 0.87 | a / (none) |
| rabmo | 148 | 126.15 | 0.85 | a / (none) |
| cnhil10 | 35a | 29.74 | 0.85 | a / a |
| theta123 | 35 | 28.99 | 0.83 | f / (none) |
| foot | 110 | 89.4 | 0.81 | a / (none) |
| broyden25 | 136a | 106.99 | 0.79 | f / f |
| trto4 | 190a | 146.95 | 0.77 | a / a |
| shmup4 | 20a | 15.45 | 0.77 | (none) / (none) |
| swissroll | 133a | 94.03 | 0.71 | f / a |
| vibra5 | 666a | 468.5 | 0.70 | a / a |
| taha1a | 266 | 177.96 | 0.67 | (none) / (none) |
| neu3 | 23a | 14.92 | 0.65 | a / a |
| rendl1_2000_1e-6 | 61 | 36.51 | 0.60 | a / (none) |
| checker_1.5 | 3 | 1.73 | 0.58 | (none) / (none) |
| G55mc | 1 | 0.55 | 0.55 | a / (none) |
| prob_2_4_1 | 1 | 0.54 | 0.54 | (none) / (none) |
| G48mc | 1 | 0.52 | 0.52 | a / (none) |
| hamming_8_3_4 | 1 | 0.5 | 0.50 | a / (none) |
| prob_2_4_0 | 1 | 0.5 | 0.50 | (none) / (none) |
| hamming_9_5_6 | 1 | 0.49 | 0.49 | (none) / (none) |
| neu3g | 69 | 30.1 | 0.44 | a / a |
| trto5 | 423a | 177.53 | 0.42 | f / a |
| diamond_patch | 244a | 97.06 | 0.40 | a / a |
| e_moment_stable_17_0.5_2_2 | 33 | 13.04 | 0.40 | a / a |
| taha1b | 1565 | 602.02 | 0.38 | (none) / (none) |
| e_moment_quadknap_17_100_0.5_2_2 | 538a | 150.82 | 0.28 | a / a |
| inc_1200 | 685 | 178.38 | 0.26 | f / (none) |
| vibra4 | 80a | 14.37 | 0.18 | a / a |
| neu2 | 301a | 30.65 | 0.10 | f / a |
| biggs | f | 172.74 | – | f / f |
| rose15 | f | 111.19 | – | f / f |
| sensor_1000 | t | 13.32 | – | f / a |
