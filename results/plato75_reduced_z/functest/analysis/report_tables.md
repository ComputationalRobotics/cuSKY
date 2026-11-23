### T1. Instances meeting each configuration's threshold (of the 20 with facial reduction)

| measure | Direct-S4 (1e-4) | Direct-S6 (1e-6) | Direct-S8 (1e-8) | Direct-default (1e-8) |
|---|---|---|---|---|
| **reduced problem, X̃, ỹ, the method's own Z̃** (new) | 5 | 0 | – | 0 |
| reduced problem, the same with the X of Z̃'s own iterate | 5 | 0 | – | 0 |
| reduced problem, Z̃ := C̃ − Ã*(ỹ) | 7 | 1 | – | 0 |
| problem as read, PSD-lifted Z (earlier primary) | 2 | 1 | – | 0 |
| problem as read, Z := C − A*(y) | 7 | 1 | – | 0 |

### T2. All 75 instances: the 55 without facial reduction keep their native Z on the problem as read

| measure | Direct-S4 (1e-4) | Direct-S6 (1e-6) | Direct-S8 (1e-8) | Direct-default (1e-8) |
|---|---|---|---|---|
| **native Z; on the reduced problem for the 20** (new) | **40** (35 + 5) | **32** (32 + 0) | – | **20** (20 + 0) |
| native Z; PSD-lifted for the 20 (earlier) | 39 (35 + 4) | 36 (32 + 4) | – | 25 (20 + 5) |
| Z := C − A*(y), problem as read | 70 | 67 | – | 54 |

### T3. Per instance: max |DIMACS| on the reduced problem with the method's own Z̃ (the largest error in brackets); on the problem as read with the PSD-lifted Z and with C − A*(y). ✓ = at or below the configuration's threshold

| instance | presolve before the solve | S4: reduced | S4: lifted / C−A*y | S6: reduced | S6: lifted / C−A*y | S8: reduced | S8: lifted / C−A*y |
|---|---|---|---|---|---|---|---|
| cancer_100 | FR | 1.8e-05 (err6) ✓ | 4.6e+09 ✗ / 2.9e-05 ✓ | – | – | – | – |
| e_moment_quadknap_17_100_0.5_2_2 | FR, free elim, trace row | 2.3e-03 (err6) ✗ | 2.3e-03 ✗ / 6.4e-06 ✓ | – | – | – | – |
| e_moment_stable_17_0.5_2_2 | FR | 1.5e-05 (err6) ✓ | 1.3e+00 ✗ / 9.7e-07 ✓ | – | – | – | – |
| fap09 | FR, free elim, trace row, dual form | 3.6e-05 (err1) ✓ | 1.7e-05 ✓ / 1.7e-05 ✓ | – | – | – | – |
| inc_1200 |  | – | – | – | – | – | – |
| neu1 | FR, sym, free elim | 7.0e-07 (err3) ✓ | 3.0e-05 ✓ / 2.3e-05 ✓ | – | – | – | – |
| neu3g | FR, sign | 5.8e-05 (err6) ✓ | 8.8e-04 ✗ / 2.4e-05 ✓ | – | – | – | – |
| spar060-020-1_LS | FR, free elim, trace row, dual form | – | – | 6.9e-06 (err3) ✗ | 7.3e-07 ✓ / 7.2e-07 ✓ | – | – |
| taha1b | FR, sym | 2.1e-04 (err6) ✗ | 4.7e+08 ✗ / 1.6e-05 ✓ | – | – | – | – |

### T4. Direct-default (1e-8), per instance

| instance | reduced, own Z̃ | lifted | C − A*(y) |
|---|---|---|---|
| inc_1200 | 2.7e-05 (err1) ✗ | 1.5e-04 ✗ | 2.7e-05 ✗ |

### T5. The largest error of the cells that miss their threshold on the reduced problem

| largest error | cells |
|---|---|
| err6 | 2 |
| err3 | 1 |
| err1 | 1 |

### T6. Validation of the export

| check | result |
|---|---|
| cells with a valid export and check | 9 of 9 |
| self-check: BRISK's scaled data recomputed from the written copy, bit for bit (entries and right-hand sides) | 9 of 9 |
| run identical to the d8 final verification (log, X, y, C − A*(y), lifted Z: bitwise) | 0 of 9 |
| ⟨X̃, Z̃⟩ by the checker against the solver's own value, max relative difference | 1.6e-08 |
| ⟨C̃, X̃⟩ (+ the free elimination's constant) against ⟨C, X⟩ on the problem as read, max relative difference (7 cells; dual form excluded) | 3.0e-15 |
| unpolished cells without the trace row: the solver's six reduced errors equal the checker's in BRISK's normalization (relative 1e-6) | 4 of 4 (largest relative difference 1.0e-07) |
