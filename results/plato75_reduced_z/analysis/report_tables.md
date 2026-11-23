### T1. The 20 instances with facial reduction: instances meeting each configuration's threshold

Exact sums (exact_recheck.py) unless marked “checker's sums”.

| measure | Direct-S4 (1e-4) | Direct-S6 (1e-6) | Direct-S8 (1e-8) | Direct-default (1e-8) |
|---|---|---|---|---|
| **reduced problem: X̃, ỹ and the method's own Z̃** (new) | 15 | 14 | 15 | 15 |
| reduced problem, the same with err5, err6 including the objective constant | 15 | 14 | 15 | 15 |
| reduced problem, the same with the X of Z̃'s own iterate | 15 | 13 | 14 | 14 |
| reduced problem, Z̃ := C̃ − Ã*(ỹ) | 19 | 19 | 18 | 18 |
| problem as read, PSD-lifted Z (the earlier primary) | 4 | 4 | 5 | 5 |
| problem as read, Z := C − A*(y) | 19 | 18 | 15 | 15 |
| reduced problem, own Z̃, checker's sums | 15 | 14 | 14 | 14 |
| problem as read, PSD-lifted Z, checker's sums (earlier: 4 / 4 / 5 / 5) | 4 | 4 | 5 | 5 |
| problem as read, C − A*(y), checker's sums | 19 | 18 | 14 | 14 |

### T2. All 75 instances (the 55 without facial reduction: their native Z on the problem as read)

| measure | Direct-S4 (1e-4) | Direct-S6 (1e-6) | Direct-S8 (1e-8) | Direct-default (1e-8) |
|---|---|---|---|---|
| **native Z; on the reduced problem for the 20** (new) | **50** (35 + 15) | **46** (32 + 14) | **35** (20 + 15) | **35** (20 + 15) |
| the same, err5, err6 including the objective constant | 50 (35 + 15) | 46 (32 + 14) | 35 (20 + 15) | 35 (20 + 15) |
| native Z; PSD-lifted for the 20 | 39 (35 + 4) | 36 (32 + 4) | 25 (20 + 5) | 25 (20 + 5) |
| Z := C − A*(y), problem as read | 70 (51 + 19) | 67 (49 + 18) | 55 (40 + 15) | 55 (40 + 15) |
| *checker's sums:* native Z; reduced for the 20 | 50 (35 + 15) | 46 (32 + 14) | 34 (20 + 14) | 34 (20 + 14) |
| *checker's sums:* native Z; PSD-lifted for the 20 (earlier 39 / 36 / 25 / 25) | 39 | 36 | 25 | 25 |
| *checker's sums:* C − A*(y), as read (earlier 70 / 67 / 54 / 54) | 70 | 67 | 54 | 54 |

### T3. Per instance: max |DIMACS| (node3) on the reduced problem with the method's own Z̃ (the largest error in brackets); on the problem as read with the PSD-lifted Z and with C − A*(y). ✓ = at or below the threshold; † = the checker's sums gave the other verdict

| instance | presolve before the solve | S4: reduced | S4: lifted / C−A*y | S6: reduced | S6: lifted / C−A*y | S8: reduced | S8: lifted / C−A*y |
|---|---|---|---|---|---|---|---|
| biomedP | FR | 2.1e-05 (err6) ✓ | 5.5e+03 ✗ / 2.1e-05 ✓ | 9.5e-07 (err6) ✓ | 5.7e+05 ✗ / 9.5e-07 ✓ | 1.5e-09 (err6) ✓† | 1.5e+06 ✗ / 2.4e-09 ✓† |
| cancer_100 | FR | 1.8e-05 (err6) ✓ | 4.6e+09 ✗ / 2.9e-05 ✓ | 6.8e-07 (err6) ✓ | 4.6e+09 ✗ / 2.8e-05 ✗ | 4.2e-09 (err5) ✓ | 7.9e+09 ✗ / 4.4e-05 ✗ |
| e_moment_quadknap_17_100_0.5_2_2 | FR, free elim, trace row | 2.3e-03 (err6) ✗ | 2.3e-03 ✗ / 6.4e-06 ✓ | 4.8e-05 (err6) ✗ | 4.8e-05 ✗ / 5.0e-08 ✓ | 1.1e-09 (err6) ✓ | 1.1e-09 ✓ / 1.8e-10 ✓ |
| e_moment_stable_17_0.5_2_2 | FR | 1.5e-05 (err6) ✓ | 1.3e+00 ✗ / 9.7e-07 ✓ | 1.4e-07 (err6) ✓ | 1.4e+05 ✗ / 8.7e-09 ✓ | 3.3e-09 (err6) ✓ | 1.4e+05 ✗ / 2.1e-10 ✓ |
| fap09 | FR, free elim, trace row, dual form | 3.6e-05 (err1) ✓ | 1.7e-05 ✓ / 1.7e-05 ✓ | 5.9e-07 (err1) ✓ | 2.9e-07 ✓ / 2.9e-07 ✓ | 1.8e-09 (err1) ✓ | 8.8e-10 ✓ / 8.8e-10 ✓ |
| foot | FR | 2.8e-05 (err5) ✓ | 8.5e+07 ✗ / 2.8e-05 ✓ | 7.0e-07 (err6) ✓ | 4.3e+09 ✗ / 7.0e-07 ✓ | 7.4e-09 (err5) ✓ | 8.3e+06 ✗ / 1.3e-04 ✗ |
| G40_mb | FR | 1.6e-05 (err6) ✓ | 5.3e+03 ✗ / 1.6e-05 ✓ | 1.2e-07 (err5) ✓ | 1.1e+06 ✗ / 1.2e-07 ✓ | 2.2e-09 (err6) ✓ | 8.3e+07 ✗ / 2.2e-09 ✓ |
| G48_mb | FR, sym | 1.7e-07 (err6) ✓ | 4.1e-03 ✗ / 4.6e-10 ✓ | 7.0e-07 (err6) ✓ | 4.1e-03 ✗ / 2.0e-09 ✓ | 4.6e-12 (err6) ✓ | 4.1e-03 ✗ / 2.3e-11 ✓ |
| G60_mb | FR | 9.3e-06 (err6) ✓ | 8.2e+03 ✗ / 9.3e-06 ✓ | 3.6e-07 (err6) ✓ | 3.1e+05 ✗ / 3.6e-07 ✓ | 2.4e-09 (err5) ✓ | 9.0e+06 ✗ / 2.5e-09 ✓ |
| G60mc | FR | 9.3e-06 (err6) ✓ | 8.2e+03 ✗ / 9.3e-06 ✓ | 3.6e-07 (err6) ✓ | 3.1e+05 ✗ / 3.6e-07 ✓ | 2.4e-09 (err5) ✓ | 9.0e+06 ✗ / 2.5e-09 ✓ |
| hand | FR | 2.4e-05 (err6) ✓ | 4.3e+04 ✗ / 2.4e-05 ✓ | 1.3e-07 (err6) ✓ | 1.1e+07 ✗ / 1.3e-07 ✓ | 5.4e-09 (err6) ✓ | 5.9e+08 ✗ / 5.4e-09 ✓ |
| inc_1200 | FR | 1.0e-03 (err6) ✗ | 1.0e-03 ✗ / 2.3e-05 ✓ | 1.0e-05 (err6) ✗ | 1.5e-04 ✗ / 1.5e-07 ✓ | 3.5e-05 (err1) ✗ | 1.5e-04 ✗ / 3.5e-05 ✗ |
| neu1 | FR, sym, free elim | 7.0e-07 (err3) ✓ | 3.0e-05 ✓ / 2.3e-05 ✓ | 5.5e-10 (err1) ✓ | 1.1e-07 ✓ / 1.1e-07 ✓ | 5.5e-11 (err1) ✓ | 7.2e-09 ✓ / 7.1e-09 ✓ |
| neu2 | FR, sym, free elim | 3.7e-05 (err6) ✓ | 7.9e-05 ✓ / 7.9e-05 ✓ | 3.0e-08 (err3) ✓ | 4.9e-08 ✓ / 4.9e-08 ✓ | 2.3e-09 (err6) ✓ | 4.9e-09 ✓ / 4.9e-09 ✓ |
| neu3 | FR, sign, free elim | 4.7e-05 (err6) ✓ | 7.4e-04 ✗ / 1.8e-05 ✓ | 1.9e-06 (err6) ✗ | 1.2e-04 ✗ / 7.4e-07 ✓ | 1.4e-08 (err6) ✗ | 8.2e-06 ✗ / 5.8e-09 ✓ |
| neu3g | FR, sign | 5.8e-05 (err6) ✓ | 8.8e-04 ✗ / 2.4e-05 ✓ | 5.6e-07 (err6) ✓ | 6.7e-05 ✗ / 2.3e-07 ✓ | 1.9e-08 (err6) ✗ | 9.7e-06 ✗ / 8.2e-09 ✓ |
| spar060-020-1_LS | FR, free elim, trace row, dual form | 2.0e-04 (err3) ✗ | 2.1e-05 ✓ / 2.1e-05 ✓ | 6.9e-06 (err3) ✗ | 7.3e-07 ✓ / 7.2e-07 ✓ | 1.4e-08 (err3) ✗ | 1.5e-09 ✓ / 1.4e-09 ✓ |
| swissroll | FR | 1.8e-02 (err3) ✗ | 2.0e+00 ✗ / 1.9e-03 ✗ | 1.4e-05 (err2) ✗ | 7.5e+02 ✗ / 1.4e-05 ✗ | 1.4e-05 (err2) ✗ | 7.5e+02 ✗ / 1.4e-05 ✗ |
| taha1b | FR, sym | 2.1e-04 (err6) ✗ | 4.7e+08 ✗ / 1.6e-05 ✓ | 2.4e-06 (err6) ✗ | 4.9e+08 ✗ / 1.5e-07 ✓ | 6.2e-09 (err6) ✓ | 4.9e+08 ✗ / 3.5e-10 ✓ |
| tiger_texture | FR | 8.9e-05 (err6) ✓ | 8.3e+08 ✗ / 8.9e-05 ✓ | 4.9e-07 (err6) ✓ | 1.2e+11 ✗ / 4.9e-07 ✓ | 1.8e-09 (err5) ✓ | 6.8e+07 ✗ / 1.7e-07 ✗ |

### T4. Direct-default (1e-8), per instance

| instance | reduced, own Z̃ | lifted | C − A*(y) |
|---|---|---|---|
| biomedP | 1.5e-09 (err6) ✓† | 1.5e+06 ✗ | 2.4e-09 ✓† |
| cancer_100 | 4.2e-09 (err5) ✓ | 7.9e+09 ✗ | 4.4e-05 ✗ |
| e_moment_quadknap_17_100_0.5_2_2 | 1.1e-09 (err6) ✓ | 1.1e-09 ✓ | 1.8e-10 ✓ |
| e_moment_stable_17_0.5_2_2 | 3.3e-09 (err6) ✓ | 1.4e+05 ✗ | 2.1e-10 ✓ |
| fap09 | 1.8e-09 (err1) ✓ | 8.8e-10 ✓ | 8.8e-10 ✓ |
| foot | 7.4e-09 (err5) ✓ | 8.3e+06 ✗ | 1.3e-04 ✗ |
| G40_mb | 2.2e-09 (err6) ✓ | 8.3e+07 ✗ | 2.2e-09 ✓ |
| G48_mb | 4.6e-12 (err6) ✓ | 4.1e-03 ✗ | 2.3e-11 ✓ |
| G60_mb | 2.4e-09 (err5) ✓ | 9.0e+06 ✗ | 2.5e-09 ✓ |
| G60mc | 2.4e-09 (err5) ✓ | 9.0e+06 ✗ | 2.5e-09 ✓ |
| hand | 5.4e-09 (err6) ✓ | 5.9e+08 ✗ | 5.4e-09 ✓ |
| inc_1200 | 3.5e-05 (err1) ✗ | 1.5e-04 ✗ | 3.5e-05 ✗ |
| neu1 | 5.5e-11 (err1) ✓ | 7.2e-09 ✓ | 7.1e-09 ✓ |
| neu2 | 2.3e-09 (err6) ✓ | 4.9e-09 ✓ | 4.9e-09 ✓ |
| neu3 | 1.4e-08 (err6) ✗ | 8.2e-06 ✗ | 5.8e-09 ✓ |
| neu3g | 1.9e-08 (err6) ✗ | 9.7e-06 ✗ | 8.2e-09 ✓ |
| spar060-020-1_LS | 1.4e-08 (err3) ✗ | 1.5e-09 ✓ | 1.4e-09 ✓ |
| swissroll | 1.4e-05 (err2) ✗ | 7.5e+02 ✗ | 1.4e-05 ✗ |
| taha1b | 6.2e-09 (err6) ✓ | 4.9e+08 ✗ | 3.5e-10 ✓ |
| tiger_texture | 1.8e-09 (err5) ✓ | 6.8e+07 ✗ | 1.7e-07 ✗ |

### T5. The largest error of the cells that miss their threshold on the reduced problem (exact sums)

| largest error | cells | instances |
|---|---|---|
| err6 | 11 | e_moment_quadknap_17_100_0.5_2_2 S4, e_moment_quadknap_17_100_0.5_2_2 S6, inc_1200 S4, inc_1200 S6, neu3 default, neu3 S6, neu3 S8, neu3g default, neu3g S8, taha1b S4, taha1b S6 |
| err3 | 5 | spar060-020-1_LS default, spar060-020-1_LS S4, spar060-020-1_LS S6, spar060-020-1_LS S8, swissroll S4 |
| err2 | 3 | swissroll default, swissroll S6, swissroll S8 |
| err1 | 2 | inc_1200 default, inc_1200 S8 |

### T6. Validation

| check | result |
|---|---|
| cells with a valid export, checker result and exact recheck | 80 of 80 |
| self-check: BRISK's scaled data recomputed from the written copy, bit for bit (entries and right-hand sides) | 80 of 80 |
| run identical to the d8 final verification (log, X, y, C − A*(y), lifted Z: bitwise) | 80 of 80 |
| exact recheck present (reduced, captured X, as read) | 80 of 80 |
| ⟨X̃, Z̃⟩ by the checker against the solver's own value | largest relative difference 1.0e-03 (biomedP); largest difference relative to Σ\|X̃∘Z̃\| (the sum's rounding scale) 1.1e-15 |
| ⟨C̃, X̃⟩ (+ the free elimination's constant) against ⟨C, X⟩ on the problem as read (72 cells; dual form excluded) | exact sums: largest relative difference 2.5e-12 (biomedP); checker's sums: 4.3e-09 (biomedP) |
| unpolished cells without the trace row (49): the solver's six errors on the solved problem against the exact recheck in BRISK's normalization | 42 agree (relative 1e-4 or absolute 1e-12); 4 agree once err5, err6 include the objective constant: neu1, neu2; 2 differ in err4,err5: biomedP default, biomedP S8; 1 differ in err5: biomedP S6 |

### T7. Where the checker's sequential sums and the exact recheck disagree

Verdict changes (exact against the checker), all measures, all 75 instances:

| configuration | instance | measure | checker's sums | exact | verdict |
|---|---|---|---|---|---|
| Direct-default | biomedP | reduced, own Z̃ | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-default | biomedP | reduced, C̃ − Ã*ỹ | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-default | biomedP | reduced, X of Z̃'s iterate | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-default | biomedP | as read, C − A*y | 6.9e-08 | 2.4e-09 | fail → pass |
| Direct-S8 | biomedP | reduced, own Z̃ | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-S8 | biomedP | reduced, C̃ − Ã*ỹ | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-S8 | biomedP | reduced, X of Z̃'s iterate | 6.9e-08 | 1.5e-09 | fail → pass |
| Direct-S8 | biomedP | as read, C − A*y | 6.9e-08 | 2.4e-09 | fail → pass |

Largest ratios checker / exact of max |DIMACS| (680 values; ratios below 1.01 not listed):

| ratio | configuration | instance | measure | checker's sums | exact |
|---|---|---|---|---|---|
| 45.7 | Direct-default | biomedP | red_native | 6.93e-08 | 1.51e-09 |
| 45.7 | Direct-S8 | biomedP | red_native | 6.93e-08 | 1.51e-09 |
| 29 | Direct-default | biomedP | orig_recon | 6.93e-08 | 2.39e-09 |
| 29 | Direct-S8 | biomedP | orig_recon | 6.93e-08 | 2.39e-09 |
| 13.3 | Direct-default | G48_mb | orig_recon | 2.99e-10 | 2.25e-11 |
| 13.3 | Direct-S8 | G48_mb | orig_recon | 2.99e-10 | 2.25e-11 |

Smallest ratio: 0.9639.
