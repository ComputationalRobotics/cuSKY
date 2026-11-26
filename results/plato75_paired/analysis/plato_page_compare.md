# cuLoRADS on our H200 vs PLATO's B200 (reported solve times, defaults)

* instances with a time on the page (>= 1 s) and ours: 72; ratio ours / PLATO: geometric mean 0.886, median 0.918, 10th-90th percentile 0.41-1.54, min 0.08, max 4.59
* PLATO's failure flags (f/t/m) vs ours (f/t): agree on 55 of 75 with node3 errors, 68 with sum errors
* differing: broyden25 PLATO 'a' ours 'f'/'f'; mater-6 PLATO 'a' ours 'f'/'f'; neu2c PLATO 'a' ours 'f'/'f'; rose15 PLATO 'f' ours 'a'/'a'; sensor_1000 PLATO 't' ours 'f'/'a'; taha1c PLATO 'a' ours 't'/'t'; trto4 PLATO 'a' ours 'f'/'f'

| instance | PLATO cuLoRADS (B200) | ours L5 reported (H200), s | ratio | our flag (node3 / sum) |
|---|---|---|---|---|
| spar060-020-1_LS | 95 | 436.27 | 4.59 | a / (none) |
| NH2-.1A1.STO6G.r14 | 2a | 7.7 | 3.85 | a / (none) |
| neu2g | 239a | 779.39 | 3.26 | a / a |
| broyden25 | 136a | 438.19 | 3.22 | f / f |
| BH2_2A1_STO-6GN7r14g1T2 | 3a | 8.8 | 2.93 | a / (none) |
| neosfbr30e8 | 46 | 107.73 | 2.34 | a / a |
| mater-6 | 138a | 298.3 | 2.16 | f / f |
| shmup5 | 90 | 138.24 | 1.54 | f / (none) |
| 1tc.2048 | 7 | 10.1 | 1.44 | f / (none) |
| hand | 6 | 7.6 | 1.27 | a / (none) |
| shmup4 | 20a | 25.09 | 1.25 | a / a |
| reimer5 | 214 | 262.09 | 1.22 | a / (none) |
| NH3_1-A1_STO-6GN10r16g1T2_5 | 2 | 2.38 | 1.19 | (none) / (none) |
| p_auss2_3.0 | 3 | 3.5 | 1.17 | (none) / (none) |
| G60_mb | 1 | 1.15 | 1.15 | a / (none) |
| G60mc | 1 | 1.12 | 1.12 | a / (none) |
| NH4+.1A1.STO6GN.r18 | 2 | 2.16 | 1.08 | (none) / (none) |
| yalsdp | 56 | 60.34 | 1.08 | (none) / (none) |
| taha1c | 3389a | 3576.5 | 1.06 | t / t |
| theta102 | 7 | 7.24 | 1.03 | f / (none) |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | 11a | 11.25 | 1.02 | (none) / (none) |
| ros_2000 | 6 | 6.11 | 1.02 | a / (none) |
| 1zc.1024 | 10a | 10.16 | 1.02 | f / (none) |
| fap09 | 21 | 21.26 | 1.01 | f / a |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | 3a | 3.03 | 1.01 | (none) / (none) |
| G40_mb | 1 | 1.0 | 1.00 | a / (none) |
| taha1b | 1565 | 1559.49 | 1.00 | (none) / (none) |
| buck5 | 870a | 855.62 | 0.98 | a / a |
| e_moment_quadknap_17_100_0.5_2_2 | 538a | 528.37 | 0.98 | a / a |
| Bex2_1_5 | 14a | 13.7 | 0.98 | f / a |
| chs_5000 | 6 | 5.85 | 0.97 | a / (none) |
| e_moment_stable_17_0.5_2_2 | 33 | 32.11 | 0.97 | (none) / (none) |
| 1dc.1024 | 20a | 19.31 | 0.97 | f / (none) |
| neu1g | 72a | 68.76 | 0.96 | a / a |
| vibra4 | 80a | 75.49 | 0.94 | a / a |
| cancer_100 | 26 | 24.08 | 0.93 | f / (none) |
| neu1 | 63a | 57.26 | 0.91 | a / a |
| trto4 | 190a | 172.64 | 0.91 | f / f |
| tiger_texture | 40a | 36.06 | 0.90 | a / a |
| swissroll | 133a | 119.18 | 0.90 | f / a |
| taha1a | 266 | 238.17 | 0.90 | (none) / (none) |
| Bst_jcbpaf2 | 95a | 83.64 | 0.88 | (none) / (none) |
| rabmo | 148 | 129.38 | 0.87 | a / (none) |
| torusg3-15 | 7 | 6.11 | 0.87 | a / (none) |
| neu2c | 139a | 117.12 | 0.84 | f / f |
| foot | 110 | 92.54 | 0.84 | a / (none) |
| neosfbr25 | 50 | 41.65 | 0.83 | a / (none) |
| cnhil10 | 35a | 28.37 | 0.81 | a / a |
| theta123 | 35 | 28.23 | 0.81 | f / (none) |
| biomedP | 35 | 27.53 | 0.79 | a / (none) |
| cphil12 | 1 | 0.77 | 0.77 | (none) / (none) |
| rendl1_2000_1e-6 | 61 | 46.97 | 0.77 | a / (none) |
| G59mc | 1 | 0.74 | 0.74 | a / (none) |
| theta12 | 21 | 15.08 | 0.72 | f / (none) |
| checker_1.5 | 3 | 2.05 | 0.68 | (none) / (none) |
| G48_mb | 1 | 0.66 | 0.66 | (none) / (none) |
| diamond_patch | 244a | 159.53 | 0.65 | a / a |
| vibra5 | 666a | 426.74 | 0.64 | a / a |
| neu3 | 23a | 13.61 | 0.59 | a / a |
| trto5 | 423a | 214.46 | 0.51 | f / a |
| ice_2.0 | 8 | 3.58 | 0.45 | (none) / (none) |
| neu3g | 69 | 29.85 | 0.43 | a / a |
| 1et.2048 | 23 | 9.69 | 0.42 | f / (none) |
| hamming_8_3_4 | 1 | 0.42 | 0.42 | a / (none) |
| prob_2_4_1 | 1 | 0.41 | 0.41 | (none) / (none) |
| inc_1200 | 685 | 276.99 | 0.40 | f / (none) |
| G55mc | 1 | 0.4 | 0.40 | a / (none) |
| CH2_1A1_STO-6GN8r14g1T2 | 8a | 3.14 | 0.39 | (none) / (none) |
| G48mc | 1 | 0.37 | 0.37 | a / (none) |
| hamming_9_5_6 | 1 | 0.36 | 0.36 | (none) / (none) |
| prob_2_4_0 | 1 | 0.36 | 0.36 | (none) / (none) |
| neu2 | 301a | 25.27 | 0.08 | a / a |
| biggs | f | 159.02 | – | f / f |
| rose15 | f | 196.69 | – | a / a |
| sensor_1000 | t | 12.34 | – | f / a |
