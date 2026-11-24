## Table 1. PLATO75: qualified runs, SGM10 and the common-feasible subset (A = path off, B = CUSKY_STRUCT=1)

| accuracy | node3 A | node3 B | sum A | sum B | SGM10 node3 A | SGM10 node3 B | SGM10 sum A | SGM10 sum B | both qualified (node3) | its SGM10 A | its SGM10 B | attempted A/B | ended normally A/B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1e-4 | 70 | 70 | 75 | 75 | 16.1 | 16.1 | 7.23 | 7.26 | 70 | 6.98 | 7 | 75/75 | 75/75 |
| 1e-6 | 67 | 67 | 73 | 73 | 25.4 | 25.5 | 11.5 | 11.6 | 67 | 7.89 | 7.94 | 75/75 | 75/75 |
| 1e-8 | 55 | 55 | 69 | 69 | 95.3 | 95.5 | 22 | 22.1 | 55 | 9.55 | 9.6 | 75/75 | 75/75 |

SGM10: shifted geometric mean (s = 10 s) of the cells' median wall times, an unqualified attempted cell counted 10,800 s; seconds.

## Table 2. PLATO75: where the structured path acted, and every cell whose outcome differs

| instance | accuracy | chain found | structured order | GPU factorizations | A: status, time s, node3, sum | B: status, time s, node3, sum | same iterations |
|---|---|---|---|---|---|---|---|
| broyden25 | 1e-4 | yes | no | 0 | OPTIMAL, 10.6, 1.8e-07, 1.8e-07 | OPTIMAL, 11.2, 1.8e-07, 1.8e-07 | yes |
| chs_5000 | 1e-4 | yes | no | 0 | OPTIMAL, 2.91, 2.2e-05, 2.2e-05 | OPTIMAL, 3.3, 2.2e-05, 2.2e-05 | yes |
| cnhil10 | 1e-4 | yes | no | 0 | OPTIMAL, 0.16, 2.9e-05, 2.9e-05 | OPTIMAL, 0.163, 2.9e-05, 2.9e-05 | yes |
| cphil12 | 1e-4 | yes | no | 0 | OPTIMAL, 0.195, 1.7e-05, 1.1e-06 | OPTIMAL, 0.196, 1.7e-05, 1.1e-06 | yes |
| e_moment_stable_17_0.5_2_2 | 1e-4 | yes | no | 0 | OPTIMAL, 0.687, 9.7e-07, 4.5e-07 | OPTIMAL, 0.874, 9.7e-07, 4.5e-07 | yes |
| mater-6 | 1e-4 | yes | no | 0 | OPTIMAL, 3.58, 3.6e-08, 1.9e-08 | OPTIMAL, 3.72, 3.6e-08, 1.9e-08 | yes |
| ros_2000 | 1e-4 | yes | no | 0 | OPTIMAL, 0.543, 5.4e-05, 5.4e-05 | OPTIMAL, 0.562, 5.4e-05, 5.4e-05 | yes |
| taha1b | 1e-4 | yes | no | 0 | OPTIMAL, 1.07, 1.6e-05, 1.6e-05 | OPTIMAL, 1.05, 1.6e-05, 1.6e-05 | yes |
| broyden25 | 1e-6 | yes | no | 0 | OPTIMAL, 11.5, 5.7e-07, 5.7e-07 | OPTIMAL, 12.4, 5.7e-07, 5.7e-07 | yes |
| chs_5000 | 1e-6 | yes | no | 0 | OPTIMAL, 3.1, 2.5e-07, 2.5e-07 | OPTIMAL, 3.41, 2.5e-07, 2.5e-07 | yes |
| cnhil10 | 1e-6 | yes | no | 0 | OPTIMAL, 0.176, 2.1e-07, 2.1e-07 | OPTIMAL, 0.184, 2.1e-07, 2.1e-07 | yes |
| cphil12 | 1e-6 | yes | no | 0 | OPTIMAL, 0.197, 1.7e-07, 1.1e-08 | OPTIMAL, 0.21, 1.7e-07, 1.1e-08 | yes |
| e_moment_stable_17_0.5_2_2 | 1e-6 | yes | no | 0 | OPTIMAL, 0.769, 8.7e-09, 4.0e-09 | OPTIMAL, 0.926, 8.7e-09, 4.0e-09 | yes |
| mater-6 | 1e-6 | yes | no | 0 | OPTIMAL, 3.74, 1.5e-09, 8.1e-10 | OPTIMAL, 3.92, 1.5e-09, 8.1e-10 | yes |
| ros_2000 | 1e-6 | yes | no | 0 | OPTIMAL, 0.574, 6.4e-07, 6.4e-07 | OPTIMAL, 0.636, 6.4e-07, 6.4e-07 | yes |
| taha1b | 1e-6 | yes | no | 0 | OPTIMAL, 1.15, 1.5e-07, 1.5e-07 | OPTIMAL, 1.2, 1.5e-07, 1.5e-07 | yes |
| broyden25 | 1e-8 | yes | no | 0 | OPTIMAL, 11.8, 1.5e-11, 1.5e-11 | OPTIMAL, 12.8, 1.5e-11, 1.5e-11 | yes |
| chs_5000 | 1e-8 | yes | no | 0 | OPTIMAL, 3.17, 8.8e-10, 8.8e-10 | OPTIMAL, 3.67, 8.8e-10, 8.8e-10 | yes |
| cnhil10 | 1e-8 | yes | no | 0 | OPTIMAL, 0.169, 4.0e-09, 2.2e-09 | OPTIMAL, 0.178, 4.0e-09, 2.2e-09 | yes |
| cphil12 | 1e-8 | yes | no | 0 | OPTIMAL, 0.209, 1.7e-09, 1.1e-10 | OPTIMAL, 0.205, 1.7e-09, 1.1e-10 | yes |
| e_moment_stable_17_0.5_2_2 | 1e-8 | yes | no | 0 | OPTIMAL, 0.787, 2.1e-10, 9.5e-11 | OPTIMAL, 0.979, 2.1e-10, 9.5e-11 | yes |
| mater-6 | 1e-8 | yes | no | 0 | OPTIMAL, 4.15, 2.1e-11, 1.0e-11 | OPTIMAL, 4.27, 2.1e-11, 1.0e-11 | yes |
| ros_2000 | 1e-8 | yes | no | 0 | OPTIMAL, 0.619, 3.8e-09, 3.8e-09 | OPTIMAL, 0.648, 3.8e-09, 3.8e-09 | yes |
| taha1b | 1e-8 | yes | no | 0 | SOLVED TO REDUCED ACCURACY, 1.39, 3.5e-10, 3.5e-10 | SOLVED TO REDUCED ACCURACY, 1.45, 3.5e-10, 3.5e-10 | yes |

## Table 3. PushT and PushBox (research report only; never on the website)

| problem | accuracy | A: status | A: time s | A: its | A: node3 | A: sum | B: status | B: time s | B: its | B: node3 | B: sum | speed-up A/B | B: order (flops) | B: GPU factorizations |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PushT_N005 | 1e-4 | OPTIMAL | 10.1 | 22 | 6.6e-07 | 6.6e-07 | OPTIMAL | 10.9 | 22 | 6.6e-07 | 6.6e-07 | 0.93 | BRISK (1.7e+10 vs 1.7e+10) | 0 |
| PushT_N005 | 1e-6 | OPTIMAL | 19.8 | 25 | 3.3e-09 | 3.3e-09 | OPTIMAL | 20.4 | 25 | 3.3e-09 | 3.3e-09 | 0.97 | BRISK (1.7e+10 vs 1.7e+10) | 0 |
| PushT_N005 | 1e-8 | OPTIMAL | 27.2 | 28 | 2.0e-10 | 2.0e-10 | OPTIMAL | 27.8 | 28 | 2.0e-10 | 2.0e-10 | 0.98 | BRISK (1.7e+10 vs 1.7e+10) | 0 |
| PushT_N010 | 1e-4 | OPTIMAL | 78.4 | 26 | 5.0e-07 | 5.0e-07 | OPTIMAL | 51.7 | 26 | 5.2e-07 | 5.2e-07 | 1.5 | taken (6.1e+10 vs 7.1e+11) | 0 |
| PushT_N010 | 1e-6 | SOLVED TO REDUCED ACCURACY | 135 | 33 | 6.8e-06 | 1.1e-06 | SOLVED TO REDUCED ACCURACY | 84.2 | 33 | 3.0e-05 | 3.0e-05 | 1.6 | taken (6.1e+10 vs 7.1e+11) | 0 |
| PushT_N010 | 1e-8 | NUMERICAL DIFFICULTIES | 133 | 33 | 6.8e-06 | 1.1e-06 | NUMERICAL DIFFICULTIES | 83.7 | 33 | 3.0e-05 | 3.0e-05 | 1.6 | taken (6.1e+10 vs 7.1e+11) | 0 |
| PushT_N020 | 1e-4 | OPTIMAL | 273 | 35 | 1.3e-04 | 2.5e-05 | OPTIMAL | 140 | 32 | 1.7e-05 | 1.7e-05 | 1.9 | taken (1.4e+11 vs 1.8e+12) | 23 |
| PushT_N020 | 1e-6 | SOLVED TO REDUCED ACCURACY | 340 | 39 | 1.3e-04 | 2.5e-05 | SOLVED TO REDUCED ACCURACY | 198 | 38 | 6.3e-06 | 6.3e-06 | 1.7 | taken (1.4e+11 vs 1.8e+12) | 26 |
| PushT_N020 | 1e-8 | NUMERICAL DIFFICULTIES | 342 | 39 | 1.3e-04 | 2.5e-05 | NUMERICAL DIFFICULTIES | 195 | 38 | 6.3e-06 | 6.3e-06 | 1.8 | taken (1.4e+11 vs 1.8e+12) | 26 |
| PushT_N050 | 1e-4 | DIRECT-ONLY STOP (exit 17) | 7.45 | – | – | – | OPTIMAL | 270 | 34 | 2.3e-05 | 1.1e-05 | – | taken (3.8e+11 vs 1.2e+12) | 27 |
| PushT_N050 | 1e-6 | DIRECT-ONLY STOP (exit 17) | 7.56 | – | – | – | OPTIMAL | 404 | 46 | 4.8e-07 | 8.7e-08 | – | taken (3.8e+11 vs 1.2e+12) | 28 |
| PushT_N050 | 1e-8 | DIRECT-ONLY STOP (exit 17) | 7.45 | – | – | – | SOLVED TO REDUCED ACCURACY | 404 | 46 | 4.8e-07 | 8.7e-08 | – | taken (3.8e+11 vs 1.2e+12) | 28 |
| PushT_N080 | 1e-4 | DIRECT-ONLY STOP (exit 17) | 14.8 | – | – | – | OPTIMAL | 464 | 40 | 2.0e-05 | 2.0e-05 | – | taken (6.4e+11 vs 8.1e+11) | 28 |
| PushT_N080 | 1e-6 | DIRECT-ONLY STOP (exit 17) | 14.8 | – | – | – | OPTIMAL | 588 | 47 | 9.5e-07 | 1.0e-07 | – | taken (6.4e+11 vs 8.1e+11) | 31 |
| PushT_N080 | 1e-8 | DIRECT-ONLY STOP (exit 17) | 14.9 | – | – | – | SOLVED TO REDUCED ACCURACY | 617 | 48 | 9.5e-07 | 1.0e-07 | – | taken (6.4e+11 vs 8.1e+11) | 31 |
| PushBox_N020 | 1e-4 | OPTIMAL | 7.25 | 25 | 2.5e-05 | 8.7e-06 | OPTIMAL | 7.57 | 25 | 4.9e-06 | 4.9e-06 | 0.96 | taken (2.7e+09 vs 3.0e+09) | 0 |
| PushBox_N020 | 1e-6 | OPTIMAL | 10.1 | 33 | 8.3e-08 | 1.0e-08 | OPTIMAL | 10.7 | 34 | 3.6e-07 | 4.4e-08 | 0.94 | taken (2.7e+09 vs 3.0e+09) | 0 |
| PushBox_N020 | 1e-8 | SOLVED TO REDUCED ACCURACY | 10.3 | 34 | 8.3e-08 | 1.0e-08 | SOLVED TO REDUCED ACCURACY | 10.5 | 34 | 3.6e-07 | 4.4e-08 | 0.99 | taken (2.7e+09 vs 3.0e+09) | 0 |
| PushBox_N050 | 1e-4 | OPTIMAL | 17.8 | 25 | 1.1e-05 | 1.1e-05 | OPTIMAL | 19.5 | 27 | 9.5e-06 | 9.5e-06 | 0.91 | taken (6.8e+09 vs 7.6e+09) | 0 |
| PushBox_N050 | 1e-6 | OPTIMAL | 25.2 | 33 | 4.3e-07 | 5.0e-08 | OPTIMAL | 27.1 | 35 | 6.1e-07 | 7.1e-08 | 0.93 | taken (6.8e+09 vs 7.6e+09) | 0 |
| PushBox_N050 | 1e-8 | SOLVED TO REDUCED ACCURACY | 25.5 | 33 | 4.3e-07 | 5.0e-08 | SOLVED TO REDUCED ACCURACY | 27 | 35 | 6.1e-07 | 7.1e-08 | 0.94 | taken (6.8e+09 vs 7.6e+09) | 0 |
| PushBox_N100 | 1e-4 | OPTIMAL | 39.1 | 29 | 5.7e-06 | 5.7e-06 | OPTIMAL | 39.6 | 28 | 7.8e-06 | 7.8e-06 | 0.99 | taken (1.4e+10 vs 1.5e+10) | 0 |
| PushBox_N100 | 1e-6 | OPTIMAL | 54.3 | 38 | 3.0e-07 | 3.4e-08 | OPTIMAL | 57.4 | 39 | 3.6e-07 | 4.1e-08 | 0.94 | taken (1.4e+10 vs 1.5e+10) | 0 |
| PushBox_N100 | 1e-8 | SOLVED TO REDUCED ACCURACY | 54.7 | 38 | 3.0e-07 | 3.4e-08 | SOLVED TO REDUCED ACCURACY | 57.2 | 39 | 3.6e-07 | 4.1e-08 | 0.96 | taken (1.4e+10 vs 1.5e+10) | 0 |
| PushBox_N200 | 1e-4 | OPTIMAL | 85.1 | 29 | 8.6e-06 | 8.6e-06 | OPTIMAL | 86.4 | 28 | 8.7e-05 | 8.7e-05 | 0.98 | taken (2.8e+10 vs 3.1e+10) | 0 |
| PushBox_N200 | 1e-6 | OPTIMAL | 115 | 38 | 2.4e-07 | 2.7e-08 | OPTIMAL | 89 | 29 | 3.2e-08 | 3.2e-08 | 1.3 | taken (2.8e+10 vs 3.1e+10) | 0 |
| PushBox_N200 | 1e-8 | SOLVED TO REDUCED ACCURACY | 121 | 40 | 2.4e-07 | 2.7e-08 | SOLVED TO REDUCED ACCURACY | 88.6 | 29 | 3.2e-08 | 3.2e-08 | 1.4 | taken (2.8e+10 vs 3.1e+10) | 0 |
| PushBox_N300 | 1e-4 | DIRECT-ONLY STOP (exit 17) | 36.4 | – | – | – | OPTIMAL | 128 | 30 | 1.1e-05 | 1.1e-05 | – | taken (4.1e+10 vs 4.7e+10) | 0 |
| PushBox_N300 | 1e-6 | DIRECT-ONLY STOP (exit 17) | 36.1 | – | – | – | OPTIMAL | 180 | 41 | 2.2e-07 | 2.4e-08 | – | taken (4.1e+10 vs 4.7e+10) | 0 |
| PushBox_N300 | 1e-8 | DIRECT-ONLY STOP (exit 17) | 36.6 | – | – | – | SOLVED TO REDUCED ACCURACY | 183 | 42 | 2.2e-07 | 2.4e-08 | – | taken (4.1e+10 vs 4.7e+10) | 0 |

node3 / sum: the independently recomputed max |DIMACS| (Z = C - A*(y)) of the verification run; time: the run's wall time (median of 3 under 60 s).

## Table 4. Where the time goes (verification runs, seconds): A against B

| problem | accuracy | arm | total | Schur assembly | chol/solve | Schur factorizations (calls) | Schur solves (calls) | all sparse factorizations (calls) | GPU factor kernels / upload | peak RSS GB | GPU peak MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PushT_N005 | 1e-8 | A | 26.7 | 6.29 | 15.3 | 1.33 (25) | 3.93 (106) | 9.27 (31) | – | 3.14 | 0 |
| PushT_N005 | 1e-8 | B | 27.4 | 6.31 | 15.2 | 1.33 (25) | 3.92 (106) | 9.27 (31) | 0 / 0 | 3.15 | 0 |
| PushT_N010 | 1e-8 | A | 132 | 17.5 | 81.9 | 44.3 (26) | 26.2 (156) | 59.4 (50) | – | 6.56 | 0 |
| PushT_N010 | 1e-8 | B | 82.9 | 19 | 46.5 | 4.78 (26) | 18.3 (143) | 17.9 (47) | 0 / 0 | 4.81 | 0 |
| PushT_N020 | 1e-8 | A | 340 | 47.9 | 231 | 109 (26) | 60.4 (176) | 148 (59) | – | 14.1 | 0 |
| PushT_N020 | 1e-8 | B | 193 | 46.5 | 113 | 3.72 (26) | 45.6 (172) | 43.9 (59) | 2.4 / 0.637 | 9.84 | 3.87e+03 |
| PushT_N050 | 1e-8 | A | – | – | – | – (–) | – (–) | – (–) | – | 1.15 | 0 |
| PushT_N050 | 1e-8 | B | 400 | 136 | 187 | 7.81 (28) | 44.6 (224) | 41.7 (80) | 5.38 / 1.71 | 22.9 | 8.86e+03 |
| PushT_N080 | 1e-8 | A | – | – | – | – (–) | – (–) | – (–) | – | 1.68 | 0 |
| PushT_N080 | 1e-8 | B | 611 | 230 | 262 | 13.2 (31) | 63.1 (210) | 56.3 (74) | 9.06 / 3.17 | 40.3 | 14,623 |
| PushBox_N020 | 1e-8 | A | 9.8 | 2.03 | 3.19 | 0.418 (23) | 0.956 (160) | 0.991 (48) | – | 1.12 | 0 |
| PushBox_N020 | 1e-8 | B | 10.1 | 2.09 | 3.1 | 0.398 (23) | 0.936 (154) | 0.975 (48) | 0 / 0 | 1.08 | 0 |
| PushBox_N050 | 1e-8 | A | 24.6 | 5.18 | 9.15 | 0.845 (23) | 2.88 (158) | 1.67 (58) | – | 2.37 | 0 |
| PushBox_N050 | 1e-8 | B | 26.3 | 5.42 | 9.55 | 0.788 (23) | 2.94 (170) | 1.72 (61) | 0 / 0 | 2.26 | 0 |
| PushBox_N100 | 1e-8 | A | 53.1 | 10.8 | 20.5 | 1.77 (25) | 6.03 (181) | 3.43 (68) | – | 4.45 | 0 |
| PushBox_N100 | 1e-8 | B | 55.9 | 11 | 21 | 1.47 (25) | 5.91 (188) | 3.3 (72) | 0 / 0 | 4.65 | 0 |
| PushBox_N200 | 1e-8 | A | 117 | 21.9 | 47.7 | 3.12 (24) | 13.8 (193) | 6.91 (76) | – | 9.02 | 0 |
| PushBox_N200 | 1e-8 | B | 84.6 | 20.5 | 17.4 | 2.71 (24) | 4.61 (101) | 3.97 (39) | 0 / 0 | 8.83 | 0 |
| PushBox_N300 | 1e-8 | A | – | – | – | – (–) | – (–) | – (–) | – | 4.84 | 0 |
| PushBox_N300 | 1e-8 | B | 177 | 33.9 | 72.5 | 4.35 (26) | 19.9 (203) | 10.3 (80) | 0 / 0 | 12.4 | 0 |

## Table 5. Ablations (build d11, -tol 1e-8; one component switched off at a time)

| run | status | time s | its | Schur factorizations s (calls) | Schur solves s | GPU factorizations | GPU upload / kernels s | GPU solves s | products with M (GPU) | structured order |
|---|---|---|---|---|---|---|---|---|---|---|
| ab_full_PushT010 | NUMERICAL DIFFICULTIES | 82.97 | 33 | 4.778 (26) | 18.275 | 0 | 0.000 / 0.000 | 0.000 | 0 | structured |
| ab_full_PushT020 | NUMERICAL DIFFICULTIES | 193.26 | 38 | 3.815 (26) | 45.681 | 26 | 0.637 / 2.452 | 4.295 | 286 | structured |
| ab_full_PushT050 | SOLVED TO REDUCED ACCURACY | 408.27 | 46 | 8.236 (28) | 45.385 | 28 | 1.713 / 5.403 | 11.815 | 318 | structured |
| ab_nb64_PushT020 | SOLVED TO REDUCED ACCURACY | 194.82 | 38 | 4.306 (26) | 44.092 | 26 | 0.638 / 2.597 | 4.184 | 282 | structured |
| ab_nogpu_PushT010 | NUMERICAL DIFFICULTIES | 82.94 | 33 | 4.781 (26) | 18.271 | 0 | – / – | – | 0 | structured |
| ab_nogpu_PushT020 | NUMERICAL DIFFICULTIES | 191.16 | 37 | 11.349 (28) | 40.249 | 0 | – / – | – | 0 | structured |
| ab_nogpu_PushT050 | SOLVED TO REDUCED ACCURACY | 373.41 | 39 | 27.346 (27) | 38.356 | 0 | – / – | – | 0 | structured |
| ab_nograph_PushT020 | NUMERICAL DIFFICULTIES | 196.97 | 38 | 4.315 (26) | 46.267 | 26 | 0.638 / 2.414 | 4.525 | 286 | structured |
| ab_nolazy_PushT020 | NUMERICAL DIFFICULTIES | 195.54 | 38 | 4.710 (26) | 46.280 | 26 | 0.645 / 2.403 | 4.279 | 286 | structured |
| ab_nomv_PushT020 | NUMERICAL DIFFICULTIES | 200.54 | 39 | 3.929 (28) | 52.445 | 28 | 0.655 / 2.577 | 4.357 | 0 | structured |
| ab_noorder_PushT010 | NUMERICAL DIFFICULTIES | 82.38 | 32 | 5.243 (26) | 23.534 | 26 | 0.825 / 2.073 | 1.874 | 270 | – |
| ab_noorder_PushT020 | NUMERICAL DIFFICULTIES | 253.16 | 45 | 6.792 (26) | 70.910 | 26 | 1.751 / 4.248 | 4.324 | 287 | – |
| ab_noorder_PushT050 | SOLVED TO REDUCED ACCURACY | 362.15 | 43 | 8.992 (27) | 48.869 | 27 | 2.277 / 5.208 | 11.314 | 317 | – |
| ab_noorder_nogpu_PushT020 | NUMERICAL DIFFICULTIES | 337.87 | 39 | 107.761 (26) | 59.671 | 0 | – / – | – | 0 | – |
| ab_nopinned_PushT020 | NUMERICAL DIFFICULTIES | 199.76 | 38 | 6.900 (26) | 46.373 | 26 | 3.452 / 2.419 | 4.282 | 286 | structured |
| ab_norecheck_PushT020 | NUMERICAL DIFFICULTIES | 211.76 | 42 | 4.539 (28) | 47.537 | 28 | 0.687 / 2.588 | 4.956 | 323 | structured |
| ab_noreg_PushT020 | NUMERICAL DIFFICULTIES | 197.10 | 38 | 4.583 (26) | 46.248 | 26 | 1.003 / 2.404 | 4.281 | 286 | structured |
| ab_noskip_PushT020 | NUMERICAL DIFFICULTIES | 196.74 | 38 | 4.654 (26) | 46.346 | 26 | 0.663 / 2.403 | 4.281 | 286 | structured |
| ab_nosolve_PushT020 | SOLVED TO REDUCED ACCURACY | 194.69 | 39 | 4.199 (30) | 44.280 | 30 | 0.731 / 2.762 | 0.000 | 330 | structured |
| ab_off_PushT020 | NUMERICAL DIFFICULTIES | 337.89 | 39 | 107.854 (26) | 59.718 | 0 | – / – | – | 0 | – |
