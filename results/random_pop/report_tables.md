
### T1. Coverage and success per solver, formulation and target (all 18 instances of the formulation; raw + scaled)

| solver, formulation | target | planned | not attempted (resource) | attempted | verified (node3 ≤ target) | solver-reported success | of which not verified | time-outs | numerical failures | invalid output | not qualified (finished) | SGM₁₀ over attempted (s) | total wall over attempted (s) | median wall of verified (s) | largest n verified |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cuSKY-M | S4 = 1e-04 | 18 | 8 | 10 | **10** | 10 | 0 | 0 | 0 | 0 | 0 | 7.9 | 138 | 3.2 | 30 |
| cuSKY-M | S6 = 1e-06 | 18 | 8 | 10 | **10** | 10 | 0 | 0 | 0 | 0 | 0 | 10.0 | 163 | 5.3 | 30 |
| cuSKY-M | S8 = 1e-08 | 18 | 8 | 10 | **10** | 10 | 0 | 0 | 0 | 0 | 0 | 10.9 | 230 | 6.1 | 30 |
| cuSKY-S | S4 = 1e-04 | 18 | 4 | 14 | **14** | 14 | 0 | 0 | 0 | 0 | 0 | 24.9 | 2,950 | 6.5 | 40 |
| cuSKY-S | S6 = 1e-06 | 18 | 4 | 14 | **14** | 14 | 0 | 0 | 0 | 0 | 0 | 23.0 | 1,344 | 7.0 | 40 |
| cuSKY-S | S8 = 1e-08 | 18 | 4 | 14 | **14** | 14 | 0 | 0 | 0 | 0 | 0 | 24.5 | 1,453 | 7.9 | 40 |
| cuLoRADS-M | L4 = 1e-04 | 18 | 0 | 18 | **1** | 7 | 6 | 0 | 0 | 0 | 17 | 8,669 | 4,137 | 198 | 60 |
| cuLoRADS-M | L6 = 1e-06 | 18 | 0 | 18 | **6** | 7 | 1 | 0 | 0 | 0 | 12 | 1,850 | 4,489 | 36.5 | 50 |
| cuLoRADS-M | L8 = 1e-08 | 18 | 0 | 18 | **5** | 5 | 0 | 1 | 0 | 0 | 12 | 2,902 | 7,599 | 66.1 | 60 |

### T1b. Verified successes and SGM₁₀ by variant (attempted cells only; 9 instances per variant)

| solver, formulation | target | raw: attempted / verified | raw SGM₁₀ (s) | scaled: attempted / verified | scaled SGM₁₀ (s) | raw largest n verified | scaled largest n verified |
|---|---|---|---|---|---|---|---|
| cuSKY-M | 1e-04 | 5 / **5** | 9.6 | 5 / **5** | 6.3 | 30 | 30 |
| cuSKY-M | 1e-06 | 5 / **5** | 12.6 | 5 / **5** | 7.7 | 30 | 30 |
| cuSKY-M | 1e-08 | 5 / **5** | 13.4 | 5 / **5** | 8.6 | 30 | 30 |
| cuSKY-S | 1e-04 | 7 / **7** | 33.8 | 7 / **7** | 17.8 | 40 | 40 |
| cuSKY-S | 1e-06 | 7 / **7** | 28.1 | 7 / **7** | 18.7 | 40 | 40 |
| cuSKY-S | 1e-08 | 7 / **7** | 29.4 | 7 / **7** | 20.2 | 40 | 40 |
| cuLoRADS-M | 1e-04 | 9 / **0** | 10,800 | 9 / **1** | 6,958 | – | 60 |
| cuLoRADS-M | 1e-06 | 9 / **0** | 10,800 | 9 / **6** | 310 | – | 50 |
| cuLoRADS-M | 1e-08 | 9 / **0** | 10,800 | 9 / **5** | 774 | – | 60 |

### T2-4. Every configuration at target 1e-04: wall time (s), outcome, max node3 error

| n | variant | m moment / SOS | cuSKY-M | cuSKY-S | cuLoRADS-M |
|---|---|---|---|---|---|
| 10 | raw | 1,211 / 1,000 | 0.33 ✓ (3.7e-06) | 0.26 ✓ (1.8e-05) | 140 nq (1.0e+00) |
| 10 | scaled | 1,211 / 1,000 | 0.25 ✓ (1.2e-05) | 0.19 ✓ (3.5e-05) | 14.2 nq (3.5e-04) |
| 15 | raw | 5,441 / 3,875 | 1.5 ✓ (1.4e-06) | 1.4 ✓ (1.3e-05) | 252 nq (1.0e+00) |
| 15 | scaled | 5,441 / 3,875 | 1.3 ✓ (3.4e-05) | 1.2 ✓ (8.6e-05) | 15.4 nq (5.5e-03) |
| 20 | raw | 16,171 / 10,625 | 3.9 ✓ (4.1e-06) | 2.6 ✓ (1.2e-05) | 761 nq (1.0e+00) |
| 20 | scaled | 16,171 / 10,625 | 2.5 ✓ (1.3e-05) | 1.8 ✓ (4.0e-05) | 20.4 nq (5.5e-04) |
| 25 | raw | 38,026 / 23,750 | 11.7 ✓ (6.1e-06) | 8.6 ✓ (1.1e-05) | 330 nq (1.0e+00) |
| 25 | scaled | 38,026 / 23,750 | 5.9 ✓ (3.3e-05) | 4.5 ✓ (5.9e-05) | 20.6 nq (6.1e-04) |
| 30 | raw | 76,881 / 46,375 | 70.6 ✓ (1.6e-06) | 26.9 ✓ (8.6e-05) | 481 nq (1.0e+00) |
| 30 | scaled | 76,881 / 46,375 | 40.1 ✓ (6.2e-06) | 14.3 ✓ (4.0e-05) | 22.2 nq (3.5e-01) |
| 35 | raw | 139,861 / 82,250 | RI | 119 ✓ (2.4e-05) | 209 nq (2.0e+03) |
| 35 | scaled | 139,861 / 82,250 | RI | 67.1 ✓ (4.1e-05) | 46.7 nq (1.6e-03) |
| 40 | raw | 235,341 / 135,750 | RI | 2,363 ✓ (1.3e-05) | 166 nq (1.9e+02) |
| 40 | scaled | 235,341 / 135,750 | RI | 339 ✓ (5.3e-05) | 56.2 nq (1.8e-03) |
| 50 | raw | 563,551 / 316,250 | RI | RI | 422 nq (2.2e+03) |
| 50 | scaled | 563,551 / 316,250 | RI | RI | 94.6 nq (1.2e-03) |
| 60 | raw | 1,153,511 / 635,375 | RI | RI | 888 nq (1.3e+03) |
| 60 | scaled | 1,153,511 / 635,375 | RI | RI | 198 ✓ (1.3e-05) |

### T2-6. Every configuration at target 1e-06: wall time (s), outcome, max node3 error

| n | variant | m moment / SOS | cuSKY-M | cuSKY-S | cuLoRADS-M |
|---|---|---|---|---|---|
| 10 | raw | 1,211 / 1,000 | 7.5 ✓ (1.4e-07) | 0.43 ✓ (8.7e-07) | 135 nq (1.0e+00) |
| 10 | scaled | 1,211 / 1,000 | 5.0 ✓ (8.5e-08) | 0.39 ✓ (4.4e-07) | 27.4 nq (1.6e-05) |
| 15 | raw | 5,441 / 3,875 | 1.5 ✓ (2.0e-08) | 1.4 ✓ (3.4e-07) | 250 nq (1.0e+00) |
| 15 | scaled | 5,441 / 3,875 | 1.4 ✓ (6.5e-07) | 1.3 ✓ (5.0e-07) | 33.8 ✓ (7.3e-07) |
| 20 | raw | 16,171 / 10,625 | 4.4 ✓ (3.9e-08) | 2.7 ✓ (7.1e-08) | 458 nq (1.0e+00) |
| 20 | scaled | 16,171 / 10,625 | 2.5 ✓ (2.6e-07) | 2.0 ✓ (4.5e-07) | 21.5 ✓ (2.3e-07) |
| 25 | raw | 38,026 / 23,750 | 12.6 ✓ (1.8e-08) | 9.0 ✓ (7.5e-07) | 706 nq (1.0e+00) |
| 25 | scaled | 38,026 / 23,750 | 5.7 ✓ (5.9e-07) | 5.1 ✓ (7.0e-07) | 39.3 ✓ (3.6e-07) |
| 30 | raw | 76,881 / 46,375 | 81.2 ✓ (2.7e-08) | 31.0 ✓ (8.8e-07) | 485 nq (1.0e+00) |
| 30 | scaled | 76,881 / 46,375 | 41.1 ✓ (6.5e-07) | 13.7 ✓ (7.0e-07) | 27.0 ✓ (7.7e-07) |
| 35 | raw | 139,861 / 82,250 | RI | 129 ✓ (2.2e-07) | 426 nq (1.0e+04) |
| 35 | scaled | 139,861 / 82,250 | RI | 70.8 ✓ (2.7e-07) | 67.5 ✓ (1.8e-07) |
| 40 | raw | 235,341 / 135,750 | RI | 698 ✓ (8.3e-08) | 186 nq (4.6e+02) |
| 40 | scaled | 235,341 / 135,750 | RI | 379 ✓ (2.2e-07) | 47.1 nq (2.7e-04) |
| 50 | raw | 563,551 / 316,250 | RI | RI | 407 nq (7.4e+02) |
| 50 | scaled | 563,551 / 316,250 | RI | RI | 133 ✓ (2.0e-07) |
| 60 | raw | 1,153,511 / 635,375 | RI | RI | 706 nq (8.5e+02) |
| 60 | scaled | 1,153,511 / 635,375 | RI | RI | 333 nq (6.4e-05) |

### T2-8. Every configuration at target 1e-08: wall time (s), outcome, max node3 error

| n | variant | m moment / SOS | cuSKY-M | cuSKY-S | cuLoRADS-M |
|---|---|---|---|---|---|
| 10 | raw | 1,211 / 1,000 | 0.40 ✓ (3.0e-09) | 0.42 ✓ (8.3e-09) | 138 nq (1.0e+00) |
| 10 | scaled | 1,211 / 1,000 | 6.2 ✓ (1.5e-09) | 0.35 ✓ (1.8e-09) | 28.2 nq (3.0e-08) |
| 15 | raw | 5,441 / 3,875 | 1.4 ✓ (5.9e-10) | 1.3 ✓ (3.5e-10) | 252 nq (1.0e+00) |
| 15 | scaled | 5,441 / 3,875 | 1.5 ✓ (4.4e-10) | 1.3 ✓ (9.9e-09) | 33.2 nq (1.9e-08) |
| 20 | raw | 16,171 / 10,625 | 6.1 ✓ (1.4e-11) | 2.8 ✓ (6.2e-09) | 293 nq (1.0e+00) |
| 20 | scaled | 16,171 / 10,625 | 3.0 ✓ (2.8e-09) | 2.1 ✓ (4.1e-09) | 37.2 nq (1.7e-08) |
| 25 | raw | 38,026 / 23,750 | 13.4 ✓ (1.2e-09) | 10.0 ✓ (1.0e-09) | 330 nq (1.0e+00) |
| 25 | scaled | 38,026 / 23,750 | 6.7 ✓ (5.6e-09) | 5.7 ✓ (8.4e-09) | 48.6 ✓ (3.8e-09) |
| 30 | raw | 76,881 / 46,375 | 146 ✓ (1.6e-10) | 31.9 ✓ (3.3e-09) | 490 nq (1.0e+00) |
| 30 | scaled | 76,881 / 46,375 | 45.4 ✓ (6.0e-09) | 16.8 ✓ (6.1e-09) | 25.8 ✓ (2.8e-09) |
| 35 | raw | 139,861 / 82,250 | RI | 140 ✓ (6.5e-10) | 432 nq (1.8e+04) |
| 35 | scaled | 139,861 / 82,250 | RI | 83.3 ✓ (2.5e-09) | 66.1 ✓ (9.2e-09) |
| 40 | raw | 235,341 / 135,750 | RI | 756 ✓ (4.1e-09) | 503 nq (8.9e+03) |
| 40 | scaled | 235,341 / 135,750 | RI | 400 ✓ (7.6e-09) | 78.5 ✓ (6.8e-09) |
| 50 | raw | 563,551 / 316,250 | RI | RI | 501 nq (1.1e+03) |
| 50 | scaled | 563,551 / 316,250 | RI | RI | 135 nq (1.2e-05) |
| 60 | raw | 1,153,511 / 635,375 | RI | RI | 3,633 TO (7.2e+03) |
| 60 | scaled | 1,153,511 / 635,375 | RI | RI | 574 ✓ (5.2e-09) |

Legend: ✓ verified (independent node3 max error ≤ target); nq finished but not verified; TO time-out; num numerical failure; inv invalid or missing output; RI resource-infeasible (not attempted, no time, no penalty); errors in parentheses are max |err_i| of the representative run (Z := C − A*(y)). Wall time: end to end (cuLoRADS: the process inside the container).

### T3. Common feasible subsets: SGM₁₀ (s; unsolved = 10,800 s) and verified counts

| comparison | target | instances | solver | verified | SGM₁₀ (s) | SGM ratio (vs fastest) |
|---|---|---|---|---|---|---|
| cuSKY-moment vs cuLoRADS-moment | 1e-04 | 10 | cuSKY-M | 10 | 7.9 | 1.00 |
| cuSKY-moment vs cuLoRADS-moment | 1e-04 | 10 | cuLoRADS-M | 0 | 10,800 | 1371.19 |
| cuSKY-moment vs cuLoRADS-moment | 1e-06 | 10 | cuSKY-M | 10 | 10.0 | 1.00 |
| cuSKY-moment vs cuLoRADS-moment | 1e-06 | 10 | cuLoRADS-M | 4 | 1,139 | 113.96 |
| cuSKY-moment vs cuLoRADS-moment | 1e-08 | 10 | cuSKY-M | 10 | 10.9 | 1.00 |
| cuSKY-moment vs cuLoRADS-moment | 1e-08 | 10 | cuLoRADS-M | 2 | 3,614 | 332.85 |
| cuSKY-moment vs cuSKY-SOS | 1e-04 | 10 | cuSKY-M | 10 | 7.9 | 1.66 |
| cuSKY-moment vs cuSKY-SOS | 1e-04 | 10 | cuSKY-S | 10 | 4.7 | 1.00 |
| cuSKY-moment vs cuSKY-SOS | 1e-06 | 10 | cuSKY-M | 10 | 10.0 | 1.98 |
| cuSKY-moment vs cuSKY-SOS | 1e-06 | 10 | cuSKY-S | 10 | 5.0 | 1.00 |
| cuSKY-moment vs cuSKY-SOS | 1e-08 | 10 | cuSKY-M | 10 | 10.9 | 2.01 |
| cuSKY-moment vs cuSKY-SOS | 1e-08 | 10 | cuSKY-S | 10 | 5.4 | 1.00 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-04 | 14 | cuSKY-S | 14 | 24.9 | 1.00 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-04 | 14 | cuLoRADS-M | 0 | 10,800 | 433.83 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-06 | 14 | cuSKY-S | 14 | 23.0 | 1.00 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-06 | 14 | cuLoRADS-M | 5 | 1,522 | 66.10 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-08 | 14 | cuSKY-S | 14 | 24.5 | 1.00 |
| cuSKY-SOS vs cuLoRADS-moment | 1e-08 | 14 | cuLoRADS-M | 4 | 2,456 | 100.44 |
| all three | 1e-04 | 10 | cuSKY-M | 10 | 7.9 | 1.66 |
| all three | 1e-04 | 10 | cuSKY-S | 10 | 4.7 | 1.00 |
| all three | 1e-04 | 10 | cuLoRADS-M | 0 | 10,800 | 2280.80 |
| all three | 1e-06 | 10 | cuSKY-M | 10 | 10.0 | 1.98 |
| all three | 1e-06 | 10 | cuSKY-S | 10 | 5.0 | 1.00 |
| all three | 1e-06 | 10 | cuLoRADS-M | 4 | 1,139 | 225.69 |
| all three | 1e-08 | 10 | cuSKY-M | 10 | 10.9 | 2.01 |
| all three | 1e-08 | 10 | cuSKY-S | 10 | 5.4 | 1.00 |
| all three | 1e-08 | 10 | cuLoRADS-M | 2 | 3,614 | 668.93 |

### T4. cuSKY: moment SDP vs SOS SDP of the same relaxation

| n | variant | target | m moment | m SOS | moment: wall (s), iters, GPU GiB | SOS: wall (s), iters, GPU GiB | time ratio moment / SOS | both verified |
|---|---|---|---|---|---|---|---|---|
| 10 | raw | 1e-04 | 1,211 | 1,000 | 0.33, 11, 0.0 | 0.26, 10, 0.0 | 1.29 | yes |
| 10 | raw | 1e-06 | 1,211 | 1,000 | 7.5, 12, 0.0 | 0.43, 12, 0.0 | 17.31 | yes |
| 10 | raw | 1e-08 | 1,211 | 1,000 | 0.40, 14, 0.0 | 0.42, 13, 0.0 | 0.95 | yes |
| 10 | scaled | 1e-04 | 1,211 | 1,000 | 0.25, 6, 0.0 | 0.19, 5, 0.0 | 1.31 | yes |
| 10 | scaled | 1e-06 | 1,211 | 1,000 | 5.0, 8, 0.0 | 0.39, 6, 0.0 | 12.68 | yes |
| 10 | scaled | 1e-08 | 1,211 | 1,000 | 6.2, 8, 0.0 | 0.35, 8, 0.0 | 17.46 | yes |
| 15 | raw | 1e-04 | 5,441 | 3,875 | 1.5, 13, 1.1 | 1.4, 15, 1.0 | 1.08 | yes |
| 15 | raw | 1e-06 | 5,441 | 3,875 | 1.5, 14, 1.1 | 1.4, 16, 1.0 | 1.09 | yes |
| 15 | raw | 1e-08 | 5,441 | 3,875 | 1.4, 15, 1.1 | 1.3, 17, 1.0 | 1.11 | yes |
| 15 | scaled | 1e-04 | 5,441 | 3,875 | 1.3, 6, 1.1 | 1.2, 6, 1.0 | 1.07 | yes |
| 15 | scaled | 1e-06 | 5,441 | 3,875 | 1.4, 7, 1.1 | 1.3, 7, 1.0 | 1.12 | yes |
| 15 | scaled | 1e-08 | 5,441 | 3,875 | 1.5, 8, 1.1 | 1.3, 8, 1.0 | 1.15 | yes |
| 20 | raw | 1e-04 | 16,171 | 10,625 | 3.9, 15, 2.8 | 2.6, 14, 1.7 | 1.48 | yes |
| 20 | raw | 1e-06 | 16,171 | 10,625 | 4.4, 17, 2.8 | 2.7, 16, 1.7 | 1.61 | yes |
| 20 | raw | 1e-08 | 16,171 | 10,625 | 6.1, 22, 2.8 | 2.8, 18, 1.7 | 2.15 | yes |
| 20 | scaled | 1e-04 | 16,171 | 10,625 | 2.5, 7, 2.8 | 1.8, 7, 1.7 | 1.38 | yes |
| 20 | scaled | 1e-06 | 16,171 | 10,625 | 2.5, 7, 2.8 | 2.0, 9, 1.7 | 1.23 | yes |
| 20 | scaled | 1e-08 | 16,171 | 10,625 | 3.0, 8, 2.8 | 2.1, 10, 1.7 | 1.44 | yes |
| 25 | raw | 1e-04 | 38,026 | 23,750 | 11.7, 15, 12.1 | 8.6, 16, 5.1 | 1.36 | yes |
| 25 | raw | 1e-06 | 38,026 | 23,750 | 12.6, 17, 12.1 | 9.0, 18, 5.1 | 1.40 | yes |
| 25 | raw | 1e-08 | 38,026 | 23,750 | 13.4, 18, 12.1 | 10.0, 20, 5.1 | 1.34 | yes |
| 25 | scaled | 1e-04 | 38,026 | 23,750 | 5.9, 7, 12.1 | 4.5, 7, 5.1 | 1.31 | yes |
| 25 | scaled | 1e-06 | 38,026 | 23,750 | 5.7, 7, 12.1 | 5.1, 9, 5.1 | 1.12 | yes |
| 25 | scaled | 1e-08 | 38,026 | 23,750 | 6.7, 8, 12.1 | 5.7, 10, 5.1 | 1.19 | yes |
| 30 | raw | 1e-04 | 76,881 | 46,375 | 70.6, 15, 46.4 | 26.9, 19, 18.1 | 2.62 | yes |
| 30 | raw | 1e-06 | 76,881 | 46,375 | 81.2, 17, 46.4 | 31.0, 22, 18.1 | 2.62 | yes |
| 30 | raw | 1e-08 | 76,881 | 46,375 | 146, 19, 46.5 | 31.9, 23, 18.1 | 4.57 | yes |
| 30 | scaled | 1e-04 | 76,881 | 46,375 | 40.1, 8, 46.4 | 14.3, 9, 18.1 | 2.80 | yes |
| 30 | scaled | 1e-06 | 76,881 | 46,375 | 41.1, 8, 46.4 | 13.7, 9, 18.1 | 2.99 | yes |
| 30 | scaled | 1e-08 | 76,881 | 46,375 | 45.4, 9, 46.4 | 16.8, 11, 18.1 | 2.70 | yes |
| 35 | raw | 1e-04 | 139,861 | 82,250 | RI | 119, 20, 54.0 | – | no |
| 35 | raw | 1e-06 | 139,861 | 82,250 | RI | 129, 22, 54.0 | – | no |
| 35 | raw | 1e-08 | 139,861 | 82,250 | RI | 140, 24, 54.0 | – | no |
| 35 | scaled | 1e-04 | 139,861 | 82,250 | RI | 67.1, 11, 54.0 | – | no |
| 35 | scaled | 1e-06 | 139,861 | 82,250 | RI | 70.8, 12, 54.0 | – | no |
| 35 | scaled | 1e-08 | 139,861 | 82,250 | RI | 83.3, 14, 54.0 | – | no |
| 40 | raw | 1e-04 | 235,341 | 135,750 | RI | 2,363, 22, 138.5 | – | no |
| 40 | raw | 1e-06 | 235,341 | 135,750 | RI | 698, 24, 138.5 | – | no |
| 40 | raw | 1e-08 | 235,341 | 135,750 | RI | 756, 25, 138.5 | – | no |
| 40 | scaled | 1e-04 | 235,341 | 135,750 | RI | 339, 9, 138.5 | – | no |
| 40 | scaled | 1e-06 | 235,341 | 135,750 | RI | 379, 12, 138.5 | – | no |
| 40 | scaled | 1e-08 | 235,341 | 135,750 | RI | 400, 13, 138.5 | – | no |

### T5. cuSKY vs cuLoRADS on the same moment SDP and target

| n | variant | target | cuSKY-M wall (s), E | cuLoRADS-M wall (s), E, own status | cuLoRADS / cuSKY time | both verified |
|---|---|---|---|---|---|---|
| 10 | raw | 1e-04 | 0.33, 3.7e-06 | 140, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 422.9 | no |
| 10 | raw | 1e-06 | 7.5, 1.4e-07 | 135, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 18.0 | no |
| 10 | raw | 1e-08 | 0.40, 3.0e-09 | 138, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 345.2 | no |
| 10 | scaled | 1e-04 | 0.25, 1.2e-05 | 14.2, 3.5e-04, CONVERGED | 55.8 | no |
| 10 | scaled | 1e-06 | 5.0, 8.5e-08 | 27.4, 1.6e-05, STOPPED, OWN ERRORS ABOVE TOL | 5.5 | no |
| 10 | scaled | 1e-08 | 6.2, 1.5e-09 | 28.2, 3.0e-08, STOPPED, OWN ERRORS ABOVE TOL | 4.6 | no |
| 15 | raw | 1e-04 | 1.5, 1.4e-06 | 252, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 164.6 | no |
| 15 | raw | 1e-06 | 1.5, 2.0e-08 | 250, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 162.7 | no |
| 15 | raw | 1e-08 | 1.4, 5.9e-10 | 252, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 174.2 | no |
| 15 | scaled | 1e-04 | 1.3, 3.4e-05 | 15.4, 5.5e-03, STOPPED, OWN ERRORS ABOVE TOL | 11.9 | no |
| 15 | scaled | 1e-06 | 1.4, 6.5e-07 | 33.8, 7.3e-07, CONVERGED | 23.5 | yes |
| 15 | scaled | 1e-08 | 1.5, 4.4e-10 | 33.2, 1.9e-08, STOPPED, OWN ERRORS ABOVE TOL | 22.7 | no |
| 20 | raw | 1e-04 | 3.9, 4.1e-06 | 761, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 196.5 | no |
| 20 | raw | 1e-06 | 4.4, 3.9e-08 | 458, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 105.2 | no |
| 20 | raw | 1e-08 | 6.1, 1.4e-11 | 293, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 48.0 | no |
| 20 | scaled | 1e-04 | 2.5, 1.3e-05 | 20.4, 5.5e-04, CONVERGED | 8.1 | no |
| 20 | scaled | 1e-06 | 2.5, 2.6e-07 | 21.5, 2.3e-07, CONVERGED | 8.7 | yes |
| 20 | scaled | 1e-08 | 3.0, 2.8e-09 | 37.2, 1.7e-08, STOPPED, OWN ERRORS ABOVE TOL | 12.6 | no |
| 25 | raw | 1e-04 | 11.7, 6.1e-06 | 330, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 28.1 | no |
| 25 | raw | 1e-06 | 12.6, 1.8e-08 | 706, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 56.2 | no |
| 25 | raw | 1e-08 | 13.4, 1.2e-09 | 330, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 24.6 | no |
| 25 | scaled | 1e-04 | 5.9, 3.3e-05 | 20.6, 6.1e-04, CONVERGED | 3.5 | no |
| 25 | scaled | 1e-06 | 5.7, 5.9e-07 | 39.3, 3.6e-07, CONVERGED | 6.9 | yes |
| 25 | scaled | 1e-08 | 6.7, 5.6e-09 | 48.6, 3.8e-09, CONVERGED | 7.2 | yes |
| 30 | raw | 1e-04 | 70.6, 1.6e-06 | 481, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 6.8 | no |
| 30 | raw | 1e-06 | 81.2, 2.7e-08 | 485, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 6.0 | no |
| 30 | raw | 1e-08 | 146, 1.6e-10 | 490, 1.0e+00, STOPPED, OWN ERRORS ABOVE TOL | 3.4 | no |
| 30 | scaled | 1e-04 | 40.1, 6.2e-06 | 22.2, 3.5e-01, STOPPED, OWN ERRORS ABOVE TOL | 0.6 | no |
| 30 | scaled | 1e-06 | 41.1, 6.5e-07 | 27.0, 7.7e-07, CONVERGED | 0.7 | yes |
| 30 | scaled | 1e-08 | 45.4, 6.0e-09 | 25.8, 2.8e-09, CONVERGED | 0.6 | yes |
| 35 | raw | 1e-04 | RI | 209, 2.0e+03, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 35 | raw | 1e-06 | RI | 426, 1.0e+04, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 35 | raw | 1e-08 | RI | 432, 1.8e+04, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 35 | scaled | 1e-04 | RI | 46.7, 1.6e-03, CONVERGED | – | no |
| 35 | scaled | 1e-06 | RI | 67.5, 1.8e-07, CONVERGED | – | no |
| 35 | scaled | 1e-08 | RI | 66.1, 9.2e-09, CONVERGED | – | no |
| 40 | raw | 1e-04 | RI | 166, 1.9e+02, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 40 | raw | 1e-06 | RI | 186, 4.6e+02, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 40 | raw | 1e-08 | RI | 503, 8.9e+03, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 40 | scaled | 1e-04 | RI | 56.2, 1.8e-03, CONVERGED | – | no |
| 40 | scaled | 1e-06 | RI | 47.1, 2.7e-04, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 40 | scaled | 1e-08 | RI | 78.5, 6.8e-09, CONVERGED | – | no |
| 50 | raw | 1e-04 | RI | 422, 2.2e+03, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 50 | raw | 1e-06 | RI | 407, 7.4e+02, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 50 | raw | 1e-08 | RI | 501, 1.1e+03, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 50 | scaled | 1e-04 | RI | 94.6, 1.2e-03, CONVERGED | – | no |
| 50 | scaled | 1e-06 | RI | 133, 2.0e-07, CONVERGED | – | no |
| 50 | scaled | 1e-08 | RI | 135, 1.2e-05, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 60 | raw | 1e-04 | RI | 888, 1.3e+03, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 60 | raw | 1e-06 | RI | 706, 8.5e+02, STOPPED, OWN ERRORS ABOVE TOL | – | no |
| 60 | raw | 1e-08 | RI | 3,633, 7.2e+03, TIME LIMIT | – | no |
| 60 | scaled | 1e-04 | RI | 198, 1.3e-05, CONVERGED | – | no |
| 60 | scaled | 1e-06 | RI | 333, 6.4e-05, CONVERGED | – | no |
| 60 | scaled | 1e-08 | RI | 574, 5.2e-09, CONVERGED | – | no |

### T6. Raw vs scaled polynomial: same solver, formulation, n and target

| solver, formulation | n | target | raw: wall (s), outcome, E | scaled: wall (s), outcome, E |
|---|---|---|---|---|
| cuSKY-M | 10 | 1e-04 | 0.33, ok, 3.7e-06 | 0.25, ok, 1.2e-05 |
| cuSKY-M | 10 | 1e-06 | 7.5, ok, 1.4e-07 | 5.0, ok, 8.5e-08 |
| cuSKY-M | 10 | 1e-08 | 0.40, ok, 3.0e-09 | 6.2, ok, 1.5e-09 |
| cuSKY-M | 15 | 1e-04 | 1.5, ok, 1.4e-06 | 1.3, ok, 3.4e-05 |
| cuSKY-M | 15 | 1e-06 | 1.5, ok, 2.0e-08 | 1.4, ok, 6.5e-07 |
| cuSKY-M | 15 | 1e-08 | 1.4, ok, 5.9e-10 | 1.5, ok, 4.4e-10 |
| cuSKY-M | 20 | 1e-04 | 3.9, ok, 4.1e-06 | 2.5, ok, 1.3e-05 |
| cuSKY-M | 20 | 1e-06 | 4.4, ok, 3.9e-08 | 2.5, ok, 2.6e-07 |
| cuSKY-M | 20 | 1e-08 | 6.1, ok, 1.4e-11 | 3.0, ok, 2.8e-09 |
| cuSKY-M | 25 | 1e-04 | 11.7, ok, 6.1e-06 | 5.9, ok, 3.3e-05 |
| cuSKY-M | 25 | 1e-06 | 12.6, ok, 1.8e-08 | 5.7, ok, 5.9e-07 |
| cuSKY-M | 25 | 1e-08 | 13.4, ok, 1.2e-09 | 6.7, ok, 5.6e-09 |
| cuSKY-M | 30 | 1e-04 | 70.6, ok, 1.6e-06 | 40.1, ok, 6.2e-06 |
| cuSKY-M | 30 | 1e-06 | 81.2, ok, 2.7e-08 | 41.1, ok, 6.5e-07 |
| cuSKY-M | 30 | 1e-08 | 146, ok, 1.6e-10 | 45.4, ok, 6.0e-09 |
| cuSKY-S | 10 | 1e-04 | 0.26, ok, 1.8e-05 | 0.19, ok, 3.5e-05 |
| cuSKY-S | 10 | 1e-06 | 0.43, ok, 8.7e-07 | 0.39, ok, 4.4e-07 |
| cuSKY-S | 10 | 1e-08 | 0.42, ok, 8.3e-09 | 0.35, ok, 1.8e-09 |
| cuSKY-S | 15 | 1e-04 | 1.4, ok, 1.3e-05 | 1.2, ok, 8.6e-05 |
| cuSKY-S | 15 | 1e-06 | 1.4, ok, 3.4e-07 | 1.3, ok, 5.0e-07 |
| cuSKY-S | 15 | 1e-08 | 1.3, ok, 3.5e-10 | 1.3, ok, 9.9e-09 |
| cuSKY-S | 20 | 1e-04 | 2.6, ok, 1.2e-05 | 1.8, ok, 4.0e-05 |
| cuSKY-S | 20 | 1e-06 | 2.7, ok, 7.1e-08 | 2.0, ok, 4.5e-07 |
| cuSKY-S | 20 | 1e-08 | 2.8, ok, 6.2e-09 | 2.1, ok, 4.1e-09 |
| cuSKY-S | 25 | 1e-04 | 8.6, ok, 1.1e-05 | 4.5, ok, 5.9e-05 |
| cuSKY-S | 25 | 1e-06 | 9.0, ok, 7.5e-07 | 5.1, ok, 7.0e-07 |
| cuSKY-S | 25 | 1e-08 | 10.0, ok, 1.0e-09 | 5.7, ok, 8.4e-09 |
| cuSKY-S | 30 | 1e-04 | 26.9, ok, 8.6e-05 | 14.3, ok, 4.0e-05 |
| cuSKY-S | 30 | 1e-06 | 31.0, ok, 8.8e-07 | 13.7, ok, 7.0e-07 |
| cuSKY-S | 30 | 1e-08 | 31.9, ok, 3.3e-09 | 16.8, ok, 6.1e-09 |
| cuSKY-S | 35 | 1e-04 | 119, ok, 2.4e-05 | 67.1, ok, 4.1e-05 |
| cuSKY-S | 35 | 1e-06 | 129, ok, 2.2e-07 | 70.8, ok, 2.7e-07 |
| cuSKY-S | 35 | 1e-08 | 140, ok, 6.5e-10 | 83.3, ok, 2.5e-09 |
| cuSKY-S | 40 | 1e-04 | 2,363, ok, 1.3e-05 | 339, ok, 5.3e-05 |
| cuSKY-S | 40 | 1e-06 | 698, ok, 8.3e-08 | 379, ok, 2.2e-07 |
| cuSKY-S | 40 | 1e-08 | 756, ok, 4.1e-09 | 400, ok, 7.6e-09 |
| cuLoRADS-M | 10 | 1e-04 | 140, nq, 1.0e+00 | 14.2, nq, 3.5e-04 |
| cuLoRADS-M | 10 | 1e-06 | 135, nq, 1.0e+00 | 27.4, nq, 1.6e-05 |
| cuLoRADS-M | 10 | 1e-08 | 138, nq, 1.0e+00 | 28.2, nq, 3.0e-08 |
| cuLoRADS-M | 15 | 1e-04 | 252, nq, 1.0e+00 | 15.4, nq, 5.5e-03 |
| cuLoRADS-M | 15 | 1e-06 | 250, nq, 1.0e+00 | 33.8, ok, 7.3e-07 |
| cuLoRADS-M | 15 | 1e-08 | 252, nq, 1.0e+00 | 33.2, nq, 1.9e-08 |
| cuLoRADS-M | 20 | 1e-04 | 761, nq, 1.0e+00 | 20.4, nq, 5.5e-04 |
| cuLoRADS-M | 20 | 1e-06 | 458, nq, 1.0e+00 | 21.5, ok, 2.3e-07 |
| cuLoRADS-M | 20 | 1e-08 | 293, nq, 1.0e+00 | 37.2, nq, 1.7e-08 |
| cuLoRADS-M | 25 | 1e-04 | 330, nq, 1.0e+00 | 20.6, nq, 6.1e-04 |
| cuLoRADS-M | 25 | 1e-06 | 706, nq, 1.0e+00 | 39.3, ok, 3.6e-07 |
| cuLoRADS-M | 25 | 1e-08 | 330, nq, 1.0e+00 | 48.6, ok, 3.8e-09 |
| cuLoRADS-M | 30 | 1e-04 | 481, nq, 1.0e+00 | 22.2, nq, 3.5e-01 |
| cuLoRADS-M | 30 | 1e-06 | 485, nq, 1.0e+00 | 27.0, ok, 7.7e-07 |
| cuLoRADS-M | 30 | 1e-08 | 490, nq, 1.0e+00 | 25.8, ok, 2.8e-09 |
| cuLoRADS-M | 35 | 1e-04 | 209, nq, 2.0e+03 | 46.7, nq, 1.6e-03 |
| cuLoRADS-M | 35 | 1e-06 | 426, nq, 1.0e+04 | 67.5, ok, 1.8e-07 |
| cuLoRADS-M | 35 | 1e-08 | 432, nq, 1.8e+04 | 66.1, ok, 9.2e-09 |
| cuLoRADS-M | 40 | 1e-04 | 166, nq, 1.9e+02 | 56.2, nq, 1.8e-03 |
| cuLoRADS-M | 40 | 1e-06 | 186, nq, 4.6e+02 | 47.1, nq, 2.7e-04 |
| cuLoRADS-M | 40 | 1e-08 | 503, nq, 8.9e+03 | 78.5, ok, 6.8e-09 |
| cuLoRADS-M | 50 | 1e-04 | 422, nq, 2.2e+03 | 94.6, nq, 1.2e-03 |
| cuLoRADS-M | 50 | 1e-06 | 407, nq, 7.4e+02 | 133, ok, 2.0e-07 |
| cuLoRADS-M | 50 | 1e-08 | 501, nq, 1.1e+03 | 135, nq, 1.2e-05 |
| cuLoRADS-M | 60 | 1e-04 | 888, nq, 1.3e+03 | 198, ok, 1.3e-05 |
| cuLoRADS-M | 60 | 1e-06 | 706, nq, 8.5e+02 | 333, nq, 6.4e-05 |
| cuLoRADS-M | 60 | 1e-08 | 3,633, TO, 7.2e+03 | 574, ok, 5.2e-09 |

### T7. Cost of precision: wall time (s) and iterations at 1e-4 / 1e-6 / 1e-8 (verified cells marked ✓)

| solver, formulation | n | variant | wall 1e-4 | wall 1e-6 | wall 1e-8 | iterations 1e-4 / 1e-6 / 1e-8 | ratio 1e-6 / 1e-4 | ratio 1e-8 / 1e-6 |
|---|---|---|---|---|---|---|---|---|
| cuSKY-M | 10 | raw | 0.33 ✓ | 7.5 ✓ | 0.40 ✓ | 11 / 12 / 14 | 22.65 | 0.05 |
| cuSKY-M | 10 | scaled | 0.25 ✓ | 5.0 ✓ | 6.2 ✓ | 6 / 8 / 8 | 19.62 | 1.24 |
| cuSKY-M | 15 | raw | 1.5 ✓ | 1.5 ✓ | 1.4 ✓ | 13 / 14 / 15 | 1.01 | 0.94 |
| cuSKY-M | 15 | scaled | 1.3 ✓ | 1.4 ✓ | 1.5 ✓ | 6 / 7 / 8 | 1.11 | 1.02 |
| cuSKY-M | 20 | raw | 3.9 ✓ | 4.4 ✓ | 6.1 ✓ | 15 / 17 / 22 | 1.12 | 1.40 |
| cuSKY-M | 20 | scaled | 2.5 ✓ | 2.5 ✓ | 3.0 ✓ | 7 / 7 / 8 | 0.99 | 1.19 |
| cuSKY-M | 25 | raw | 11.7 ✓ | 12.6 ✓ | 13.4 ✓ | 15 / 17 / 18 | 1.07 | 1.07 |
| cuSKY-M | 25 | scaled | 5.9 ✓ | 5.7 ✓ | 6.7 ✓ | 7 / 7 / 8 | 0.97 | 1.18 |
| cuSKY-M | 30 | raw | 70.6 ✓ | 81.2 ✓ | 146 ✓ | 15 / 17 / 19 | 1.15 | 1.80 |
| cuSKY-M | 30 | scaled | 40.1 ✓ | 41.1 ✓ | 45.4 ✓ | 8 / 8 / 9 | 1.02 | 1.11 |
| cuSKY-S | 10 | raw | 0.26 ✓ | 0.43 ✓ | 0.42 ✓ | 10 / 12 / 13 | 1.69 | 0.97 |
| cuSKY-S | 10 | scaled | 0.19 ✓ | 0.39 ✓ | 0.35 ✓ | 5 / 6 / 8 | 2.03 | 0.90 |
| cuSKY-S | 15 | raw | 1.4 ✓ | 1.4 ✓ | 1.3 ✓ | 15 / 16 / 17 | 1.00 | 0.92 |
| cuSKY-S | 15 | scaled | 1.2 ✓ | 1.3 ✓ | 1.3 ✓ | 6 / 7 / 8 | 1.07 | 0.99 |
| cuSKY-S | 20 | raw | 2.6 ✓ | 2.7 ✓ | 2.8 ✓ | 14 / 16 / 18 | 1.04 | 1.05 |
| cuSKY-S | 20 | scaled | 1.8 ✓ | 2.0 ✓ | 2.1 ✓ | 7 / 9 / 10 | 1.11 | 1.02 |
| cuSKY-S | 25 | raw | 8.6 ✓ | 9.0 ✓ | 10.0 ✓ | 16 / 18 / 20 | 1.04 | 1.12 |
| cuSKY-S | 25 | scaled | 4.5 ✓ | 5.1 ✓ | 5.7 ✓ | 7 / 9 / 10 | 1.13 | 1.12 |
| cuSKY-S | 30 | raw | 26.9 ✓ | 31.0 ✓ | 31.9 ✓ | 19 / 22 / 23 | 1.15 | 1.03 |
| cuSKY-S | 30 | scaled | 14.3 ✓ | 13.7 ✓ | 16.8 ✓ | 9 / 9 / 11 | 0.96 | 1.22 |
| cuSKY-S | 35 | raw | 119 ✓ | 129 ✓ | 140 ✓ | 20 / 22 / 24 | 1.08 | 1.09 |
| cuSKY-S | 35 | scaled | 67.1 ✓ | 70.8 ✓ | 83.3 ✓ | 11 / 12 / 14 | 1.05 | 1.18 |
| cuSKY-S | 40 | raw | 2,363 ✓ | 698 ✓ | 756 ✓ | 22 / 24 / 25 | 0.30 | 1.08 |
| cuSKY-S | 40 | scaled | 339 ✓ | 379 ✓ | 400 ✓ | 9 / 12 / 13 | 1.12 | 1.06 |
| cuLoRADS-M | 10 | raw | 140 | 135 | 138 | 126 / 115 / 130 | – | – |
| cuLoRADS-M | 10 | scaled | 14.2 | 27.4 | 28.2 | 11 / 19 / 25 | – | – |
| cuLoRADS-M | 15 | raw | 252 | 250 | 252 | 137 / 131 / 136 | – | – |
| cuLoRADS-M | 15 | scaled | 15.4 | 33.8 ✓ | 33.2 | 111 / 20 / 25 | – | – |
| cuLoRADS-M | 20 | raw | 761 | 458 | 293 | 115 / 118 / 115 | – | – |
| cuLoRADS-M | 20 | scaled | 20.4 | 21.5 ✓ | 37.2 | 601 / 19 / 26 | – | – |
| cuLoRADS-M | 25 | raw | 330 | 706 | 330 | 121 / 123 / 124 | – | – |
| cuLoRADS-M | 25 | scaled | 20.6 | 39.3 ✓ | 48.6 ✓ | 20 / 21 / 28 | – | 1.24 |
| cuLoRADS-M | 30 | raw | 481 | 485 | 490 | 128 / 127 / 128 | – | – |
| cuLoRADS-M | 30 | scaled | 22.2 | 27.0 ✓ | 25.8 ✓ | 957 / 20 / 26 | – | 0.96 |
| cuLoRADS-M | 35 | raw | 209 | 426 | 432 | 146 / 146 / 146 | – | – |
| cuLoRADS-M | 35 | scaled | 46.7 | 67.5 ✓ | 66.1 ✓ | 57 / 71 / 116 | – | 0.98 |
| cuLoRADS-M | 40 | raw | 166 | 186 | 503 | 146 / 146 / 150 | – | – |
| cuLoRADS-M | 40 | scaled | 56.2 | 47.1 | 78.5 ✓ | 60 / 64 / 124 | – | – |
| cuLoRADS-M | 50 | raw | 422 | 407 | 501 | 151 / 151 / 151 | – | – |
| cuLoRADS-M | 50 | scaled | 94.6 | 133 ✓ | 135 | 74 / 85 / 123 | – | – |
| cuLoRADS-M | 60 | raw | 888 | 706 | 3,633 | 157 / 151 / 6550 | – | – |
| cuLoRADS-M | 60 | scaled | 198 ✓ | 333 | 574 ✓ | 86 / 97 / 171 | – | – |

### T7b. cuSKY: iterations, FP64 factorizations (failed ones restarted with a larger shift) and polishing time per target (n >= 15)

| formulation | n | variant | iterations 1e-4 / 1e-6 / 1e-8 | factorizations (failed) 1e-4 / 1e-6 / 1e-8 | polish s 1e-4 / 1e-6 / 1e-8 | wall s 1e-4 / 1e-6 / 1e-8 |
|---|---|---|---|---|---|---|
| moment | 15 | raw | 13 / 14 / 15 | 13 (0) / 14 (0) / 15 (0) | 0.0 / 0.0 / 0.0 | 1.5 / 1.5 / 1.4 |
| moment | 15 | scaled | 6 / 7 / 8 | 6 (0) / 7 (0) / 8 (0) | 0.0 / 0.0 / 0.0 | 1.3 / 1.4 / 1.5 |
| moment | 20 | raw | 15 / 17 / 22 | 15 (0) / 17 (0) / 34 (9) | 0.0 / 0.0 / 0.4 | 3.9 / 4.4 / 6.1 |
| moment | 20 | scaled | 7 / 7 / 8 | 7 (0) / 7 (0) / 8 (0) | 0.0 / 0.0 / 0.0 | 2.5 / 2.5 / 3.0 |
| moment | 25 | raw | 15 / 17 / 18 | 15 (0) / 17 (0) / 18 (0) | 0.0 / 0.0 / 0.0 | 11.7 / 12.6 / 13.4 |
| moment | 25 | scaled | 7 / 7 / 8 | 7 (0) / 7 (0) / 8 (0) | 0.0 / 0.0 / 0.0 | 5.9 / 5.7 / 6.7 |
| moment | 30 | raw | 15 / 17 / 19 | 15 (0) / 17 (0) / 30 (5) | 0.0 / 0.0 / 34.6 | 70.6 / 81.2 / 146 |
| moment | 30 | scaled | 8 / 8 / 9 | 8 (0) / 8 (0) / 9 (0) | 0.0 / 0.0 / 0.0 | 40.1 / 41.1 / 45.4 |
| sos | 15 | raw | 15 / 16 / 17 | 15 (0) / 16 (0) / 17 (0) | 0.0 / 0.0 / 0.0 | 1.4 / 1.4 / 1.3 |
| sos | 15 | scaled | 6 / 7 / 8 | 6 (0) / 7 (0) / 8 (0) | 0.0 / 0.0 / 0.0 | 1.2 / 1.3 / 1.3 |
| sos | 20 | raw | 14 / 16 / 18 | 14 (0) / 16 (0) / 18 (0) | 0.0 / 0.0 / 0.0 | 2.6 / 2.7 / 2.8 |
| sos | 20 | scaled | 7 / 9 / 10 | 7 (0) / 9 (0) / 10 (0) | 0.0 / 0.0 / 0.0 | 1.8 / 2.0 / 2.1 |
| sos | 25 | raw | 16 / 18 / 20 | 16 (0) / 18 (0) / 20 (0) | 0.0 / 0.0 / 0.0 | 8.6 / 9.0 / 10.0 |
| sos | 25 | scaled | 7 / 9 / 10 | 7 (0) / 9 (0) / 10 (0) | 0.0 / 0.0 / 0.0 | 4.5 / 5.1 / 5.7 |
| sos | 30 | raw | 19 / 22 / 23 | 19 (0) / 22 (0) / 23 (0) | 0.0 / 0.0 / 0.0 | 26.9 / 31.0 / 31.9 |
| sos | 30 | scaled | 9 / 9 / 11 | 9 (0) / 9 (0) / 11 (0) | 0.0 / 0.0 / 0.0 | 14.3 / 13.7 / 16.8 |
| sos | 35 | raw | 20 / 22 / 24 | 20 (0) / 22 (0) / 24 (0) | 0.0 / 0.0 / 0.0 | 119 / 129 / 140 |
| sos | 35 | scaled | 11 / 12 / 14 | 11 (0) / 12 (0) / 14 (0) | 0.0 / 0.0 / 0.0 | 67.1 / 70.8 / 83.3 |
| sos | 40 | raw | 22 / 24 / 25 | 22 (0) / 24 (0) / 25 (0) | 0.0 / 0.0 / 0.0 | 2,363 / 698 / 756 |
| sos | 40 | scaled | 9 / 12 / 13 | 9 (0) / 12 (0) / 13 (0) | 0.0 / 0.0 / 0.0 | 339 / 379 / 400 |

### T8. Tightness and rank at target 1e-8, per instance (the most accurate verified cell of each instance and variant)

| n | variant | best cell | E | f_SDP (raw scale) | f_local (raw) | (f_local − f_SDP) / (1 + abs f_local) | f(x̂) (raw) | (f(x̂) − f_SDP) / (1 + abs f(x̂)) | λ₂/λ₁ | rank (λ > 1e-6 λ₁) | local search hits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | raw | cuSKY-M | 3.0e-09 | -500.4453147 | -500.4453156 | -1.8e-09 | -500.4453156 | -1.7e-09 | 2.1e-09 | 1 | 106/300 |
| 10 | scaled | cuSKY-M | 1.5e-09 | -500.4452972 | -500.4453156 | -3.7e-08 | -500.4453156 | -3.7e-08 | 7.5e-09 | 1 | 106/300 |
| 15 | raw | cuSKY-S | 3.5e-10 | -6809.169323 | -6809.169543 | -3.2e-08 | -6809.169543 | -3.2e-08 | 9.6e-09 | 1 | 19/300 |
| 15 | scaled | cuSKY-M | 4.4e-10 | -6809.169427 | -6809.169543 | -1.7e-08 | -6809.169542 | -1.7e-08 | 1.9e-09 | 1 | 19/300 |
| 20 | raw | cuSKY-M | 1.4e-11 | -27213.14688 | -27213.14688 | -5.5e-12 | -27213.14688 | -5.5e-12 | 4.3e-13 | 1 | 24/300 |
| 20 | scaled | cuSKY-M | 2.8e-09 | -27213.14333 | -27213.14688 | -1.3e-07 | -27213.14688 | -1.3e-07 | 2.3e-08 | 1 | 24/300 |
| 25 | raw | cuSKY-S | 1.0e-09 | -94785.08154 | -94785.08173 | -2.0e-09 | -94785.08173 | -2.0e-09 | 1.2e-10 | 1 | 26/300 |
| 25 | scaled | cuLoRADS-M | 3.8e-09 | -94785.07831 | -94785.08173 | -3.6e-08 | -94785.08173 | -3.6e-08 | 8.5e-09 | 1 | 26/300 |
| 30 | raw | cuSKY-M | 1.6e-10 | -172109.7942 | -172109.7961 | -1.1e-08 | -172109.796 | -1.1e-08 | 5.6e-09 | 1 | 7/300 |
| 30 | scaled | cuLoRADS-M | 2.8e-09 | -172109.7952 | -172109.7961 | -5.2e-09 | -172109.7961 | -5.2e-09 | 6.1e-09 | 1 | 7/300 |
| 35 | raw | cuSKY-S | 6.5e-10 | -395015.0877 | -395015.1477 | -1.5e-07 | -395015.147 | -1.5e-07 | 2.8e-08 | 1 | 7/300 |
| 35 | scaled | cuSKY-S | 2.5e-09 | -395015.0875 | -395015.1477 | -1.5e-07 | -395015.1466 | -1.5e-07 | 6.6e-07 | 1 | 7/300 |
| 40 | raw | cuSKY-S | 4.1e-09 | -750226.6877 | -750226.6938 | -8.2e-09 | -750226.6938 | -8.2e-09 | 2.5e-09 | 1 | 3/300 |
| 40 | scaled | cuLoRADS-M | 6.8e-09 | -750226.6449 | -750226.6938 | -6.5e-08 | -750226.6938 | -6.5e-08 | 6.6e-09 | 1 | 3/300 |
| 50 | raw | none verified at 1e-8 | | | -2543803.973 | | | | | | 2/300 |
| 50 | scaled | none verified at 1e-8 | | | -2543803.973 | | | | | | 2/300 |
| 60 | raw | none verified at 1e-8 | | | -6613649.354 | | | | | | 3/300 |
| 60 | scaled | cuLoRADS-M | 5.2e-09 | -6613649.517 | -6613649.354 | 2.5e-08 | -6613649.354 | 2.5e-08 | 1.2e-08 | 1 | 3/300 |

### T9. Memory: Schur complement estimate, measured peaks, classes

| n | form | m | 8 m² (GB) | share of H200 | cuSKY class | cuSKY peak GPU (GiB, max over targets) | cuSKY peak RSS (GiB) | cuLoRADS peak GPU (GiB) | cuLoRADS peak RSS (GiB) |
|---|---|---|---|---|---|---|---|---|---|
| 10 | moment | 1,211 | 0.0 | 0.0% | FEASIBLE | 0.00 | 0.29 | 0.80 | 2.2 |
| 10 | sos | 1,000 | 0.0 | 0.0% | FEASIBLE | 0.00 | 0.29 | not planned |  |
| 15 | moment | 5,441 | 0.2 | 0.2% | FEASIBLE | 1.1 | 0.68 | 0.80 | 2.1 |
| 15 | sos | 3,875 | 0.1 | 0.1% | FEASIBLE | 0.98 | 0.52 | not planned |  |
| 20 | moment | 16,171 | 2.1 | 1.4% | FEASIBLE | 2.8 | 2.5 | 0.83 | 2.2 |
| 20 | sos | 10,625 | 0.9 | 0.6% | FEASIBLE | 1.7 | 1.4 | not planned |  |
| 25 | moment | 38,026 | 11.6 | 7.7% | FEASIBLE | 12.1 | 11.3 | 0.83 | 2.2 |
| 25 | sos | 23,750 | 4.5 | 3.0% | FEASIBLE | 5.1 | 4.9 | not planned |  |
| 30 | moment | 76,881 | 47.3 | 31.4% | FEASIBLE | 46.5 | 44.8 | 0.87 | 2.2 |
| 30 | sos | 46,375 | 17.2 | 11.4% | FEASIBLE | 18.1 | 16.6 | not planned |  |
| 35 | moment | 139,861 | 156.5 | 103.8% | RESOURCE_INFEASIBLE | – | – | 0.96 | 2.5 |
| 35 | sos | 82,250 | 54.1 | 35.9% | FEASIBLE | 54.0 | 51.1 | not planned |  |
| 40 | moment | 235,341 | 443.1 | 293.9% | RESOURCE_INFEASIBLE | – | – | 1.0 | 2.4 |
| 40 | sos | 135,750 | 147.4 | 97.8% | NEAR_LIMIT (pilot: GPU fits) | 139 | 139 | not planned |  |
| 50 | moment | 563,551 | 2,540.7 | 1685.3% | RESOURCE_INFEASIBLE | – | – | 1.2 | 2.6 |
| 50 | sos | 316,250 | 800.1 | 530.7% | RESOURCE_INFEASIBLE | – | – | not planned |  |
| 60 | moment | 1,153,511 | 10,644.7 | 7060.9% | RESOURCE_INFEASIBLE | – | – | 1.9 | 3.0 |
| 60 | sos | 635,375 | 3,229.6 | 2142.3% | RESOURCE_INFEASIBLE | – | – | not planned |  |

### T10. cuSKY native (PSD-lifted) Z, a separate diagnostic (never used for qualification)

| formulation | target | cells with a check | native Z valid | verified with Z := C − A*(y) | verified with the native Z | median native E / reconstructed E |
|---|---|---|---|---|---|---|
| moment | 1e-04 | 10 | 10 | 10 | 8 | 9.37 |
| moment | 1e-06 | 10 | 10 | 10 | 9 | 1.54 |
| moment | 1e-08 | 10 | 10 | 10 | 8 | 1.32 |
| sos | 1e-04 | 14 | 14 | 14 | 7 | 2.51 |
| sos | 1e-06 | 14 | 14 | 14 | 10 | 1.33 |
| sos | 1e-08 | 14 | 14 | 14 | 9 | 1.68 |

### T11. Every attempted configuration that was not verified

| solver, formulation | n | variant | target | outcome | solver status | E (node3) | solver's own printed errors | wall (s) | runs verified / runs | note |
|---|---|---|---|---|---|---|---|---|---|---|
| cuLoRADS-M | 10 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 3.4e-07, 1.0e+00 | 140 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 10 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 1.0e-06, 1.0e+00 | 135 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 10 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 1.1e-06, 1.0e+00 | 138 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 10 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 3.5e-04 | 2.3e-05, 2.5e-05, 2.4e-05 | 14.2 | 0/3 | 1 re-optimizations |
| cuLoRADS-M | 10 | scaled | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.6e-05 | 8.3e-07, 1.1e-06, 3.8e-07 | 27.4 | 1/3 | 2 re-optimizations |
| cuLoRADS-M | 10 | scaled | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 3.0e-08 | 9.7e-09, 0.0e+00, 3.0e-08 | 28.2 | 1/3 | 2 re-optimizations |
| cuLoRADS-M | 15 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 252 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 15 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 250 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 15 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 252 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 15 | scaled | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 5.5e-03 | 1.3e-05, 2.8e-04, 2.9e-06 | 15.4 | 1/3 | 1 re-optimizations |
| cuLoRADS-M | 15 | scaled | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.9e-08 | 4.1e-09, 2.0e-10, 1.8e-08 | 33.2 | 1/3 | 2 re-optimizations |
| cuLoRADS-M | 20 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 761 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 20 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 458 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 20 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 293 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 20 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 5.5e-04 | 2.6e-06, 1.9e-05, 1.9e-05 | 20.4 | 0/3 | 3 re-optimizations |
| cuLoRADS-M | 20 | scaled | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.7e-08 | 5.9e-09, 1.2e-10, 1.7e-08 | 37.2 | 1/3 | 2 re-optimizations |
| cuLoRADS-M | 25 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 330 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 25 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 706 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 25 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 330 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 25 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 6.1e-04 | 1.3e-05, 1.6e-05, 6.1e-05 | 20.6 | 0/3 | 3 re-optimizations |
| cuLoRADS-M | 30 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 481 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 30 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 485 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 30 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+00 | 5.0e-01, 0.0e+00, 1.0e+00 | 490 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 30 | scaled | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 3.5e-01 | 8.8e-05, 7.2e-03, 4.2e-05 | 22.2 | 0/3 | 3 re-optimizations |
| cuLoRADS-M | 35 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 2.0e+03 | 2.0e+03, 2.6e-01, 1.0e+00 | 209 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 35 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.0e+04 | 1.0e+04, 8.2e-01, 1.0e+00 | 426 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 35 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.8e+04 | 1.8e+04, –, 1.0e+00 | 432 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 35 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 1.6e-03 | 1.3e-05, 2.8e-05, 5.4e-05 | 46.7 | 0/3 | 4 re-optimizations |
| cuLoRADS-M | 40 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.9e+02 | 1.9e+02, 4.1e-02, 1.0e+00 | 166 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 40 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 4.6e+02 | 4.6e+02, 5.2e-02, 1.0e+00 | 186 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 40 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 8.9e+03 | 8.9e+03, 9.3e-01, 1.0e+00 | 503 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 40 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 1.8e-03 | 3.3e-05, 2.6e-05, 6.1e-06 | 56.2 | 1/3 | 4 re-optimizations |
| cuLoRADS-M | 40 | scaled | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 2.7e-04 | 8.8e-07, 3.9e-06, 6.5e-06 | 47.1 | 1/3 | 3 re-optimizations |
| cuLoRADS-M | 50 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 2.2e+03 | 2.2e+03, 1.0e-01, 1.0e+00 | 422 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 50 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 7.4e+02 | 7.4e+02, 3.2e-02, 1.0e+00 | 407 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 50 | raw | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.1e+03 | 1.1e+03, 3.4e-02, 1.0e+00 | 501 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 50 | scaled | 1e-04 | NOT_QUALIFIED | CONVERGED | 1.2e-03 | 6.5e-06, 1.3e-05, 2.9e-05 | 94.6 | 0/1 | 4 re-optimizations |
| cuLoRADS-M | 50 | scaled | 1e-08 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.2e-05 | 8.5e-09, 1.3e-07, 3.7e-09 | 135 | 0/1 | 3 re-optimizations |
| cuLoRADS-M | 60 | raw | 1e-04 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 1.3e+03 | 1.3e+03, 3.8e-02, 1.0e+00 | 888 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 60 | raw | 1e-06 | NOT_QUALIFIED | STOPPED, OWN ERRORS ABOVE TOL | 8.5e+02 | 8.5e+02, 7.4e-02, 1.0e+00 | 706 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 60 | raw | 1e-08 | TIMEOUT | TIME LIMIT | 7.2e+03 | 1.5e+02, 6.7e-01, 8.0e-01 | 3,633 | 0/1 | 12 re-optimizations |
| cuLoRADS-M | 60 | scaled | 1e-06 | NOT_QUALIFIED | CONVERGED | 6.4e-05 | 1.5e-07, 5.6e-07, 1.4e-07 | 333 | 0/1 | 2 re-optimizations |

### T12. Solver-reported success against the independent check (attempted cells)

| solver, formulation | target | reported success & verified | reported success, not verified | no reported success, verified | neither |
|---|---|---|---|---|---|
| cuSKY-M | 1e-04 | 10 | 0 | 0 | 0 |
| cuSKY-M | 1e-06 | 10 | 0 | 0 | 0 |
| cuSKY-M | 1e-08 | 10 | 0 | 0 | 0 |
| cuSKY-S | 1e-04 | 14 | 0 | 0 | 0 |
| cuSKY-S | 1e-06 | 14 | 0 | 0 | 0 |
| cuSKY-S | 1e-08 | 14 | 0 | 0 | 0 |
| cuLoRADS-M | 1e-04 | 1 | 6 | 0 | 11 |
| cuLoRADS-M | 1e-06 | 6 | 1 | 0 | 11 |
| cuLoRADS-M | 1e-08 | 5 | 0 | 0 | 13 |

### T13. Sensitivity (not the primary result): verified counts if the six errors are normalized by sums, 1 + Σ|b_i| and 1 + Σ|C_ij| (the normalization both solvers' stopping tests and printed errors use)

| solver, formulation | target | attempted | verified, node3 (primary) | verified, sum-normalized | difference |
|---|---|---|---|---|---|
| cuSKY-M | 1e-04 | 10 | 10 | 10 | +0 |
| cuSKY-M | 1e-06 | 10 | 10 | 10 | +0 |
| cuSKY-M | 1e-08 | 10 | 10 | 10 | +0 |
| cuSKY-S | 1e-04 | 14 | 14 | 14 | +0 |
| cuSKY-S | 1e-06 | 14 | 14 | 14 | +0 |
| cuSKY-S | 1e-08 | 14 | 14 | 14 | +0 |
| cuLoRADS-M | 1e-04 | 18 | 1 | 7 | +6 |
| cuLoRADS-M | 1e-06 | 18 | 6 | 7 | +1 |
| cuLoRADS-M | 1e-08 | 18 | 5 | 5 | +0 |

Sum-normalized counts use the representative run of each cell (one run; the two-of-three rule is applied only to the primary measure).

### T14. Timing sensitivity (not the primary result): each cuSKY timed configuration run once more on another H200 at another time; cuSKY is deterministic, so the logs must match and only the wall time may differ

67 reruns; logs identical to the primary run's: 67 of 67. Wall-time ratio rerun / primary: median 1.00, geometric mean 0.84, min 0.05, max 1.29.

| config | file | primary wall (s), node | rerun wall (s), node | rerun / primary | log |
|---|---|---|---|---|---|
| S8 | randpop_n10_s1_scaled_moment | 5.6, holygpu8a18103 | 0.28, holygpu8a18103 | 0.05 ** | identical (4 |
| S6 | randpop_n10_s1_moment | 7.5, holygpu8a16603 | 0.38, holygpu8a18103 | 0.05 ** | identical (5 |
| S6 | randpop_n10_s1_scaled_moment | 4.7, holygpu8a18103 | 0.50, holygpu8a18103 | 0.11 ** | identical (4 |
| S4 | randpop_n40_s1_sos | 2,363, holygpu8a16504 | 645, holygpu8a16601 | 0.27 ** | identical (6 |
| S6 | randpop_n10_s1_scaled_sos | 0.39, holygpu8a18103 | 0.20, holygpu8a18103 | 0.52 ** | identical (4 |
| S8 | randpop_n10_s1_sos | 0.53, holygpu8a16601 | 0.29, holygpu8a18103 | 0.55 ** | identical (5 |
| S8 | randpop_n10_s1_scaled_sos | 0.37, holygpu8a18103 | 0.23, holygpu8a18103 | 0.62 ** | identical (4 |
| S6 | randpop_n10_s1_sos | 0.61, holygpu8a16603 | 0.47, holygpu8a18103 | 0.77 | identical (4 |
| S8 | randpop_n15_s1_moment | 1.4, holygpu8a16601 | 1.9, holygpu8a18103 | 1.29 | identical (5 |
| S4 | randpop_n15_s1_scaled_sos | 1.4, holygpu8a16603 | 1.2, holygpu8a18103 | 0.86 | identical (4 |
| S6 | randpop_n15_s1_moment | 1.6, holygpu8a16601 | 1.8, holygpu8a18103 | 1.15 | identical (5 |
| S4 | randpop_n20_s1_sos | 2.9, holygpu8a16601 | 2.5, holygpu8a18103 | 0.88 | identical (5 |
| S4 | randpop_n10_s1_moment | 0.61, holygpu8a16601 | 0.54, holygpu8a18103 | 0.88 | identical (4 |
| S8 | randpop_n15_s1_sos | 1.3, holygpu8a16601 | 1.5, holygpu8a18103 | 1.14 | identical (5 |
| S6 | randpop_n15_s1_scaled_moment | 1.5, holygpu8a16603 | 1.3, holygpu8a18103 | 0.88 | identical (4 |
| S8 | randpop_n10_s1_moment | 0.40, holygpu8a16601 | 0.45, holygpu8a18103 | 1.14 | identical (5 |
| S4 | randpop_n10_s1_scaled_moment | 0.25, holygpu8a16601 | 0.28, holygpu8a18103 | 1.11 | identical (4 |
| S4 | randpop_n15_s1_moment | 1.6, holygpu8a18103 | 1.7, holygpu8a18103 | 1.10 | identical (5 |
| S4 | randpop_n10_s1_sos | 0.28, holygpu8a16601 | 0.26, holygpu8a18103 | 0.91 | identical (4 |
| S8 | randpop_n20_s1_scaled_moment | 3.0, holygpu8a18103 | 2.7, holygpu8a18103 | 0.91 | identical (4 |
| S6 | randpop_n15_s1_scaled_sos | 1.2, holygpu8a16603 | 1.2, holygpu8a18103 | 1.08 | identical (4 |
| S4 | randpop_n25_s1_scaled_moment | 5.9, holygpu8a18103 | 6.3, holygpu8a18103 | 1.08 | identical (4 |
| S8 | randpop_n30_s1_scaled_moment | 46.3, holygpu8a16603 | 42.9, holygpu8a18103 | 0.93 | identical (4 |
| S8 | randpop_n15_s1_scaled_moment | 1.5, holygpu8a18103 | 1.4, holygpu8a18103 | 0.93 | identical (4 |
| S6 | randpop_n20_s1_scaled_moment | 2.6, holygpu8a18103 | 2.5, holygpu8a18103 | 0.94 | identical (4 |
| S4 | randpop_n10_s1_scaled_sos | 0.19, holygpu8a16601 | 0.20, holygpu8a18103 | 1.06 | identical (4 |
| S6 | randpop_n20_s1_moment | 4.4, holygpu8a16601 | 4.1, holygpu8a18103 | 0.95 | identical (5 |
| S4 | randpop_n20_s1_scaled_moment | 2.6, holygpu8a16603 | 2.4, holygpu8a18103 | 0.95 | identical (4 |
| S8 | randpop_n25_s1_scaled_moment | 6.7, holygpu8a16601 | 6.4, holygpu8a18103 | 0.96 | identical (4 |
| S6 | randpop_n20_s1_scaled_sos | 2.0, holygpu8a18103 | 1.9, holygpu8a18103 | 0.96 | identical (4 |
| S6 | randpop_n30_s1_scaled_moment | 40.6, holygpu8a16603 | 38.9, holygpu8a18103 | 0.96 | identical (4 |
| S4 | randpop_n30_s1_moment | 70.6, holygpu8a18103 | 73.4, holygpu8a18103 | 1.04 | identical (5 |
| S4 | randpop_n30_s1_sos | 26.9, holygpu8a18103 | 28.0, holygpu8a18103 | 1.04 | identical (5 |
| S8 | randpop_n30_s1_scaled_sos | 16.8, holygpu8a16603 | 16.3, holygpu8a18103 | 0.97 | identical (5 |
| S4 | randpop_n35_s1_scaled_sos | 67.1, holygpu8a16603 | 65.1, holygpu8a18103 | 0.97 | identical (5 |
| S8 | randpop_n35_s1_scaled_sos | 83.3, holygpu8a18103 | 85.4, holygpu8a18103 | 1.03 | identical (5 |
| S8 | randpop_n20_s1_sos | 2.8, holygpu8a16603 | 2.9, holygpu8a18103 | 1.02 | identical (5 |
| S4 | randpop_n20_s1_moment | 3.9, holygpu8a16601 | 3.9, holygpu8a18103 | 1.02 | identical (5 |
| S4 | randpop_n15_s1_scaled_moment | 1.3, holygpu8a16603 | 1.3, holygpu8a18103 | 0.98 | identical (4 |
| S4 | randpop_n30_s1_scaled_sos | 14.4, holygpu8a16603 | 14.1, holygpu8a18103 | 0.98 | identical (4 |
| S8 | randpop_n35_s1_sos | 140, holygpu8a16601 | 143, holygpu8a18103 | 1.02 | identical (6 |
| S8 | randpop_n25_s1_moment | 13.4, holygpu8a18103 | 13.2, holygpu8a18103 | 0.98 | identical (5 |
| S6 | randpop_n30_s1_scaled_sos | 13.5, holygpu8a16603 | 13.7, holygpu8a18103 | 1.02 | identical (4 |
| S8 | randpop_n20_s1_scaled_sos | 2.0, holygpu8a18103 | 2.1, holygpu8a18103 | 1.02 | identical (5 |
| S6 | randpop_n25_s1_sos | 8.9, holygpu8a16601 | 9.0, holygpu8a18103 | 1.02 | identical (5 |
| S4 | randpop_n25_s1_moment | 11.9, holygpu8a16601 | 12.1, holygpu8a18103 | 1.02 | identical (5 |
| S4 | randpop_n20_s1_scaled_sos | 1.8, holygpu8a16603 | 1.8, holygpu8a18103 | 1.02 | identical (4 |
| S6 | randpop_n30_s1_sos | 31.0, holygpu8a16601 | 31.4, holygpu8a18103 | 1.01 | identical (6 |
| S8 | randpop_n20_s1_moment | 6.1, holygpu8a16603 | 6.1, holygpu8a18103 | 1.01 | identical (6 |
| S4 | randpop_n30_s1_scaled_moment | 40.6, holygpu8a16603 | 41.1, holygpu8a18103 | 1.01 | identical (4 |
| S8 | randpop_n25_s1_sos | 10.0, holygpu8a18103 | 9.9, holygpu8a18103 | 0.99 | identical (6 |
| S6 | randpop_n35_s1_scaled_sos | 70.8, holygpu8a16601 | 71.4, holygpu8a18103 | 1.01 | identical (5 |
| S4 | randpop_n35_s1_sos | 119, holygpu8a16601 | 118, holygpu8a18103 | 0.99 | identical (6 |
| S6 | randpop_n20_s1_sos | 2.7, holygpu8a16601 | 2.7, holygpu8a18103 | 0.99 | identical (5 |
| S8 | randpop_n30_s1_sos | 32.4, holygpu8a16601 | 32.2, holygpu8a18103 | 0.99 | identical (6 |
| S4 | randpop_n25_s1_scaled_sos | 4.4, holygpu8a18103 | 4.4, holygpu8a18103 | 0.99 | identical (4 |
| S6 | randpop_n25_s1_moment | 12.4, holygpu8a16601 | 12.5, holygpu8a18103 | 1.01 | identical (5 |
| S8 | randpop_n15_s1_scaled_sos | 1.3, holygpu8a18103 | 1.3, holygpu8a18103 | 0.99 | identical (4 |
| S4 | randpop_n15_s1_sos | 1.4, holygpu8a18103 | 1.4, holygpu8a18103 | 1.00 | identical (5 |
| S6 | randpop_n15_s1_sos | 1.4, holygpu8a16601 | 1.4, holygpu8a18103 | 1.00 | identical (5 |
| S6 | randpop_n30_s1_moment | 81.2, holygpu8a16601 | 81.4, holygpu8a18103 | 1.00 | identical (5 |
| S8 | randpop_n30_s1_moment | 146, holygpu8a16601 | 145, holygpu8a18103 | 1.00 | identical (6 |
| S6 | randpop_n35_s1_sos | 129, holygpu8a18103 | 129, holygpu8a18103 | 1.00 | identical (6 |
| S6 | randpop_n25_s1_scaled_sos | 5.1, holygpu8a16603 | 5.1, holygpu8a18103 | 1.00 | identical (4 |
| S4 | randpop_n25_s1_sos | 8.6, holygpu8a16601 | 8.6, holygpu8a18103 | 1.00 | identical (5 |
| S6 | randpop_n25_s1_scaled_moment | 5.8, holygpu8a16603 | 5.8, holygpu8a18103 | 1.00 | identical (4 |
| S8 | randpop_n25_s1_scaled_sos | 5.5, holygpu8a16601 | 5.5, holygpu8a18103 | 1.00 | identical (5 |
