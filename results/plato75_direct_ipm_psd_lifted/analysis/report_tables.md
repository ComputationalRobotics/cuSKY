### B.1 The 20 facial-reduction instances (all four configurations)

Orders: original → reduced, per lifted block (the reduction is the same in the four configurations). λ_min(Z) is the worst of the four, with its rounding bound (the checker's PSD test is λ_min ≥ −10 × bound). err3 is the node3 dual equality error of the lifted Z (min–max over the four). The residual split is ‖Rd‖_F on the face and off it (Direct-S6; only where the checker could verify the basis independently).

| Instance | Lifted blocks | Other stages | Z recovered | PSD pass | worst λ_min(Z) (bound) | worst λ_min(Z̃) | err3 (node3), min–max | ‖Rd‖ on / off the face (S6) | X polished |
|---|---|---|---|---|---|---|---|---|---|
| biomedP | 6514→6513 congruence (default, S8); factor (S4, S6) (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-13 (2e-12) | -1.3e-13 | 5.5e+03 – 1.5e+06 | 3.5e-10 / 1.3e+06 | 0/4 |
| cancer_100 | 569→371 factor (T not orthonormal) | – | 4/4 | 4/4 | -8.8e-14 (1e-11) | 2.0e-09 | 4.6e+09 – 7.9e+09 | 2.7e-08 / 1.0e+10 | 0/4 |
| e_moment_quadknap_17_100_0.5_2_2 | 1→0 removed | free elim., trace bound | 4/4 | 4/4 | 0.0e+00 (0e+00) | 6.1e-18 | 1.6e-11 – 5.3e-05 | – | 2/4 |
| e_moment_stable_17_0.5_2_2 | 171→18 factor | – | 4/4 | 4/4 | 0.0e+00 (4e-14) | 0.0e+00 | 1.3e+00 – 1.4e+05 | 2.1e-09 / 2.8e+05 | 0/4 |
| fap09 | (the dual form's primal: BRISK's own X map) | dual form | 4/4 | 4/4 | 6.9e-13 (4e-13) | 1.3e-19 | 8.6e-12 – 1.7e-07 | – | 0/4 |
| foot | 2208→2207 factor (T not orthonormal) | – | 4/4 | 4/4 | -7.9e-13 (2e-10) | 4.8e-09 | 8.3e+06 – 4.3e+09 | 2.7e-06 / 8.5e+09 | 0/4 |
| G40_mb | 2000→1999 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.9e-15 (1e-11) | 3.7e-12 | 5.3e+03 – 8.3e+07 | 3.2e-09 / 9.4e+06 | 0/4 |
| G48_mb | 806→805 selection | symmetry | 4/4 | 4/4 | -8.9e-15 (1e-12) | 1.4e-15 | 4.1e-03 – 4.1e-03 | – | 0/4 |
| G60_mb | 7000→6999 factor (T not orthonormal) | – | 4/4 | 4/4 | -5.5e-15 (5e-12) | 1.0e-12 | 8.2e+03 – 9.0e+06 | 3.4e-10 / 1.4e+06 | 0/4 |
| G60mc | 7000→6999 factor (T not orthonormal) | – | 4/4 | 4/4 | -5.5e-15 (5e-12) | 1.0e-12 | 8.2e+03 – 9.0e+06 | 3.4e-10 / 1.4e+06 | 0/4 |
| hand | 1296→1295 factor (T not orthonormal) | – | 4/4 | 4/4 | 4.3e-14 (9e-12) | 1.0e-10 | 4.3e+04 – 5.9e+08 | 8.3e-09 / 2.3e+07 | 0/4 |
| inc_1200 | 1200→1199 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-16 (2e-12) | 6.7e-12 | 1.5e-04 – 1.5e-04 | 1.0e-07 / 3.1e-04 | 2/4 |
| neu1 | 1→0 removed | symmetry, free elim. | 4/4 | 4/4 | 0.0e+00 (0e+00) | 2.7e-13 | 4.1e-13 – 4.6e-07 | – | 3/4 |
| neu2 | 1→0 removed | symmetry, free elim. | 4/4 | 4/4 | 0.0e+00 (0e+00) | 6.9e-11 | 2.7e-11 – 4.4e-07 | – | 1/4 |
| neu3 | 25→13 factor; 19→4 factor; 25→6 factor; +41 more | symmetry, sign symmetry, free elim. | 4/4 | 4/4 | -4.0e-19 (9e-14) | 1.8e-11 | 8.2e-06 – 7.4e-04 | – | 3/4 |
| neu3g | 28→13 factor; 28→4 factor; 28→6 factor; +40 more | symmetry, sign symmetry | 4/4 | 4/4 | -2.6e-19 (1e-13) | 3.3e-11 | 9.7e-06 – 8.8e-04 | – | 2/4 |
| spar060-020-1_LS | (the dual form's primal: BRISK's own X map) | dual form | 4/4 | 4/4 | 9.0e-10 (0e+00) | 1.0e-17 | 7.2e-10 – 1.0e-05 | – | 1/4 |
| swissroll | 800→799 factor (T not orthonormal) | – | 4/4 | 4/4 | -1.7e-08 (5e-04) | 2.3e-05 | 2.0e+00 – 7.5e+02 | 5.6e-05 / 1.5e+03 | 4/4 |
| taha1b | 183→47 factor; 47→9 factor; 47→9 factor; +1 more | symmetry | 4/4 | 4/4 | 0.0e+00 (1e-12) | 7.8e-12 | 4.7e+08 – 4.9e+08 | – | 4/4 |
| tiger_texture | 1801→1201 factor (T not orthonormal) | – | 4/4 | 4/4 | -3.0e-15 (1e-12) | 1.0e-12 | 6.8e+07 – 1.2e+11 | 3.5e-06 / 5.7e+11 | 0/4 |

**diamond_patch at Direct-S6.** Z recovered: True (source: the iterate of the embedding's probe candidate, iteration 41); PSD pass True (λ_min 2.6e-07); max node3 8.2e-07 with this Z, 2.0e-08 with C − A*(y); returned X polished: True. The solve is unchanged: identical (132 lines after removing times) verification log, X identical, y identical against the previous campaign.

### C.1 Qualified instances, per target precision (independent node3 errors; 75 instances)

Each row is the configuration matched to the threshold (as in the previous report). A cell qualifies when its run ended within the limit with a valid solution and its max |node3 error| is at most the threshold.

| Precision (configuration) | New Direct, PSD-lifted Z (primary) | New Direct, C − A*(y) | Previous Direct, native Z | Previous Direct, C − A*(y) | Historical cuSKY, C − A*(y) | cuLoRADS 1.1.0, C − A*(y) | Native/lifted Z available | PSD pass |
|---|---|---|---|---|---|---|---|---|
| 1e-4 (Direct-S4) | **39** | 70 | 35 | 70 | 68 | 10 | 75/75 | 75/75 |
| 1e-6 (Direct-S6) | **36** | 67 | 31 | 67 | 66 | 4 | 75/75 | 75/75 |
| 1e-8 (Direct-S8) | **25** | 54 | 20 | 54 | 53 | 1 | 75/75 | 75/75 |
| PLATO-style flags (Direct-default) | 62 accurate, 2 a, 11 f, 0 t | 74 accurate, 1 a, 0 f, 0 t | – | – | 74 accurate, 1 a, 0 f, 0 t | 21 accurate, 35 a, 18 f, 1 t | 75/75 | 75/75 |

### C.2 Every configuration at every threshold (new Direct IPM: PSD-lifted Z / C − A*(y); in brackets the 20 facial-reduction instances)

| Configuration | 1e-4 | 1e-6 | 1e-8 | sum-normalized, PSD-lifted Z: 1e-4 / 1e-6 / 1e-8 |
|---|---|---|---|---|
| Direct-default | 62 / 74 [7 / 19] | 54 / 71 [5 / 16] | 25 / 54 [5 / 14] | 64 / 57 / 38 |
| Direct-S4 | 39 / 70 [4 / 19] | 0 / 6 [0 / 2] | 0 / 1 [0 / 1] | 50 / 1 / 0 |
| Direct-S6 | 54 / 75 [6 / 20] | 36 / 67 [4 / 18] | 0 / 5 [0 / 2] | 62 / 46 / 2 |
| Direct-S8 | 62 / 74 [7 / 19] | 54 / 71 [5 / 16] | 25 / 54 [5 / 14] | 64 / 57 / 38 |

### C.3 The six node3 errors: distributions (log10 of |error|; median [75th percentile, max]; cells with a valid Z)

| Configuration | Set | Z | err1 | err2 | err3 | err4 | err5 | err6 | max |
|---|---|---|---|---|---|---|---|---|---|
| default | 20 FR | lifted | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | 4.0 [7.6, 9.9] | -19.6 [-15.0, -8.1] | -8.6 [-8.2, -5.6] | -8.4 [-8.1, -5.2] | 4.0 [7.6, 9.9] |
| default | 20 FR | C − A*(y) | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | -300.0 [-300.0, -300.0] | -9.8 [-9.0, -3.9] | -8.6 [-8.2, -5.6] | -8.6 [-8.2, -5.6] | -8.3 [-6.9, -3.9] |
| default | 55 others | lifted | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -8.1 [-6.8, -5.5] | -300.0 [-300.0, -300.0] | -9.3 [-8.6, -6.2] | -8.2 [-7.4, -4.8] | -7.6 [-6.3, -4.8] |
| default | 55 others | C − A*(y) | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -300.0 [-300.0, -300.0] | -10.0 [-8.5, -6.7] | -9.3 [-8.6, -6.2] | -9.2 [-8.6, -6.2] | -8.4 [-7.9, -6.2] |
| S4 | 20 FR | lifted | -9.5 [-7.0, -4.8] | -15.8 [-6.8, -2.7] | 0.2 [4.5, 9.7] | -300.0 [-16.2, -12.4] | -4.7 [-4.7, -4.1] | -4.6 [-4.1, -2.6] | 0.2 [4.5, 9.7] |
| S4 | 20 FR | C − A*(y) | -9.5 [-7.0, -4.8] | -15.8 [-6.8, -2.7] | -300.0 [-300.0, -300.0] | -8.5 [-5.5, -3.1] | -4.7 [-4.7, -4.1] | -4.7 [-4.6, -4.1] | -4.7 [-4.6, -2.7] |
| S4 | 55 others | lifted | -7.0 [-5.5, -4.0] | -300.0 [-300.0, -4.2] | -4.5 [-3.9, -1.3] | -300.0 [-300.0, -300.0] | -5.0 [-4.3, -4.0] | -4.2 [-4.0, -1.3] | -4.1 [-3.8, -1.3] |
| S4 | 55 others | C − A*(y) | -7.0 [-5.5, -4.0] | -300.0 [-300.0, -4.2] | -300.0 [-300.0, -300.0] | -6.4 [-5.6, -2.8] | -5.0 [-4.3, -4.0] | -4.7 [-4.3, -4.0] | -4.5 [-4.1, -2.8] |
| S6 | 20 FR | lifted | -10.1 [-9.7, -6.5] | -16.5 [-8.2, -4.8] | 4.0 [6.8, 11.1] | -300.0 [-14.9, -8.1] | -6.6 [-6.2, -5.6] | -6.2 [-5.8, -4.3] | 4.0 [6.8, 11.1] |
| S6 | 20 FR | C − A*(y) | -10.1 [-9.7, -6.5] | -16.5 [-8.2, -4.8] | -300.0 [-300.0, -300.0] | -9.6 [-7.5, -4.6] | -6.6 [-6.2, -5.6] | -6.6 [-6.2, -5.6] | -6.6 [-6.1, -4.6] |
| S6 | 55 others | lifted | -9.2 [-7.6, -6.4] | -300.0 [-300.0, -6.3] | -6.2 [-5.9, -3.5] | -300.0 [-300.0, -300.0] | -7.1 [-6.5, -5.6] | -6.2 [-6.0, -3.1] | -6.0 [-5.6, -3.1] |
| S6 | 55 others | C − A*(y) | -9.2 [-7.6, -6.4] | -300.0 [-300.0, -6.3] | -300.0 [-300.0, -300.0] | -8.4 [-7.5, -4.9] | -7.1 [-6.5, -5.6] | -6.7 [-6.2, -5.6] | -6.5 [-6.2, -4.9] |
| S8 | 20 FR | lifted | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | 4.0 [7.6, 9.9] | -19.6 [-15.0, -8.1] | -8.6 [-8.2, -5.6] | -8.4 [-8.1, -5.2] | 4.0 [7.6, 9.9] |
| S8 | 20 FR | C − A*(y) | -10.2 [-9.3, -4.5] | -16.2 [-11.4, -4.8] | -300.0 [-300.0, -300.0] | -9.8 [-9.0, -3.9] | -8.6 [-8.2, -5.6] | -8.6 [-8.2, -5.6] | -8.3 [-6.9, -3.9] |
| S8 | 55 others | lifted | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -8.1 [-6.8, -5.5] | -300.0 [-300.0, -300.0] | -9.3 [-8.6, -6.2] | -8.2 [-7.4, -4.8] | -7.6 [-6.3, -4.8] |
| S8 | 55 others | C − A*(y) | -10.5 [-9.4, -6.6] | -300.0 [-11.0, -6.6] | -300.0 [-300.0, -300.0] | -10.0 [-8.5, -6.7] | -9.3 [-8.6, -6.2] | -9.2 [-8.6, -6.2] | -8.4 [-7.9, -6.2] |

(log10 of 1e-300 marks an exact zero.)

### C.4 Dual equality residual and complementarity of the lifted Z

| Configuration | ‖Rd‖_F median [max], 20 FR | ‖Rd‖_F median [max], 55 others | err6 (node3) median [max], 20 FR | same-iterate cells: max \|⟨X,Z⟩ − ⟨X̃,Z̃⟩\| / Σ\|X∘Z\| | polished cells: median of that ratio | dual-form cells (X reconstructed by BRISK): max of that ratio |
|---|---|---|---|---|---|---|
| Direct-default | 1.4e+05 [1.7e+10] | 3.4e-08 [3.9e+02] | 3.8e-09 [6.6e-06] | 1.0e-13 (39 cells) | 1.1e-10 (31 cells) | 6.6e-10 (2 cells) |
| Direct-S4 | 3.3e+00 [1.0e+10] | 6.2e-05 [9.8e+05] | 2.6e-05 [2.3e-03] | 2.6e-14 (49 cells) | 1.6e-06 (20 cells) | 1.1e-05 (2 cells) |
| Direct-S6 | 1.4e+05 [5.7e+11] | 1.5e-06 [2.3e+04] | 6.2e-07 [4.8e-05] | 3.5e-14 (46 cells) | 6.8e-09 (25 cells) | 3.3e-07 (2 cells) |
| Direct-S8 | 1.4e+05 [1.7e+10] | 3.4e-08 [3.9e+02] | 3.8e-09 [6.6e-06] | 1.0e-13 (39 cells) | 1.1e-10 (31 cells) | 6.6e-10 (2 cells) |

### D.1 The 81 rerun cells: previous and new timed runs (median wall seconds, iterations)

| Instance | default: d4 → new s (iters) | S4: d4 → new s (iters) | S6: d4 → new s (iters) | S8: d4 → new s (iters) | lift s (S6) | lift self-checks s (S6) | peak GPU MiB (S6) | peak RSS GB (S6) |
|---|---|---|---|---|---|---|---|---|
| biomedP | 100.1 → 106.7 (27) | 55.9 → 54.3 (17) | 58.6 → 59.4 (19) | 109.6 → 101.9 (27) | 3.0e+01 | 3.3e+01 | 2865.0 | 10.1 |
| cancer_100 | 4.6 → 4.7 (16) | 4.5 → 4.5 (13) | 4.6 → 4.6 (14) | 4.7 → 4.8 (16) | 2.2e-02 | 1.8e-02 | 0.0 | 0.3 |
| e_moment_quadknap_17_100_0.5_2_2 | 2.0 → 2.1 (15) | 1.6 → 1.6 (8) | 1.8 → 1.8 (11) | 1.9 → 2.2 (15) | 5.5e-05 | 0.0e+00 | 969.0 | 0.6 |
| e_moment_stable_17_0.5_2_2 | 0.8 → 1.3 (11) | 0.7 → 0.7 (8) | 0.8 → 0.8 (10) | 0.9 → 0.9 (11) | 1.6e-03 | 1.1e-04 | 0.0 | 0.3 |
| fap09 | 5.7 → 6.2 (17) | 5.1 → 5.2 (13) | 5.4 → 5.8 (15) | 5.9 → 6.0 (17) | 0.0e+00 | – | 2395.0 | 2.2 |
| foot | 14.4 → 14.7 (16) | 8.5 → 8.7 (13) | 8.7 → 8.7 (14) | 14.4 → 14.1 (16) | 1.4e+00 | 1.4e+00 | 1041.0 | 1.8 |
| G40_mb | 6.7 → 6.8 (17) | 5.8 → 6.1 (13) | 6.6 → 6.4 (15) | 6.7 → 6.6 (17) | 7.1e-01 | 6.9e-01 | 1017.0 | 1.7 |
| G48_mb | 11.1 → 11.6 (10) | 11.0 → 11.0 (9) | 11.0 → 11.2 (9) | 11.2 → 11.3 (10) | 1.3e-03 | 0.0e+00 | 0.0 | 1.9 |
| G60_mb | 63.1 → 66.5 (16) | 51.5 → 52.5 (13) | 54.8 → 52.6 (14) | 66.3 → 63.2 (16) | 2.5e+01 | 2.8e+01 | 3115.0 | 10.4 |
| G60mc | 67.0 → 62.0 (16) | 50.6 → 51.9 (13) | 55.4 → 51.6 (14) | 61.2 → 61.5 (16) | 3.7e+01 | 4.1e+01 | 3115.0 | 10.4 |
| hand | 4.1 → 3.9 (15) | 3.5 → 3.8 (12) | 4.1 → 4.1 (14) | 4.0 → 4.1 (15) | 3.2e-01 | 2.9e-01 | 945.0 | 1.1 |
| inc_1200 | 26.3 → 26.5 (34) | 17.8 → 17.3 (22) | 18.9 → 18.7 (25) | 26.9 → 26.2 (34) | 1.9e-01 | 1.5e-01 | 1499.0 | 1.6 |
| neu1 | 0.3 → 0.4 (19) | 0.3 → 0.3 (11) | 0.4 → 0.3 (15) | 0.3 → 0.4 (19) | 1.5e-05 | 0.0e+00 | 0.0 | 0.3 |
| neu2 | 0.3 → 0.3 (15) | 0.3 → 0.4 (12) | 0.3 → 0.4 (13) | 0.3 → 0.6 (15) | 2.3e-05 | 0.0e+00 | 0.0 | 0.3 |
| neu3 | 0.2 → 0.3 (12) | 0.2 → 0.2 (7) | 0.2 → 0.3 (9) | 0.2 → 0.3 (12) | 1.6e-03 | 3.9e-05 | 0.0 | 0.3 |
| neu3g | 0.2 → 0.3 (12) | 0.2 → 0.3 (7) | 0.3 → 0.3 (10) | 0.3 → 0.3 (12) | 1.4e-03 | 3.5e-05 | 0.0 | 0.3 |
| spar060-020-1_LS | 0.7 → 0.8 (17) | 0.9 → 0.6 (14) | 0.6 → 0.6 (15) | 0.6 → 0.8 (17) | 0.0e+00 | – | 0.0 | 0.3 |
| swissroll | 26.7 → 26.0 (61) | 7.8 → 7.7 (13) | 26.3 → 26.4 (61) | 26.3 → 26.3 (61) | 1.0e-01 | 7.8e-02 | 977.0 | 1.3 |
| taha1b | 1.4 → 1.8 (18) | 1.0 → 1.1 (11) | 1.2 → 1.2 (14) | 1.5 → 1.4 (18) | 2.3e-03 | 3.3e-04 | 0.0 | 0.3 |
| tiger_texture | 11.0 → 10.6 (32) | 6.6 → 6.4 (21) | 8.7 → 8.8 (25) | 11.0 → 11.0 (32) | 3.5e-01 | 4.2e-01 | 963.0 | 1.3 |
| diamond_patch | (reused) | (reused) | 76.4 → 74.3 (80) | (reused) | 0.0e+00 | – | 4763.0 | 8.2 |

### D.2 SGM₁₀ over the 75 instances (wall seconds; unsolved = 10,800 s)

| View | Unpenalized SGM₁₀, new Direct | New Direct, PSD-lifted Z | New Direct, C − A*(y) | Historical cuSKY | cuLoRADS 1.1.0 |
|---|---|---|---|---|---|
| A (PLATO-style) | 10.1 s | 38.4 s | 10.1 s | 9.3 s | 272.0 s |
| B (1e-4) | 7.1 s | 347.2 s | 15.9 s | 19.9 s | 5524.1 s |
| C (1e-6) | 8.3 s | 472.0 s | 25.0 s | 27.2 s | 8028.8 s |
| D (1e-8) | 10.1 s | 1242.6 s | 100.9 s | 105.2 s | 9944.7 s |

### D.3 Provenance of the 300 cells

| Configuration | cells | rerun (d7) | reused (d4 timed runs) | reused: d7 regression identical to d4 | final verification (d8) identical to its reference | of which the native Z is new | final verification log = timed log | rerun (d7) vs d4: r1 log / verification log / X / y identical |
|---|---|---|---|---|---|---|---|---|
| Direct-default | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 1 | 75 | 20 / 20 / 20 / 20 of 20 |
| Direct-S4 | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 0 | 75 | 20 / 20 / 20 / 20 of 20 |
| Direct-S6 | 75 | 21 | 54 | 54 of 54 | 75 of 75 | 0 | 75 | 21 / 21 / 21 / 21 of 21 |
| Direct-S8 | 75 | 20 | 55 | 55 of 55 | 75 of 75 | 1 | 75 | 20 / 20 / 20 / 20 of 20 |

### E.7 The previous experiment's native-Z failures, by cause (each configuration at its own threshold)

| Threshold (configuration) | Previous native-Z failures | ... without a native Z (facial reduction; diamond_patch S6) | ... of these, now qualified with the lifted Z | ... err3 the largest error, C − A*(y) passes | ... err3 the largest error, C − A*(y) fails too | ... a polished X (err6 the largest) | ... numerics | Previous failures with a native Z |
|---|---|---|---|---|---|---|---|---|
| 1e-4 (Direct-S4) | 40 | 20 | 4 (fap09, neu1, neu2, spar060-020-1_LS) | 13 | 1 (swissroll) | 2 (e_moment_quadknap_17_100_0.5_2_2, inc_1200) | 0 | 20 |
| 1e-6 (Direct-S6) | 44 | 21 | 5 (diamond_patch, fap09, neu1, neu2, spar060-020-1_LS) | 13 | 2 (cancer_100, swissroll) | 1 (e_moment_quadknap_17_100_0.5_2_2) | 0 | 23 |
| 1e-8 (Direct-S8) | 55 | 20 | 5 (e_moment_quadknap_17_100_0.5_2_2, fap09, neu1, neu2, spar060-020-1_LS) | 9 | 6 (biomedP, cancer_100, foot, inc_1200, swissroll, tiger_texture) | 0 | 0 | 35 |
