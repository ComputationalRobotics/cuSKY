### T1. Instances meeting each threshold: the official DIMACS check (node3) and the sum normalization (BRISK's), Z := C − A*(y)

| problem | TS | instances | solver status (OPTIMAL / REDUCED / NUM. DIFF.) | median time (s) | official ≤1e-8 / ≤1e-6 / ≤1e-4 | sum ≤1e-8 / ≤1e-6 / ≤1e-4 |
|---|---|---|---|---|---|---|
| PushBox | MF | 10 | 9 / 1 / 0 | 3.2 | 5 / 10 / 10 | 9 / 10 / 10 |
| PushBox | MAX | 10 | 0 / 10 / 0 | 6.8 | 0 / 10 / 10 | 0 / 10 / 10 |
| PushBox | NON | 10 | 0 / 10 / 0 | 12.1 | 0 / 10 / 10 | 0 / 10 / 10 |
| PushT | MF | 10 | 9 / 1 / 0 | 5.8 | 9 / 10 / 10 | 9 / 10 / 10 |
| PushT | MAX | 10 | 0 / 2 / 8 | 24.1 | 0 / 2 / 8 | 0 / 2 / 8 |
| PushT | NON | 10 | 1 / 4 / 5 | 51.0 | 1 / 5 / 10 | 1 / 5 / 10 |
| **all** | | **60** | 19 / 28 / 13 | | **15 / 47 / 58** | **19 / 47 / 58** |

### T2. Per instance: max |DIMACS| (the largest error in brackets), official and sum; γ = x(1) = −c'x, the SOS bound on the scaled objective

| instance | status | time (s) | γ | official max (err) | level | sum max (err) | level |
|---|---|---|---|---|---|---|---|
| PushBox_inst01 MF | OPTIMAL | 3.2 | 0.153579 | 2.3e-09 (err5) | ≤1e-08 | 2.3e-09 (err5) | ≤1e-08 |
| PushBox_inst02 MF | REDUCED | 3.3 | 0.202913 | 3.2e-08 (err5) | ≤1e-06 | 3.2e-08 (err5) | ≤1e-06 |
| PushBox_inst03 MF | OPTIMAL | 3.3 | 0.220930 | 7.4e-10 (err2) | ≤1e-08 | 1.5e-10 (err2) | ≤1e-08 |
| PushBox_inst04 MF | OPTIMAL | 3.2 | 0.215972 | 2.6e-08 (err2) | ≤1e-06 | 5.5e-09 (err2) | ≤1e-08 |
| PushBox_inst05 MF | OPTIMAL | 3.2 | 0.096257 | 3.0e-08 (err2) | ≤1e-06 | 6.3e-09 (err2) | ≤1e-08 |
| PushBox_inst06 MF | OPTIMAL | 3.3 | 0.181762 | 2.6e-09 (err2) | ≤1e-08 | 5.4e-10 (err2) | ≤1e-08 |
| PushBox_inst07 MF | OPTIMAL | 3.2 | 0.132140 | 2.7e-09 (err2) | ≤1e-08 | 5.7e-10 (err2) | ≤1e-08 |
| PushBox_inst08 MF | OPTIMAL | 3.2 | 0.074801 | 1.1e-10 (err2) | ≤1e-08 | 2.3e-11 (err5) | ≤1e-08 |
| PushBox_inst09 MF | OPTIMAL | 3.2 | 0.229150 | 2.3e-08 (err2) | ≤1e-06 | 4.9e-09 (err2) | ≤1e-08 |
| PushBox_inst10 MF | OPTIMAL | 3.2 | 0.216928 | 2.8e-08 (err2) | ≤1e-06 | 5.9e-09 (err2) | ≤1e-08 |
| PushBox_inst01 MAX | REDUCED | 6.6 | 0.304972 | 4.4e-08 (err6) | ≤1e-06 | 4.4e-08 (err6) | ≤1e-06 |
| PushBox_inst02 MAX | REDUCED | 6.8 | 0.528151 | 2.9e-08 (err2) | ≤1e-06 | 2.2e-08 (err5) | ≤1e-06 |
| PushBox_inst03 MAX | REDUCED | 6.8 | 0.464009 | 3.9e-08 (err5) | ≤1e-06 | 3.9e-08 (err5) | ≤1e-06 |
| PushBox_inst04 MAX | REDUCED | 6.9 | 0.561208 | 4.8e-08 (err2) | ≤1e-06 | 1.0e-08 (err2) | ≤1e-06 |
| PushBox_inst05 MAX | REDUCED | 6.8 | 0.106362 | 2.9e-08 (err5) | ≤1e-06 | 2.9e-08 (err5) | ≤1e-06 |
| PushBox_inst06 MAX | REDUCED | 6.8 | 0.486290 | 3.5e-08 (err6) | ≤1e-06 | 3.5e-08 (err6) | ≤1e-06 |
| PushBox_inst07 MAX | REDUCED | 6.6 | 0.198037 | 4.9e-08 (err6) | ≤1e-06 | 4.9e-08 (err6) | ≤1e-06 |
| PushBox_inst08 MAX | REDUCED | 6.7 | 0.090318 | 4.4e-07 (err2) | ≤1e-06 | 9.1e-08 (err2) | ≤1e-06 |
| PushBox_inst09 MAX | REDUCED | 6.7 | 0.671837 | 2.4e-08 (err6) | ≤1e-06 | 2.4e-08 (err6) | ≤1e-06 |
| PushBox_inst10 MAX | REDUCED | 6.8 | 0.672380 | 2.6e-08 (err6) | ≤1e-06 | 2.6e-08 (err6) | ≤1e-06 |
| PushBox_inst01 NON | REDUCED | 13.2 | 0.307260 | 2.3e-07 (err2) | ≤1e-06 | 4.8e-08 (err2) | ≤1e-06 |
| PushBox_inst02 NON | REDUCED | 11.0 | 0.528153 | 1.0e-07 (err2) | ≤1e-06 | 2.1e-08 (err2) | ≤1e-06 |
| PushBox_inst03 NON | REDUCED | 13.5 | 0.464396 | 1.1e-07 (err2) | ≤1e-06 | 2.2e-08 (err2) | ≤1e-06 |
| PushBox_inst04 NON | REDUCED | 12.2 | 0.564853 | 3.0e-07 (err2) | ≤1e-06 | 6.4e-08 (err2) | ≤1e-06 |
| PushBox_inst05 NON | REDUCED | 6.1 | 0.106392 | 4.9e-08 (err5) | ≤1e-06 | 4.9e-08 (err5) | ≤1e-06 |
| PushBox_inst06 NON | REDUCED | 6.0 | 0.486518 | 7.6e-08 (err6) | ≤1e-06 | 7.6e-08 (err6) | ≤1e-06 |
| PushBox_inst07 NON | REDUCED | 12.1 | 0.198076 | 3.0e-07 (err2) | ≤1e-06 | 6.3e-08 (err2) | ≤1e-06 |
| PushBox_inst08 NON | REDUCED | 12.0 | 0.090358 | 1.1e-07 (err2) | ≤1e-06 | 2.3e-08 (err2) | ≤1e-06 |
| PushBox_inst09 NON | REDUCED | 12.6 | 0.673361 | 4.1e-07 (err2) | ≤1e-06 | 8.6e-08 (err2) | ≤1e-06 |
| PushBox_inst10 NON | REDUCED | 12.1 | 0.673620 | 8.7e-08 (err2) | ≤1e-06 | 1.8e-08 (err2) | ≤1e-06 |
| PushT_inst01 MF | OPTIMAL | 5.7 | 0.140860 | 5.4e-09 (err6) | ≤1e-08 | 5.4e-09 (err6) | ≤1e-08 |
| PushT_inst02 MF | OPTIMAL | 5.9 | 0.183682 | 1.5e-09 (err6) | ≤1e-08 | 1.5e-09 (err6) | ≤1e-08 |
| PushT_inst03 MF | OPTIMAL | 5.8 | 0.195259 | 8.1e-09 (err6) | ≤1e-08 | 8.1e-09 (err6) | ≤1e-08 |
| PushT_inst04 MF | OPTIMAL | 5.8 | 0.190750 | 6.4e-09 (err6) | ≤1e-08 | 6.4e-09 (err6) | ≤1e-08 |
| PushT_inst05 MF | OPTIMAL | 5.7 | 0.078780 | 6.6e-09 (err6) | ≤1e-08 | 6.6e-09 (err6) | ≤1e-08 |
| PushT_inst06 MF | OPTIMAL | 5.8 | 0.170075 | 3.1e-09 (err6) | ≤1e-08 | 3.1e-09 (err6) | ≤1e-08 |
| PushT_inst07 MF | REDUCED | 15.0 | 0.112601 | 4.4e-07 (err1) | ≤1e-06 | 3.5e-07 (err5) | ≤1e-06 |
| PushT_inst08 MF | OPTIMAL | 5.7 | 0.051814 | 2.7e-09 (err6) | ≤1e-08 | 2.7e-09 (err6) | ≤1e-08 |
| PushT_inst09 MF | OPTIMAL | 5.8 | 0.203837 | 6.6e-09 (err6) | ≤1e-08 | 6.6e-09 (err6) | ≤1e-08 |
| PushT_inst10 MF | OPTIMAL | 5.7 | 0.198037 | 5.1e-09 (err6) | ≤1e-08 | 5.1e-09 (err6) | ≤1e-08 |
| PushT_inst01 MAX | REDUCED | 25.4 | 0.471772 | 5.3e-07 (err5) | ≤1e-06 | 5.3e-07 (err5) | ≤1e-06 |
| PushT_inst02 MAX | NUM. DIFF. | 22.6 | 0.766974 | 2.6e-06 (err5) | ≤1e-04 | 2.6e-06 (err5) | ≤1e-04 |
| PushT_inst03 MAX | NUM. DIFF. | 25.0 | 0.676368 | 1.1e-06 (err6) | ≤1e-04 | 1.1e-06 (err6) | ≤1e-04 |
| PushT_inst04 MAX | NUM. DIFF. | 23.3 | 0.780298 | 8.2e-06 (err6) | ≤1e-04 | 8.2e-06 (err6) | ≤1e-04 |
| PushT_inst05 MAX | NUM. DIFF. | 22.5 | 0.095352 | 9.9e-06 (err5) | ≤1e-04 | 9.9e-06 (err5) | ≤1e-04 |
| PushT_inst06 MAX | NUM. DIFF. | 21.2 | 0.711381 | 2.0e-06 (err6) | ≤1e-04 | 2.0e-06 (err6) | ≤1e-04 |
| PushT_inst07 MAX | NUM. DIFF. | 40.6 | 0.302957 | 5.0e-01 (err1) | >1e-4 | 1.0e-01 (err1) | >1e-4 |
| PushT_inst08 MAX | REDUCED | 25.0 | 0.061977 | 5.4e-07 (err6) | ≤1e-06 | 5.4e-07 (err6) | ≤1e-06 |
| PushT_inst09 MAX | NUM. DIFF. | 41.5 | 0.886710 | 1.3e-02 (err1) | >1e-4 | 2.7e-03 (err1) | >1e-4 |
| PushT_inst10 MAX | NUM. DIFF. | 22.2 | 0.891177 | 2.0e-06 (err6) | ≤1e-04 | 2.0e-06 (err6) | ≤1e-04 |
| PushT_inst01 NON | REDUCED | 47.0 | 0.594186 | 9.1e-07 (err5) | ≤1e-06 | 9.1e-07 (err5) | ≤1e-06 |
| PushT_inst02 NON | NUM. DIFF. | 52.7 | 1.221719 | 1.8e-06 (err5) | ≤1e-04 | 1.8e-06 (err5) | ≤1e-04 |
| PushT_inst03 NON | NUM. DIFF. | 116.9 | 0.877592 | 1.6e-06 (err5) | ≤1e-04 | 1.6e-06 (err5) | ≤1e-04 |
| PushT_inst04 NON | NUM. DIFF. | 49.7 | 1.160752 | 1.6e-06 (err6) | ≤1e-04 | 1.6e-06 (err6) | ≤1e-04 |
| PushT_inst05 NON | REDUCED | 45.2 | 0.102072 | 6.7e-07 (err6) | ≤1e-06 | 6.7e-07 (err6) | ≤1e-06 |
| PushT_inst06 NON | REDUCED | 64.7 | 0.998748 | 1.1e-08 (err5) | ≤1e-06 | 1.1e-08 (err5) | ≤1e-06 |
| PushT_inst07 NON | NUM. DIFF. | 107.9 | 0.321901 | 1.9e-05 (err1) | ≤1e-04 | 5.9e-06 (err5) | ≤1e-04 |
| PushT_inst08 NON | OPTIMAL | 42.7 | 0.065260 | 3.6e-10 (err1) | ≤1e-08 | 3.3e-10 (err5) | ≤1e-08 |
| PushT_inst09 NON | NUM. DIFF. | 44.7 | 1.518614 | 3.2e-06 (err5) | ≤1e-04 | 3.2e-06 (err5) | ≤1e-04 |
| PushT_inst10 NON | REDUCED | 52.2 | 1.606928 | 1.5e-08 (err5) | ≤1e-06 | 1.5e-08 (err5) | ≤1e-06 |

### T3. Per instance: the six errors, official (node3) normalization; err1 and err2 also with the sum normalization (err3–err6 are the same in both here: C = −e₁, so max|C| = Σ|C| = 1)

| instance | err1 off / sum | err2 off / sum | err3 | err4 | err5 | err6 |
|---|---|---|---|---|---|---|
| PushBox_inst01 MF | 2.1e-13 / 4.4e-14 | 1.3e-09 / 2.8e-10 | 0.0e+00 | 4.4e-11 | 2.3e-09 | 2.3e-09 |
| PushBox_inst02 MF | 5.0e-14 / 1.1e-14 | 1.6e-08 / 3.4e-09 | 0.0e+00 | 7.3e-10 | 3.2e-08 | 3.2e-08 |
| PushBox_inst03 MF | 7.1e-13 / 1.5e-13 | 7.4e-10 / 1.5e-10 | 0.0e+00 | 2.0e-12 | 7.4e-11 | 7.5e-11 |
| PushBox_inst04 MF | 4.8e-13 / 1.0e-13 | 2.6e-08 / 5.5e-09 | 0.0e+00 | 4.3e-11 | 1.0e-09 | 1.0e-09 |
| PushBox_inst05 MF | 3.1e-13 / 6.4e-14 | 3.0e-08 / 6.3e-09 | 0.0e+00 | 3.6e-12 | -1.5e-10 | -1.5e-10 |
| PushBox_inst06 MF | 5.0e-13 / 1.1e-13 | 2.6e-09 / 5.4e-10 | 0.0e+00 | 9.3e-12 | 5.2e-10 | 5.2e-10 |
| PushBox_inst07 MF | 1.2e-12 / 2.5e-13 | 2.7e-09 / 5.7e-10 | 0.0e+00 | 2.1e-12 | 8.4e-11 | 8.6e-11 |
| PushBox_inst08 MF | 1.6e-12 / 3.3e-13 | 1.1e-10 / 2.3e-11 | 0.0e+00 | 4.4e-13 | 2.3e-11 | 2.0e-11 |
| PushBox_inst09 MF | 6.0e-13 / 1.3e-13 | 2.3e-08 / 4.9e-09 | 0.0e+00 | 7.8e-12 | 1.9e-10 | 1.9e-10 |
| PushBox_inst10 MF | 6.2e-13 / 1.3e-13 | 2.8e-08 / 5.9e-09 | 0.0e+00 | 5.6e-11 | 1.1e-09 | 1.1e-09 |
| PushBox_inst01 MAX | 5.7e-13 / 1.2e-13 | 2.5e-08 / 5.2e-09 | 0.0e+00 | 1.1e-09 | 4.4e-08 | 4.4e-08 |
| PushBox_inst02 MAX | 5.2e-14 / 1.1e-14 | 2.9e-08 / 6.0e-09 | 0.0e+00 | 7.0e-10 | 2.2e-08 | 2.2e-08 |
| PushBox_inst03 MAX | 1.7e-13 / 3.6e-14 | 1.9e-08 / 4.0e-09 | 0.0e+00 | 9.1e-10 | 3.9e-08 | 3.9e-08 |
| PushBox_inst04 MAX | 4.2e-14 / 8.7e-15 | 4.8e-08 / 1.0e-08 | 0.0e+00 | 4.8e-10 | 9.6e-09 | 9.6e-09 |
| PushBox_inst05 MAX | 1.0e-13 / 2.2e-14 | 1.7e-08 / 3.6e-09 | 0.0e+00 | 4.9e-10 | 2.9e-08 | 2.9e-08 |
| PushBox_inst06 MAX | 2.3e-13 / 4.9e-14 | 1.8e-08 / 3.7e-09 | 0.0e+00 | 5.6e-10 | 3.5e-08 | 3.5e-08 |
| PushBox_inst07 MAX | 1.4e-13 / 2.9e-14 | 4.0e-08 / 8.4e-09 | 0.0e+00 | 8.9e-10 | 4.9e-08 | 4.9e-08 |
| PushBox_inst08 MAX | 3.8e-14 / 8.0e-15 | 4.4e-07 / 9.1e-08 | 0.0e+00 | 5.8e-10 | 2.4e-08 | 2.4e-08 |
| PushBox_inst09 MAX | 1.9e-13 / 4.0e-14 | 1.8e-08 / 3.8e-09 | 0.0e+00 | 1.2e-09 | 2.4e-08 | 2.4e-08 |
| PushBox_inst10 MAX | 8.3e-14 / 1.7e-14 | 1.5e-08 / 3.1e-09 | 0.0e+00 | 9.9e-10 | 2.6e-08 | 2.6e-08 |
| PushBox_inst01 NON | 1.9e-13 / 3.9e-14 | 2.3e-07 / 4.8e-08 | 0.0e+00 | 2.3e-11 | 1.1e-10 | 1.1e-10 |
| PushBox_inst02 NON | 1.9e-13 / 4.0e-14 | 1.0e-07 / 2.1e-08 | 0.0e+00 | 5.5e-11 | 1.3e-09 | 1.3e-09 |
| PushBox_inst03 NON | 6.5e-13 / 1.4e-13 | 1.1e-07 / 2.2e-08 | 0.0e+00 | 3.9e-11 | 1.6e-09 | 1.6e-09 |
| PushBox_inst04 NON | 2.4e-12 / 5.1e-13 | 3.0e-07 / 6.4e-08 | 0.0e+00 | 1.0e-10 | 3.5e-09 | 3.5e-09 |
| PushBox_inst05 NON | 4.3e-14 / 9.1e-15 | 1.4e-08 / 2.9e-09 | 0.0e+00 | 1.1e-09 | 4.9e-08 | 4.9e-08 |
| PushBox_inst06 NON | 3.0e-13 / 6.3e-14 | 3.9e-08 / 8.2e-09 | 0.0e+00 | 3.0e-09 | 7.6e-08 | 7.6e-08 |
| PushBox_inst07 NON | 1.7e-13 / 3.5e-14 | 3.0e-07 / 6.3e-08 | 0.0e+00 | 1.3e-11 | 1.8e-09 | 1.8e-09 |
| PushBox_inst08 NON | 2.8e-13 / 5.9e-14 | 1.1e-07 / 2.3e-08 | 0.0e+00 | 2.0e-11 | -1.4e-10 | -1.4e-10 |
| PushBox_inst09 NON | 3.6e-13 / 7.5e-14 | 4.1e-07 / 8.6e-08 | 0.0e+00 | 5.5e-11 | 2.4e-08 | 2.4e-08 |
| PushBox_inst10 NON | 1.2e-12 / 2.5e-13 | 8.7e-08 / 1.8e-08 | 0.0e+00 | 8.6e-11 | 6.2e-09 | 6.2e-09 |
| PushT_inst01 MF | 1.9e-10 / 3.9e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 2.7e-11 | 4.6e-09 | 5.4e-09 |
| PushT_inst02 MF | 1.5e-10 / 3.0e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 8.5e-12 | 1.3e-09 | 1.5e-09 |
| PushT_inst03 MF | 3.2e-10 / 6.4e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 4.6e-11 | 7.0e-09 | 8.1e-09 |
| PushT_inst04 MF | 4.9e-10 / 9.9e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 3.6e-11 | 5.2e-09 | 6.4e-09 |
| PushT_inst05 MF | 2.1e-10 / 4.2e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 3.1e-11 | 5.7e-09 | 6.6e-09 |
| PushT_inst06 MF | 1.1e-10 / 2.3e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 1.6e-11 | 2.7e-09 | 3.1e-09 |
| PushT_inst07 MF | 4.4e-07 / 8.8e-08 | 1.7e-07 / 3.3e-08 | 0.0e+00 | 5.5e-09 | 3.5e-07 | 2.4e-08 |
| PushT_inst08 MF | 8.5e-11 / 1.7e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 1.2e-11 | 2.4e-09 | 2.7e-09 |
| PushT_inst09 MF | 5.5e-10 / 1.1e-10 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 3.8e-11 | 5.2e-09 | 6.6e-09 |
| PushT_inst10 MF | 2.0e-10 / 4.1e-11 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 2.9e-11 | 4.4e-09 | 5.1e-09 |
| PushT_inst01 MAX | 4.7e-11 / 9.4e-12 | 2.9e-09 / 5.8e-10 | 0.0e+00 | 5.3e-09 | 5.3e-07 | 5.3e-07 |
| PushT_inst02 MAX | 1.8e-07 / 3.6e-08 | 1.4e-08 / 2.9e-09 | 0.0e+00 | 1.9e-08 | 2.6e-06 | 2.6e-06 |
| PushT_inst03 MAX | 2.1e-08 / 4.2e-09 | 3.7e-10 / 7.5e-11 | 0.0e+00 | 2.5e-08 | 1.1e-06 | 1.1e-06 |
| PushT_inst04 MAX | 3.9e-10 / 7.9e-11 | 3.1e-09 / 6.2e-10 | 0.0e+00 | 2.0e-07 | 8.2e-06 | 8.2e-06 |
| PushT_inst05 MAX | 8.4e-11 / 1.7e-11 | 4.3e-08 / 8.6e-09 | 0.0e+00 | 7.6e-08 | 9.9e-06 | 9.9e-06 |
| PushT_inst06 MAX | 3.9e-09 / 7.8e-10 | 7.1e-10 / 1.4e-10 | 0.0e+00 | 4.4e-08 | 2.0e-06 | 2.0e-06 |
| PushT_inst07 MAX | 5.0e-01 / 1.0e-01 | 3.2e-10 / 6.4e-11 | 0.0e+00 | 2.1e-08 | 1.3e-06 | 1.3e-06 |
| PushT_inst08 MAX | 7.0e-08 / 1.4e-08 | 5.0e-09 / 1.0e-09 | 0.0e+00 | 4.2e-09 | 5.4e-07 | 5.4e-07 |
| PushT_inst09 MAX | 1.3e-02 / 2.7e-03 | 3.3e-10 / 6.6e-11 | 0.0e+00 | 2.4e-08 | 9.2e-07 | 9.2e-07 |
| PushT_inst10 MAX | 3.4e-08 / 6.8e-09 | 2.0e-09 / 4.1e-10 | 0.0e+00 | 5.1e-08 | 2.0e-06 | 2.0e-06 |
| PushT_inst01 NON | 2.9e-07 / 5.8e-08 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 2.7e-11 | -9.1e-07 | -8.8e-07 |
| PushT_inst02 NON | 1.1e-11 / 2.3e-12 | 7.5e-08 / 1.5e-08 | 0.0e+00 | 5.3e-11 | -1.8e-06 | -1.8e-06 |
| PushT_inst03 NON | 1.8e-12 / 3.5e-13 | 3.6e-07 / 7.2e-08 | 0.0e+00 | 2.3e-11 | 1.6e-06 | 1.6e-06 |
| PushT_inst04 NON | 1.6e-10 / 3.3e-11 | 1.5e-08 / 2.9e-09 | 0.0e+00 | 2.3e-11 | -1.6e-06 | -1.6e-06 |
| PushT_inst05 NON | 3.6e-07 / 7.2e-08 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 2.0e-11 | -6.7e-07 | -6.7e-07 |
| PushT_inst06 NON | 5.1e-12 / 1.0e-12 | 1.6e-12 / 3.3e-13 | 0.0e+00 | 4.1e-11 | 1.1e-08 | 1.1e-08 |
| PushT_inst07 NON | 1.9e-05 / 3.8e-06 | 0.0e+00 / 0.0e+00 | 0.0e+00 | 3.9e-11 | -5.9e-06 | -1.5e-06 |
| PushT_inst08 NON | 3.6e-10 / 7.2e-11 | 9.3e-13 / 1.9e-13 | 0.0e+00 | 1.3e-10 | -3.3e-10 | -2.9e-10 |
| PushT_inst09 NON | 1.9e-10 / 3.8e-11 | 2.1e-07 / 4.3e-08 | 0.0e+00 | 3.0e-10 | -3.2e-06 | -3.2e-06 |
| PushT_inst10 NON | 1.8e-11 / 3.7e-12 | 2.3e-09 / 4.7e-10 | 0.0e+00 | 1.6e-10 | 1.5e-08 | 1.5e-08 |

### T4. The bound against Mosek (the dataset's validation.json: SPOT's own Mosek 11.1 solves)

| instance | Mosek status | Mosek γ | cuSKY γ (−c'x) | cuSKY −b'y | difference (cuSKY − Mosek) |
|---|---|---|---|---|---|
| PushBox_inst01 MF | optimal | 0.153578 | 0.153579 | 0.153579 | +1.3e-06 |
| PushBox_inst01 MAX | optimal | 0.304953 | 0.304972 | 0.304972 | +1.9e-05 |
| PushBox_inst07 MAX | optimal | 0.198022 | 0.198037 | 0.198037 | +1.5e-05 |
| PushBox_inst01 NON | optimal | 0.307263 | 0.307260 | 0.307260 | -2.9e-06 |
| PushT_inst01 MF | optimal | 0.140868 | 0.140860 | 0.140860 | -8.2e-06 |
| PushT_inst01 MAX | optimal | 0.471776 | 0.471772 | 0.471773 | -4.8e-06 |
| PushT_inst01 NON | optimal | 0.594172 | 0.594186 | 0.594184 | +1.3e-05 |

### T5. The free variables' convention: official max |DIMACS| with z_f := 0 (the residual c_f − A_f'y in err3, err4 and err6 over the PSD blocks only)

| | ≤1e-8 | ≤1e-6 | ≤1e-4 |
|---|---|---|---|
| Z := C − A*(y) on every variable (primary) | 15 | 47 | 58 |
| z_f := 0 | 13 | 34 | 58 |

Instances whose level differs between the two conventions: 15: PushBox_inst01 MF (≤1e-08 → ≤1e-06, err6 2.3e-09 → 1.4e-07), PushBox_inst02 MF (≤1e-06 → ≤1e-04, err6 3.2e-08 → 2.1e-06), PushBox_inst06 MF (≤1e-08 → ≤1e-06, err6 5.2e-10 → 2.8e-08), PushBox_inst01 MAX (≤1e-06 → ≤1e-04, err6 4.4e-08 → 2.1e-06), PushBox_inst03 MAX (≤1e-06 → ≤1e-04, err6 3.9e-08 → 1.5e-06), PushBox_inst05 MAX (≤1e-06 → ≤1e-04, err6 2.9e-08 → 1.2e-06), PushBox_inst06 MAX (≤1e-06 → ≤1e-04, err6 3.5e-08 → 1.0e-06), PushBox_inst07 MAX (≤1e-06 → ≤1e-04, err6 4.9e-08 → 1.9e-06), PushBox_inst08 MAX (≤1e-06 → ≤1e-04, err6 2.4e-08 → 1.2e-06), PushBox_inst09 MAX (≤1e-06 → ≤1e-04, err6 2.4e-08 → 1.7e-06), PushBox_inst10 MAX (≤1e-06 → ≤1e-04, err6 2.6e-08 → 1.5e-06), PushBox_inst04 NON (≤1e-06 → ≤1e-04, err6 3.5e-09 → 2.9e-06), PushBox_inst05 NON (≤1e-06 → ≤1e-04, err6 4.9e-08 → 2.4e-06), PushBox_inst06 NON (≤1e-06 → ≤1e-04, err6 7.6e-08 → 4.6e-06), PushT_inst07 MF (≤1e-06 → ≤1e-04, err6 2.4e-08 → 3.3e-06)

### T6-PushBox. max |DIMACS|, official / sum, per instance and TS mode (solver status: O optimal, R reduced accuracy, N numerical difficulties)

| instance | MF | MAX | NON |
|---|---|---|---|
| 01 | 2.3e-09 / 2.3e-09 (O) | 4.4e-08 / 4.4e-08 (R) | 2.3e-07 / 4.8e-08 (R) |
| 02 | 3.2e-08 / 3.2e-08 (R) | 2.9e-08 / 2.2e-08 (R) | 1.0e-07 / 2.1e-08 (R) |
| 03 | 7.4e-10 / 1.5e-10 (O) | 3.9e-08 / 3.9e-08 (R) | 1.1e-07 / 2.2e-08 (R) |
| 04 | 2.6e-08 / 5.5e-09 (O) | 4.8e-08 / 1.0e-08 (R) | 3.0e-07 / 6.4e-08 (R) |
| 05 | 3.0e-08 / 6.3e-09 (O) | 2.9e-08 / 2.9e-08 (R) | 4.9e-08 / 4.9e-08 (R) |
| 06 | 2.6e-09 / 5.4e-10 (O) | 3.5e-08 / 3.5e-08 (R) | 7.6e-08 / 7.6e-08 (R) |
| 07 | 2.7e-09 / 5.7e-10 (O) | 4.9e-08 / 4.9e-08 (R) | 3.0e-07 / 6.3e-08 (R) |
| 08 | 1.1e-10 / 2.3e-11 (O) | 4.4e-07 / 9.1e-08 (R) | 1.1e-07 / 2.3e-08 (R) |
| 09 | 2.3e-08 / 4.9e-09 (O) | 2.4e-08 / 2.4e-08 (R) | 4.1e-07 / 8.6e-08 (R) |
| 10 | 2.8e-08 / 5.9e-09 (O) | 2.6e-08 / 2.6e-08 (R) | 8.7e-08 / 1.8e-08 (R) |

### T6-PushT. max |DIMACS|, official / sum, per instance and TS mode (solver status: O optimal, R reduced accuracy, N numerical difficulties)

| instance | MF | MAX | NON |
|---|---|---|---|
| 01 | 5.4e-09 / 5.4e-09 (O) | 5.3e-07 / 5.3e-07 (R) | 9.1e-07 / 9.1e-07 (R) |
| 02 | 1.5e-09 / 1.5e-09 (O) | 2.6e-06 / 2.6e-06 (N) | 1.8e-06 / 1.8e-06 (N) |
| 03 | 8.1e-09 / 8.1e-09 (O) | 1.1e-06 / 1.1e-06 (N) | 1.6e-06 / 1.6e-06 (N) |
| 04 | 6.4e-09 / 6.4e-09 (O) | 8.2e-06 / 8.2e-06 (N) | 1.6e-06 / 1.6e-06 (N) |
| 05 | 6.6e-09 / 6.6e-09 (O) | 9.9e-06 / 9.9e-06 (N) | 6.7e-07 / 6.7e-07 (R) |
| 06 | 3.1e-09 / 3.1e-09 (O) | 2.0e-06 / 2.0e-06 (N) | 1.1e-08 / 1.1e-08 (R) |
| 07 | 4.4e-07 / 3.5e-07 (R) | 5.0e-01 / 1.0e-01 (N) | 1.9e-05 / 5.9e-06 (N) |
| 08 | 2.7e-09 / 2.7e-09 (O) | 5.4e-07 / 5.4e-07 (R) | 3.6e-10 / 3.3e-10 (O) |
| 09 | 6.6e-09 / 6.6e-09 (O) | 1.3e-02 / 2.7e-03 (N) | 3.2e-06 / 3.2e-06 (N) |
| 10 | 5.1e-09 / 5.1e-09 (O) | 2.0e-06 / 2.0e-06 (N) | 1.5e-08 / 1.5e-08 (R) |

OPTIMAL (solver) 19; sum-normalized max ≤ 1e-8 19; the same instances: True.
