# The final PLATO campaign: results/mock_final_test

## 1e-8 (BRISK's default): ref8 against cand8 (73 instances with both)

- sum: ref8 4789.0 s, cand8 994.2 s (4.82x)
- shifted geometric mean (10 s): ref8 14.70 s, cand8 8.54 s (1.72x)
- ref8 statuses: OPT 64, RED 7, ND 2
- cand8 statuses: OPT 66, RED 5, ND 2
- cand8 against ref8: same status on 69; better on ['biomedP', 'diamond_patch', 'foot']; worse on ['inc_1200']
- objectives differing beyond the errors: ['diamond_patch', 'swissroll']
- the largest spreads of repeated runs (max/min): G55mc ref8 2.24, rabmo ref8 2.22, mater-6 ref8 2.07, neosfbr25 ref8 1.85, inc_1200 ref8 1.77, sensor_1000 ref8 1.66

| instance | ref8 s | cand8 s | ref8/cand8 | status (ref8, cand8) | max DIMACS (ref8, cand8) | runs |
|---|---|---|---|---|---|---|
| theta123 | 1501.1 | 76.2 | 19.69x | OPT, OPT | 1.0e-12, 1.0e-12 | 1, 1 |
| biomedP | 760.8 | 97.4 | 7.81x | RED, OPT | 1.1e-08, 1.5e-09 | 1, 1 |
| AlH_1-Sigma+_STO-6GN14r20g1T2_5 | 577.2 | 41.9 | 13.79x | OPT, OPT | 4.1e-10, 1.5e-09 | 1, 1 |
| diamond_patch | 376.1 | 73.4 | 5.12x | ND, RED | 1.3e-06, 1.3e-08 | 1, 1 |
| G60_mb | 235.2 | 53.5 | 4.39x | OPT, OPT | 2.3e-09, 2.5e-09 | 1, 1 |
| G60mc | 221.3 | 53.3 | 4.15x | OPT, OPT | 2.3e-09, 2.5e-09 | 1, 1 |
| theta102 | 175.9 | 35.4 | 4.97x | OPT, OPT | 1.0e-12, 1.0e-12 | 1, 1 |
| neosfbr30e8 | 174.2 | 62.0 | 2.81x | OPT, OPT | 5.3e-10, 5.3e-10 | 1, 1 |
| NH4+.1A1.STO6GN.r18 | 107.3 | 36.2 | 2.96x | RED, RED | 2.1e-07, 4.4e-08 | 1, 1 |
| shmup5 | 102.6 | 70.3 | 1.46x | OPT, OPT | 5.6e-09, 5.5e-09 | 1, 1 |
| inc_1200 | 55.6 | 25.4 | 2.19x | RED, ND | 6.7e-08, 1.0e-06 | 3, 3 |
| vibra5 | 47.2 | 26.8 | 1.76x | OPT, OPT | 1.0e-08, 1.0e-08 | 3, 3 |
| buck5 | 32.7 | 31.5 | 1.04x | OPT, OPT | 1.0e-09, 1.0e-08 | 3, 3 |
| theta12 | 27.1 | 12.8 | 2.11x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| NH3_1-A1_STO-6GN10r16g1T2_5 | 26.3 | 13.7 | 1.92x | OPT, OPT | 1.4e-10, 1.4e-10 | 3, 3 |
| swissroll | 25.0 | 25.6 | 0.98x | ND, ND | 3.9e-06, 2.5e-06 | 3, 3 |
| fap09 | 24.1 | 5.3 | 4.55x | OPT, OPT | 8.0e-10, 8.8e-10 | 3, 3 |
| H3O+_1-A1_STO-6GN10r16g1T2_5 | 23.9 | 12.9 | 1.86x | OPT, OPT | 1.9e-09, 1.9e-09 | 3, 3 |
| trto5 | 22.4 | 12.4 | 1.80x | OPT, OPT | 1.8e-09, 1.0e-08 | 3, 3 |
| foot | 19.3 | 13.0 | 1.48x | RED, OPT | 1.7e-08, 7.4e-09 | 3, 3 |
| G40_mb | 15.7 | 5.5 | 2.87x | OPT, OPT | 2.2e-09, 2.2e-09 | 3, 3 |
| tiger_texture | 15.4 | 9.6 | 1.61x | OPT, OPT | 2.2e-09, 2.4e-09 | 3, 3 |
| taha1c | 13.9 | 13.2 | 1.06x | OPT, OPT | 5.4e-10, 4.1e-10 | 3, 3 |
| NH2-.1A1.STO6G.r14 | 12.3 | 13.2 | 0.93x | OPT, OPT | 3.5e-09, 3.5e-09 | 3, 3 |
| G48_mb | 12.1 | 10.4 | 1.16x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| BH2_2A1_STO-6GN7r14g1T2 | 12.0 | 12.4 | 0.97x | OPT, OPT | 1.4e-09, 2.3e-09 | 3, 3 |
| broyden25 | 11.6 | 11.5 | 1.00x | OPT, OPT | 1.5e-11, 1.5e-11 | 3, 3 |
| sensor_1000 | 11.6 | 9.7 | 1.19x | OPT, OPT | 4.1e-09, 3.9e-09 | 3, 3 |
| shmup4 | 11.1 | 11.4 | 0.97x | RED, RED | 5.7e-07, 5.7e-07 | 3, 3 |
| 1tc.2048 | 10.3 | 9.8 | 1.05x | OPT, OPT | 1.1e-12, 1.0e-12 | 3, 3 |
| rendl1_2000_1e-6 | 10.0 | 4.6 | 2.20x | OPT, OPT | 2.3e-09, 3.1e-09 | 3, 3 |
| neosfbr25 | 10.0 | 6.3 | 1.59x | OPT, OPT | 8.8e-10, 8.7e-10 | 3, 3 |
| reimer5 | 9.9 | 6.6 | 1.50x | OPT, OPT | 1.2e-11, 6.5e-12 | 3, 3 |
| CH2_1A1_STO-6GN8r14g1T2 | 9.8 | 10.3 | 0.95x | OPT, OPT | 3.3e-09, 3.3e-09 | 3, 3 |
| 1et.2048 | 7.6 | 8.5 | 0.89x | OPT, OPT | 1.0e-12, 1.0e-12 | 3, 3 |
| hand | 7.2 | 2.8 | 2.54x | OPT, OPT | 5.4e-09, 5.4e-09 | 3, 3 |
| vibra4 | 6.6 | 6.3 | 1.05x | OPT, OPT | 1.0e-09, 1.0e-09 | 3, 3 |
| 1dc.1024 | 5.9 | 4.3 | 1.35x | OPT, OPT | 1.0e-12, 4.4e-11 | 3, 3 |
| neu2c | 5.4 | 5.1 | 1.06x | OPT, OPT | 7.0e-10, 5.6e-10 | 3, 3 |
| cancer_100 | 5.4 | 4.4 | 1.21x | OPT, OPT | 4.3e-09, 4.3e-09 | 3, 3 |
| 1zc.1024 | 5.3 | 4.8 | 1.09x | OPT, OPT | 2.7e-09, 2.7e-09 | 3, 3 |
| yalsdp | 3.8 | 3.1 | 1.22x | OPT, OPT | 2.1e-11, 2.1e-11 | 3, 3 |
| mater-6 | 3.7 | 3.8 | 0.96x | OPT, OPT | 1.0e-11, 1.0e-11 | 3, 3 |
| taha1a | 3.6 | 3.8 | 0.95x | OPT, OPT | 6.0e-10, 6.5e-10 | 3, 3 |
| rose15 | 3.6 | 1.8 | 1.97x | OPT, OPT | 9.2e-09, 1.7e-09 | 3, 3 |
| p_auss2_3.0 | 3.5 | 3.4 | 1.03x | OPT, OPT | 6.4e-14, 6.4e-14 | 3, 3 |
| rabmo | 3.4 | 2.8 | 1.25x | OPT, OPT | 1.0e-10, 9.3e-11 | 3, 3 |
| chs_5000 | 2.9 | 3.2 | 0.91x | OPT, OPT | 8.8e-10, 8.8e-10 | 3, 3 |
| trto4 | 2.3 | 2.3 | 1.01x | RED, RED | 1.0e-07, 1.0e-07 | 3, 3 |
| Bst_jcbpaf2 | 2.2 | 2.5 | 0.87x | OPT, OPT | 1.6e-09, 4.4e-09 | 3, 3 |
| Bex2_1_5 | 2.0 | 2.3 | 0.89x | OPT, OPT | 9.9e-09, 9.8e-09 | 3, 3 |
| hamming_9_5_6 | 2.0 | 2.0 | 0.99x | OPT, OPT | 3.8e-10, 3.8e-10 | 3, 3 |
| e_moment_quadknap_17_100_0.5_2_2 | 1.8 | 1.5 | 1.22x | OPT, OPT | 7.3e-12, 4.7e-12 | 3, 3 |
| ice_2.0 | 1.6 | 1.6 | 0.97x | OPT, OPT | 4.3e-14, 4.3e-14 | 3, 3 |
| G59mc | 1.4 | 1.4 | 1.00x | OPT, OPT | 9.2e-13, 9.2e-13 | 3, 3 |
| taha1b | 1.2 | 1.8 | 0.67x | RED, RED | 2.1e-08, 2.1e-08 | 3, 3 |
| torusg3-15 | 1.0 | 1.1 | 0.97x | OPT, OPT | 1.1e-12, 1.1e-12 | 3, 3 |
| hamming_8_3_4 | 0.7 | 0.7 | 1.00x | OPT, OPT | 1.8e-10, 1.8e-10 | 3, 3 |
| e_moment_stable_17_0.5_2_2 | 0.6 | 0.6 | 1.00x | OPT, OPT | 9.5e-11, 9.5e-11 | 3, 3 |
| G55mc | 0.6 | 0.6 | 0.97x | OPT, OPT | 7.0e-14, 7.0e-14 | 3, 3 |
| biggs | 0.6 | 1.2 | 0.53x | OPT, OPT | 5.4e-09, 5.4e-09 | 3, 3 |
| spar060-020-1_LS | 0.5 | 1.0 | 0.50x | OPT, OPT | 1.4e-09, 1.4e-09 | 3, 3 |
| ros_2000 | 0.4 | 0.6 | 0.74x | OPT, OPT | 3.8e-09, 3.8e-09 | 3, 3 |
| checker_1.5 | 0.3 | 0.3 | 0.97x | OPT, OPT | 2.9e-14, 2.9e-14 | 3, 3 |
| neu1 | 0.2 | 0.2 | 0.99x | OPT, OPT | 7.1e-09, 7.1e-09 | 3, 3 |
| neu2 | 0.2 | 0.2 | 0.98x | OPT, OPT | 4.9e-09, 4.9e-09 | 3, 3 |
| neu2g | 0.2 | 0.2 | 0.99x | OPT, OPT | 4.2e-09, 4.2e-09 | 3, 3 |
| neu1g | 0.1 | 0.1 | 0.99x | OPT, OPT | 2.5e-10, 2.5e-10 | 3, 3 |
| G48mc | 0.1 | 0.1 | 1.08x | OPT, OPT | 5.6e-13, 5.6e-13 | 3, 3 |
| neu3g | 0.1 | 0.1 | 0.94x | OPT, OPT | 8.2e-09, 8.2e-09 | 3, 3 |
| cphil12 | 0.1 | 0.1 | 0.97x | OPT, OPT | 1.1e-10, 1.1e-10 | 3, 3 |
| neu3 | 0.0 | 0.0 | 0.93x | OPT, OPT | 5.8e-09, 5.8e-09 | 3, 3 |
| cnhil10 | 0.0 | 0.0 | 0.97x | OPT, OPT | 2.2e-09, 2.2e-09 | 3, 3 |

## Against the PLATO page (other machines: indicative only)

- cand8 (1e-8 (BRISK's default); results with max DIMACS <= 1e-6): faster than the page's fastest accurate code on 39, within 2x on 20, more than 2x slower on 13 (of 72)
  - more than 2x slower: G60_mb 53.5 s (cuLoRADS 1 s), G60mc 53.3 s (cuLoRADS 1 s), theta123 76.2 s (COPTPUB 2 s), NH4+.1A1.STO6GN.r18 36.2 s (cuLoRADS 2 s), theta102 35.4 s (COPTPUB 2 s), G48_mb 10.4 s (cuLoRADS 1 s), diamond_patch 73.4 s (COPTPUB 8 s), NH3_1-A1_STO-6GN10r16g1T2_5 13.7 s (cuLoRADS 2 s), theta12 12.8 s (COPTPUB 2 s), G40_mb 5.5 s (cuLoRADS 1 s), biomedP 97.4 s (COPTPUB 19 s), chs_5000 3.2 s (COPTPUB 1 s), hamming_9_5_6 2.0 s (BRISK 1 s)

- policy option mfg8 (against cand8 and ref8): neosfbr30e8 19.6 s OPT (cand8 62.0 s, ref8 174.2 s); theta102 11.9 s OPT (cand8 35.4 s, ref8 175.9 s); theta12 4.7 s OPT (cand8 12.8 s, ref8 27.1 s); theta123 51.3 s OPT (cand8 76.2 s, ref8 1501.1 s)
