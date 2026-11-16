# The final PLATO campaign: results/plato_h200_final

## 1e-8 (BRISK's default): ref8 against cand8 (73 instances with both)

- sum: ref8 4133.8 s, cand8 990.0 s (4.18x)
- shifted geometric mean (10 s): ref8 14.14 s, cand8 8.57 s (1.65x)
- ref8 statuses: OPT 64, RED 7, ND 2
- cand8 statuses: OPT 66, RED 5, ND 2
- cand8 against ref8: same status on 69; better on ['biomedP', 'diamond_patch', 'foot']; worse on ['inc_1200']
- objectives differing beyond the errors: ['diamond_patch', 'swissroll']
- the largest spreads of repeated runs (max/min): cphil12 ref8 1.55, e_moment_quadknap_17_100_0.5_2_2 cand8 1.38, neu1g cand8 1.38, Bex2_1_5 cand8 1.33, rose15 cand8 1.31, hand cand8 1.22

| instance | ref8 s | cand8 s | ref8/cand8 | status (ref8, cand8) | max DIMACS (ref8, cand8) | runs |
|---|---|---|---|---|---|---|
| theta123 | 1486.6 | 68.5 | 21.72x | OPT, OPT | 1.0e-12, 1.0e-12 | 2, 2 |
| biomedP | 585.5 | 95.3 | 6.14x | RED, OPT | 1.1e-08, 1.5e-09 | 2, 2 |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | 323.8 | 42.4 | 7.64x | OPT, OPT | 4.1e-10, 1.5e-09 | 2, 2 |
| diamond_patch | 260.1 | 74.0 | 3.52x | ND, RED | 1.3e-06, 1.3e-08 | 2, 2 |
| G60_mb | 199.2 | 53.3 | 3.74x | OPT, OPT | 2.3e-09, 2.5e-09 | 2, 2 |
| G60mc | 198.9 | 53.2 | 3.74x | OPT, OPT | 2.3e-09, 2.5e-09 | 2, 2 |
| theta102 | 165.9 | 35.8 | 4.64x | OPT, OPT | 1.0e-12, 1.0e-12 | 2, 2 |
| neosfbr30e8 | 157.2 | 62.3 | 2.53x | OPT, OPT | 5.3e-10, 5.3e-10 | 2, 2 |
| NH4+.1A1.STO6GN.r18 | 101.0 | 35.9 | 2.81x | RED, RED | 2.1e-07, 4.4e-08 | 2, 2 |
| shmup5 | 97.8 | 70.8 | 1.38x | OPT, OPT | 5.6e-09, 5.5e-09 | 2, 2 |
| inc_1200 | 55.6 | 25.7 | 2.17x | RED, ND | 6.7e-08, 1.0e-06 | 3, 3 |
| vibra5 | 47.1 | 26.9 | 1.75x | OPT, OPT | 1.0e-08, 1.0e-08 | 3, 3 |
| buck5 | 32.1 | 32.1 | 1.00x | OPT, OPT | 1.0e-09, 1.0e-08 | 3, 3 |
| theta12 | 27.3 | 13.0 | 2.09x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | 26.4 | 14.1 | 1.88x | OPT, OPT | 1.4e-10, 1.4e-10 | 3, 3 |
| swissroll | 25.1 | 25.9 | 0.97x | ND, ND | 3.9e-06, 2.5e-06 | 3, 3 |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | 24.1 | 13.4 | 1.80x | OPT, OPT | 1.9e-09, 1.9e-09 | 3, 3 |
| fap09 | 23.8 | 5.5 | 4.32x | OPT, OPT | 8.0e-10, 8.8e-10 | 3, 3 |
| trto5 | 22.4 | 12.8 | 1.76x | OPT, OPT | 1.8e-09, 1.0e-08 | 3, 3 |
| foot | 19.3 | 12.7 | 1.52x | RED, OPT | 1.7e-08, 7.4e-09 | 3, 3 |
| G40_mb | 15.8 | 5.8 | 2.74x | OPT, OPT | 2.2e-09, 2.2e-09 | 3, 3 |
| tiger_texture | 15.5 | 10.4 | 1.49x | OPT, OPT | 2.2e-09, 1.8e-09 | 3, 3 |
| taha1c | 13.8 | 13.5 | 1.02x | OPT, OPT | 5.4e-10, 4.1e-10 | 3, 3 |
| NH2-.1A1.STO6G.r14 | 12.4 | 12.4 | 1.00x | OPT, OPT | 3.5e-09, 3.5e-09 | 3, 3 |
| G48_mb | 12.2 | 9.6 | 1.27x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| BH2_2A1_STO-6GN7r14g1T2 | 12.1 | 12.1 | 1.00x | OPT, OPT | 1.4e-09, 1.4e-09 | 3, 3 |
| broyden25 | 11.6 | 11.6 | 1.01x | OPT, OPT | 1.5e-11, 1.5e-11 | 3, 3 |
| sensor_1000 | 11.5 | 10.3 | 1.12x | OPT, OPT | 4.1e-09, 3.9e-09 | 3, 3 |
| shmup4 | 11.2 | 10.7 | 1.04x | RED, RED | 5.7e-07, 5.7e-07 | 3, 3 |
| 1tc.2048 | 10.3 | 9.9 | 1.04x | OPT, OPT | 1.1e-12, 1.0e-12 | 3, 3 |
| neosfbr25 | 10.0 | 6.4 | 1.56x | OPT, OPT | 8.8e-10, 8.7e-10 | 3, 3 |
| rendl1_2000_1e-6 | 10.0 | 5.2 | 1.91x | OPT, OPT | 2.3e-09, 2.5e-09 | 3, 3 |
| reimer5 | 9.9 | 6.8 | 1.46x | OPT, OPT | 1.2e-11, 6.5e-12 | 3, 3 |
| CH2_1A1_STO-6GN8r14g1T2 | 9.8 | 9.8 | 0.99x | OPT, OPT | 3.3e-09, 3.3e-09 | 3, 3 |
| 1et.2048 | 7.7 | 7.7 | 1.00x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| hand | 7.2 | 3.3 | 2.20x | OPT, OPT | 5.4e-09, 5.4e-09 | 3, 3 |
| vibra4 | 6.8 | 6.8 | 0.99x | OPT, OPT | 1.0e-09, 1.0e-09 | 3, 3 |
| 1dc.1024 | 5.9 | 4.7 | 1.25x | OPT, OPT | 1.0e-12, 4.4e-11 | 3, 3 |
| neu2c | 5.4 | 5.4 | 1.00x | OPT, OPT | 7.0e-10, 5.6e-10 | 3, 3 |
| cancer_100 | 5.3 | 4.4 | 1.21x | OPT, OPT | 4.3e-09, 4.3e-09 | 3, 3 |
| 1zc.1024 | 5.3 | 5.3 | 1.00x | OPT, OPT | 2.7e-09, 2.7e-09 | 3, 3 |
| yalsdp | 3.9 | 3.5 | 1.12x | OPT, OPT | 2.1e-11, 2.1e-11 | 3, 3 |
| mater-6 | 3.7 | 3.6 | 1.03x | OPT, OPT | 1.0e-11, 1.0e-11 | 3, 3 |
| taha1a | 3.6 | 4.1 | 0.88x | OPT, OPT | 6.0e-10, 6.5e-10 | 3, 3 |
| rose15 | 3.6 | 2.2 | 1.65x | OPT, OPT | 9.2e-09, 1.7e-09 | 3, 3 |
| rabmo | 3.5 | 3.0 | 1.17x | OPT, OPT | 1.0e-10, 9.3e-11 | 3, 3 |
| p_auss2_3.0 | 3.5 | 3.4 | 1.01x | OPT, OPT | 6.4e-14, 6.4e-14 | 3, 3 |
| chs_5000 | 2.9 | 2.9 | 0.99x | OPT, OPT | 8.8e-10, 8.8e-10 | 3, 3 |
| trto4 | 2.3 | 2.2 | 1.02x | RED, RED | 1.0e-07, 1.0e-07 | 3, 3 |
| Bst_jcbpaf2 | 2.2 | 2.9 | 0.75x | OPT, OPT | 1.6e-09, 4.4e-09 | 3, 3 |
| hamming_9_5_6 | 2.0 | 2.0 | 1.00x | OPT, OPT | 3.8e-10, 3.8e-10 | 3, 3 |
| Bex2_1_5 | 2.0 | 2.7 | 0.76x | OPT, OPT | 9.9e-09, 9.8e-09 | 3, 3 |
| e_moment_quadknap_17_100_0.5_2_2 | 1.8 | 1.8 | 0.98x | OPT, OPT | 7.3e-12, 4.7e-12 | 3, 3 |
| ice_2.0 | 1.6 | 1.6 | 0.96x | OPT, OPT | 4.3e-14, 4.3e-14 | 3, 3 |
| G59mc | 1.4 | 1.4 | 1.03x | OPT, OPT | 9.2e-13, 9.2e-13 | 3, 3 |
| taha1b | 1.2 | 1.2 | 1.00x | RED, RED | 2.1e-08, 2.1e-08 | 3, 3 |
| torusg3-15 | 1.0 | 1.0 | 0.99x | OPT, OPT | 1.1e-12, 1.1e-12 | 3, 3 |
| hamming_8_3_4 | 0.8 | 0.8 | 1.01x | OPT, OPT | 1.8e-10, 1.8e-10 | 3, 3 |
| G55mc | 0.6 | 0.6 | 1.00x | OPT, OPT | 7.0e-14, 7.0e-14 | 3, 3 |
| e_moment_stable_17_0.5_2_2 | 0.6 | 0.6 | 0.97x | OPT, OPT | 9.5e-11, 9.5e-11 | 3, 3 |
| biggs | 0.6 | 0.6 | 1.00x | OPT, OPT | 5.4e-09, 5.4e-09 | 3, 3 |
| spar060-020-1_LS | 0.5 | 0.5 | 1.00x | OPT, OPT | 1.4e-09, 1.4e-09 | 3, 3 |
| ros_2000 | 0.4 | 0.4 | 0.98x | OPT, OPT | 3.8e-09, 3.8e-09 | 3, 3 |
| checker_1.5 | 0.3 | 0.3 | 0.97x | OPT, OPT | 2.9e-14, 2.9e-14 | 3, 3 |
| neu1 | 0.2 | 0.2 | 0.98x | OPT, OPT | 7.1e-09, 7.1e-09 | 3, 3 |
| neu2 | 0.2 | 0.2 | 0.98x | OPT, OPT | 4.9e-09, 4.9e-09 | 3, 3 |
| neu2g | 0.2 | 0.2 | 0.99x | OPT, OPT | 4.2e-09, 4.2e-09 | 3, 3 |
| neu1g | 0.1 | 0.1 | 0.99x | OPT, OPT | 2.5e-10, 2.5e-10 | 3, 3 |
| G48mc | 0.1 | 0.1 | 1.00x | OPT, OPT | 5.6e-13, 5.6e-13 | 3, 3 |
| neu3g | 0.1 | 0.1 | 0.95x | OPT, OPT | 8.2e-09, 8.2e-09 | 3, 3 |
| cphil12 | 0.1 | 0.1 | 0.97x | OPT, OPT | 1.1e-10, 1.1e-10 | 3, 3 |
| neu3 | 0.0 | 0.0 | 0.95x | OPT, OPT | 5.8e-09, 5.8e-09 | 3, 3 |
| cnhil10 | 0.0 | 0.0 | 0.95x | OPT, OPT | 2.2e-09, 2.2e-09 | 3, 3 |

## 1e-6 (-acc low): ref6 against cand6 (73 instances with both)

- sum: ref6 2927.2 s, cand6 800.6 s (3.66x)
- shifted geometric mean (10 s): ref6 11.57 s, cand6 7.23 s (1.60x)
- ref6 statuses: OPT 70, RED 3, ND 0
- cand6 statuses: OPT 70, RED 3, ND 0
- cand6 against ref6: same status on 73; better on none; worse on none
- objectives differing beyond the errors: ['diamond_patch', 'swissroll']
- the largest spreads of repeated runs (max/min): neu2 cand6 2.13, rose15 cand6 1.50, e_moment_quadknap_17_100_0.5_2_2 cand6 1.47, Bex2_1_5 cand6 1.24, hand cand6 1.23, rabmo cand6 1.21

| instance | ref6 s | cand6 s | ref6/cand6 | status (ref6, cand6) | max DIMACS (ref6, cand6) | runs |
|---|---|---|---|---|---|---|
| theta123 | 1131.0 | 85.5 | 13.22x | OPT, OPT | 2.7e-11, 2.7e-11 | 2, 2 |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | 217.7 | 30.6 | 7.12x | OPT, OPT | 2.8e-07, 2.8e-07 | 2, 2 |
| biomedP | 198.8 | 53.0 | 3.75x | OPT, OPT | 2.8e-07, 9.5e-07 | 2, 2 |
| diamond_patch | 194.6 | 72.3 | 2.69x | OPT, OPT | 3.2e-07, 2.0e-08 | 2, 2 |
| G60mc | 180.4 | 44.0 | 4.10x | OPT, OPT | 3.6e-07, 3.6e-07 | 2, 2 |
| G60_mb | 179.6 | 44.1 | 4.07x | OPT, OPT | 3.6e-07, 3.6e-07 | 2, 2 |
| neosfbr30e8 | 143.6 | 59.7 | 2.41x | OPT, OPT | 4.4e-07, 4.3e-07 | 2, 2 |
| theta102 | 129.8 | 28.6 | 4.53x | OPT, OPT | 7.3e-11, 7.3e-11 | 2, 2 |
| NH4+.1A1.STO6GN.r18 | 71.1 | 21.6 | 3.29x | OPT, OPT | 2.1e-07, 1.8e-07 | 2, 2 |
| inc_1200 | 41.5 | 17.9 | 2.32x | OPT, OPT | 6.7e-08, 2.0e-08 | 3, 3 |
| vibra5 | 34.6 | 24.2 | 1.43x | OPT, OPT | 1.0e-08, 1.0e-08 | 3, 3 |
| shmup5 | 33.6 | 28.5 | 1.18x | OPT, OPT | 4.9e-07, 9.7e-07 | 2, 2 |
| theta12 | 32.6 | 18.6 | 1.75x | OPT, OPT | 2.6e-12, 2.6e-12 | 3, 3 |
| swissroll | 25.3 | 25.8 | 0.98x | RED, RED | 3.9e-06, 2.5e-06 | 3, 3 |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | 22.1 | 12.0 | 1.84x | OPT, OPT | 8.2e-08, 8.2e-08 | 3, 3 |
| buck5 | 22.1 | 21.6 | 1.02x | RED, RED | 1.4e-06, 2.4e-06 | 3, 3 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | 21.4 | 11.5 | 1.86x | OPT, OPT | 1.9e-07, 1.9e-07 | 3, 3 |
| fap09 | 19.4 | 5.1 | 3.83x | OPT, OPT | 2.9e-07, 2.9e-07 | 3, 3 |
| G40_mb | 14.4 | 5.4 | 2.65x | OPT, OPT | 1.2e-07, 1.2e-07 | 3, 3 |
| foot | 13.8 | 7.2 | 1.91x | OPT, OPT | 7.0e-07, 7.0e-07 | 3, 3 |
| G48_mb | 12.1 | 9.7 | 1.25x | OPT, OPT | 4.1e-10, 4.1e-10 | 3, 3 |
| taha1c | 11.0 | 11.5 | 0.96x | OPT, OPT | 6.7e-08, 4.9e-08 | 3, 3 |
| broyden25 | 11.0 | 11.0 | 1.00x | OPT, OPT | 5.7e-07, 5.7e-07 | 3, 3 |
| sensor_1000 | 10.6 | 9.6 | 1.11x | OPT, OPT | 9.9e-07, 9.9e-07 | 3, 3 |
| 1tc.2048 | 9.9 | 9.9 | 1.00x | OPT, OPT | 3.2e-10, 3.8e-12 | 3, 3 |
| tiger_texture | 9.7 | 8.3 | 1.18x | RED, RED | 1.8e-06, 1.4e-06 | 3, 3 |
| reimer5 | 9.3 | 6.5 | 1.42x | OPT, OPT | 9.0e-11, 6.8e-09 | 3, 3 |
| BH2_2A1_STO-6GN7r14g1T2 | 8.5 | 8.5 | 1.00x | OPT, OPT | 3.2e-07, 3.2e-07 | 3, 3 |
| 1et.2048 | 8.2 | 8.3 | 0.99x | OPT, OPT | 1.6e-11, 1.6e-11 | 3, 3 |
| neosfbr25 | 7.9 | 5.6 | 1.41x | OPT, OPT | 5.0e-08, 5.1e-08 | 3, 3 |
| CH2_1A1_STO-6GN8r14g1T2 | 7.0 | 7.0 | 1.00x | OPT, OPT | 3.4e-07, 3.4e-07 | 3, 3 |
| shmup4 | 7.0 | 6.5 | 1.07x | OPT, OPT | 5.7e-07, 5.7e-07 | 3, 3 |
| NH2-.1A1.STO6G.r14 | 6.9 | 6.8 | 1.02x | OPT, OPT | 2.1e-07, 2.1e-07 | 3, 3 |
| rendl1_2000_1e-6 | 6.9 | 4.2 | 1.66x | OPT, OPT | 8.7e-07, 8.7e-07 | 3, 3 |
| trto5 | 6.9 | 6.7 | 1.03x | OPT, OPT | 9.5e-07, 3.7e-07 | 3, 3 |
| hand | 6.9 | 3.3 | 2.10x | OPT, OPT | 1.3e-07, 1.3e-07 | 3, 3 |
| cancer_100 | 5.3 | 4.4 | 1.21x | OPT, OPT | 6.8e-07, 6.8e-07 | 3, 3 |
| 1dc.1024 | 5.3 | 4.5 | 1.18x | OPT, OPT | 1.0e-11, 1.0e-11 | 3, 3 |
| 1zc.1024 | 4.9 | 5.0 | 0.98x | OPT, OPT | 7.4e-08, 7.4e-08 | 3, 3 |
| neu2c | 4.5 | 4.8 | 0.95x | OPT, OPT | 5.4e-07, 5.8e-07 | 3, 3 |
| yalsdp | 3.8 | 3.5 | 1.10x | OPT, OPT | 2.1e-11, 2.1e-11 | 3, 3 |
| p_auss2_3.0 | 3.4 | 3.3 | 1.02x | OPT, OPT | 1.8e-18, 1.8e-18 | 3, 3 |
| mater-6 | 3.2 | 3.2 | 0.99x | OPT, OPT | 8.1e-10, 8.1e-10 | 3, 3 |
| rabmo | 2.9 | 2.8 | 1.07x | OPT, OPT | 1.6e-08, 1.5e-08 | 3, 3 |
| taha1a | 2.9 | 3.5 | 0.84x | OPT, OPT | 6.0e-08, 6.0e-08 | 3, 3 |
| chs_5000 | 2.7 | 2.7 | 1.01x | OPT, OPT | 2.5e-07, 2.5e-07 | 3, 3 |
| vibra4 | 2.4 | 2.5 | 0.95x | OPT, OPT | 8.4e-07, 8.3e-07 | 3, 3 |
| hamming_9_5_6 | 2.0 | 2.0 | 1.00x | OPT, OPT | 3.8e-08, 3.8e-08 | 3, 3 |
| Bst_jcbpaf2 | 2.0 | 2.5 | 0.78x | OPT, OPT | 8.2e-07, 8.2e-07 | 3, 3 |
| Bex2_1_5 | 1.9 | 2.6 | 0.74x | OPT, OPT | 2.6e-07, 2.6e-07 | 3, 3 |
| rose15 | 1.6 | 1.6 | 1.05x | OPT, OPT | 5.8e-07, 6.1e-07 | 3, 3 |
| trto4 | 1.5 | 1.5 | 1.02x | OPT, OPT | 8.9e-07, 8.9e-07 | 3, 3 |
| e_moment_quadknap_17_100_0.5_2_2 | 1.4 | 1.6 | 0.89x | OPT, OPT | 5.0e-08, 5.0e-08 | 3, 3 |
| G59mc | 1.1 | 1.1 | 1.00x | OPT, OPT | 1.1e-11, 1.1e-11 | 3, 3 |
| taha1b | 1.0 | 1.0 | 0.99x | OPT, OPT | 1.5e-07, 1.5e-07 | 3, 3 |
| torusg3-15 | 0.8 | 0.8 | 0.99x | OPT, OPT | 3.7e-11, 3.7e-11 | 3, 3 |
| ice_2.0 | 0.8 | 0.8 | 0.96x | OPT, OPT | 1.6e-12, 1.6e-12 | 3, 3 |
| hamming_8_3_4 | 0.7 | 0.7 | 1.00x | OPT, OPT | 6.5e-09, 6.5e-09 | 3, 3 |
| e_moment_stable_17_0.5_2_2 | 0.6 | 0.6 | 1.01x | OPT, OPT | 4.0e-09, 4.0e-09 | 3, 3 |
| biggs | 0.6 | 0.6 | 0.98x | OPT, OPT | 1.3e-07, 1.3e-07 | 3, 3 |
| G55mc | 0.4 | 0.4 | 1.00x | OPT, OPT | 2.6e-10, 2.6e-10 | 3, 3 |
| spar060-020-1_LS | 0.4 | 0.4 | 0.99x | OPT, OPT | 7.2e-07, 7.2e-07 | 3, 3 |
| ros_2000 | 0.4 | 0.4 | 0.98x | OPT, OPT | 6.4e-07, 6.4e-07 | 3, 3 |
| checker_1.5 | 0.2 | 0.2 | 0.96x | OPT, OPT | 2.5e-12, 2.5e-12 | 3, 3 |
| neu1 | 0.2 | 0.2 | 0.99x | OPT, OPT | 1.1e-07, 1.1e-07 | 3, 3 |
| neu2 | 0.2 | 0.2 | 0.98x | OPT, OPT | 4.9e-08, 4.9e-08 | 3, 3 |
| neu2g | 0.2 | 0.2 | 0.99x | OPT, OPT | 3.5e-07, 3.5e-07 | 3, 3 |
| neu1g | 0.1 | 0.1 | 0.99x | OPT, OPT | 3.0e-08, 3.0e-08 | 3, 3 |
| G48mc | 0.1 | 0.1 | 1.10x | OPT, OPT | 7.6e-11, 7.6e-11 | 3, 3 |
| neu3g | 0.1 | 0.1 | 0.97x | OPT, OPT | 2.3e-07, 2.3e-07 | 3, 3 |
| cphil12 | 0.1 | 0.1 | 0.96x | OPT, OPT | 1.1e-08, 1.1e-08 | 3, 3 |
| neu3 | 0.0 | 0.0 | 0.95x | OPT, OPT | 7.4e-07, 7.4e-07 | 3, 3 |
| cnhil10 | 0.0 | 0.0 | 0.94x | OPT, OPT | 2.1e-07, 2.1e-07 | 3, 3 |

## Against the PLATO page (other machines: indicative only)

- cand8 (1e-8 (BRISK's default); results with max DIMACS <= 1e-6, recomputed on the original data for 69, else the log's): faster than the page's fastest accurate code on 37, within 2x on 21, more than 2x slower on 13 (of 71)
  - more than 2x slower: G60_mb 53.3 s (cuLoRADS 1 s), G60mc 53.2 s (cuLoRADS 1 s), theta123 68.5 s (COPTPUB 2 s), NH4+.1A1.STO6GN.r18 35.9 s (cuLoRADS 2 s), theta102 35.8 s (COPTPUB 2 s), G48_mb 9.6 s (cuLoRADS 1 s), diamond_patch 74.0 s (COPTPUB 8 s), NH3_1-A1_STO-6GN10r16g1T2_5 14.1 s (cuLoRADS 2 s), theta12 13.0 s (COPTPUB 2 s), G40_mb 5.8 s (cuLoRADS 1 s), biomedP 95.3 s (COPTPUB 19 s), chs_5000 2.9 s (COPTPUB 1 s), hamming_9_5_6 2.0 s (BRISK 1 s)
- ref8 (1e-8 (BRISK's default); results with max DIMACS <= 1e-6, recomputed on the original data for 69, else the log's): faster than the page's fastest accurate code on 31, within 2x on 24, more than 2x slower on 16 (of 71)
- cand6 (1e-6 (-acc low); results with max DIMACS <= 1e-6, recomputed on the original data for 69, else the log's): faster than the page's fastest accurate code on 46, within 2x on 12, more than 2x slower on 13 (of 71)
  - more than 2x slower: G60_mb 44.1 s (cuLoRADS 1 s), G60mc 44.0 s (cuLoRADS 1 s), theta123 85.5 s (COPTPUB 2 s), theta102 28.6 s (COPTPUB 2 s), NH4+.1A1.STO6GN.r18 21.6 s (cuLoRADS 2 s), G48_mb 9.7 s (cuLoRADS 1 s), theta12 18.6 s (COPTPUB 2 s), diamond_patch 72.3 s (COPTPUB 8 s), NH3_1-A1_STO-6GN10r16g1T2_5 11.5 s (cuLoRADS 2 s), G40_mb 5.4 s (cuLoRADS 1 s), biomedP 53.0 s (COPTPUB 19 s), chs_5000 2.7 s (COPTPUB 1 s), hamming_9_5_6 2.0 s (BRISK 1 s)
- ref6 (1e-6 (-acc low); results with max DIMACS <= 1e-6, recomputed on the original data for 69, else the log's): faster than the page's fastest accurate code on 47, within 2x on 7, more than 2x slower on 17 (of 71)

- policy option mfg8 (against cand8 and ref8): neosfbr30e8 19.7 s OPT (cand8 62.3 s, ref8 157.2 s); theta102 12.0 s OPT (cand8 35.8 s, ref8 165.9 s); theta12 4.7 s OPT (cand8 13.0 s, ref8 27.3 s); theta123 48.7 s OPT (cand8 68.5 s, ref8 1486.6 s)
  - cand8 with mfg8 on its 4 instances: sum 895.6 s (4.62x against ref8), shifted geometric mean 7.98 s (1.77x)
- policy option mfg6 (against cand6 and ref6): neosfbr30e8 17.2 s OPT (cand6 59.7 s, ref6 143.6 s); theta102 10.4 s OPT (cand6 28.6 s, ref6 129.8 s); theta12 4.5 s OPT (cand6 18.6 s, ref6 32.6 s); theta123 41.1 s OPT (cand6 85.5 s, ref6 1131.0 s)
  - cand6 with mfg6 on its 4 instances: sum 681.3 s (4.30x against ref6), shifted geometric mean 6.56 s (1.76x)
