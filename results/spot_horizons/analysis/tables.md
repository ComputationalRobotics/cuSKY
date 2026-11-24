### PushT: wall time t (s) and maximum error ε_max; †: ε_max > 10⁻⁶

| N | cuSKY t | cuSKY ε_max (official) | cuSKY ε_max (sum) | cuSKY status | MIST t | MIST ε_max | MOSEK t | MOSEK ε_max | BRISK t | BRISK ε_max |
|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|
| 5 | 26.9 | 2.0 × 10⁻¹⁰ | 2.0 × 10⁻¹⁰ | OPTIMAL | 1.7 | 4.9 × 10⁻⁷ | 2.3 | 2.2 × 10⁻⁶† | 1.5 | 6.9 × 10⁻⁷ |
| 10 | 131.9 | 6.8 × 10⁻⁶† | 1.1 × 10⁻⁶† | NUM. DIFF. | 4.9 | 7.2 × 10⁻⁷ | 3.9 | 2.5 × 10⁻⁶† | 3.0 | 3.3 × 10⁻⁷ |
| 20 | 340.0 | 1.3 × 10⁻⁴† | 2.5 × 10⁻⁵† | NUM. DIFF. | 5.5 | 1.7 × 10⁻⁷ | 7.2 | 3.1 × 10⁻⁶† | 6.4 | 7.9 × 10⁻⁷ |
| 50 | 7.6 | – | – | DIRECT-ONLY FAILURE (the | 7.4 | 9.7 × 10⁻⁸ | 16.2 | 8.5 × 10⁻⁵† | 24.3 | 3.6 × 10⁻⁷ |
| 80 | 15.0 | – | – | DIRECT-ONLY FAILURE (the | 9.0 | 8.1 × 10⁻⁷ | 67.0 | 2.3 × 10⁻⁵† | 50.4 | 6.6 × 10⁻⁷ |

### PushBox: wall time t (s) and maximum error ε_max; †: ε_max > 10⁻⁶

| N | cuSKY t | cuSKY ε_max (official) | cuSKY ε_max (sum) | cuSKY status | MIST t | MIST ε_max | MOSEK t | MOSEK ε_max | BRISK t | BRISK ε_max |
|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|
| 20 | 10.5 | 8.3 × 10⁻⁸ | 1.0 × 10⁻⁸ | REDUCED | 5.1 | 2.4 × 10⁻⁷ | 13.9 | 3.1 × 10⁻⁶† | 11.3 | 12.3† |
| 50 | 25.4 | 4.3 × 10⁻⁷ | 5.0 × 10⁻⁸ | REDUCED | 6.8 | 4.9 × 10⁻⁷ | 24.2 | 2.9 × 10⁻⁶† | 15.3 | 1.0† |
| 100 | 55.8 | 3.0 × 10⁻⁷ | 3.4 × 10⁻⁸ | REDUCED | 8.4 | 3.0 × 10⁻⁷ | 49.3 | 1.1 × 10⁻⁵† | 39.6 | 1.0† |
| 200 | 121.4 | 2.4 × 10⁻⁷ | 2.7 × 10⁻⁸ | REDUCED | 13.2 | 6.8 × 10⁻⁷ | 109.8 | 2.6 × 10⁻⁵† | 115.8 | 6.5† |
| 300 | 36.9 | – | – | DIRECT-ONLY FAILURE (the | 19.0 | 9.5 × 10⁻⁷ | 210.2 | 2.4 × 10⁻⁵† | 193.0 | 7.1† |

### Detail: cuSKY per problem

| problem | m | status | wall (s) | BRISK total (s) | GPU peak (MiB) | SOS bound −c'x | official max (err) | sum max (err) | official, z_f := 0 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| PushT_N005 | 18765 | OPTIMAL | 26.93 | 26.295 | 0 | 6.45961369 | 2.0 × 10⁻¹⁰ (err6) | 2.0 × 10⁻¹⁰ (err6) | 1.1 × 10⁻⁹ |
| PushT_N010 | 43376 | NUMERICAL DIFFICULTIES (max rel error 1.1e-06, within 100x the 1e-06 reduced-accuracy level) | 131.86 | 130.872 | 0 | 6.10677581 | 6.8 × 10⁻⁶† (err2) | 1.1 × 10⁻⁶† (err6) | 6.8 × 10⁻⁶† |
| PushT_N020 | 91081 | NUMERICAL DIFFICULTIES (max rel error 2.5e-05, within 100x the 1e-06 reduced-accuracy level) | 340.044 | 338.394 | 0 | 6.12638131 | 1.3 × 10⁻⁴† (err1) | 2.5 × 10⁻⁵† (err5) | 1.3 × 10⁻⁴† |
| PushT_N050 | 234196 | DIRECT-ONLY FAILURE (the dense Schur complement (m = 234196, 438.8 GB) exceeds half the memory limit (214.7 GB) and neither the sparse nor the envelope factorization takes it; BRISK would restart with the first-order engine) | 7.567 | None | 0 | – | – (–) | – (–) | – |
| PushT_N080 | 377311 | DIRECT-ONLY FAILURE (the dense Schur complement (m = 377311, 1138.9 GB) exceeds half the memory limit (214.7 GB) and neither the sparse nor the envelope factorization takes it; BRISK would restart with the first-order engine) | 15.004 | None | 0 | – | – (–) | – (–) | – |
| PushBox_N020 | 27481 | SOLVED TO REDUCED ACCURACY (max rel error 1.0e-08) | 10.532 | 9.648 | 0 | 11.98547795 | 8.3 × 10⁻⁸ (err2) | 1.0 × 10⁻⁸ (err2) | 9.7 × 10⁻⁷ |
| PushBox_N050 | 69031 | SOLVED TO REDUCED ACCURACY (max rel error 5.0e-08) | 25.396 | 24.231 | 0 | 11.98501539 | 4.3 × 10⁻⁷ (err2) | 5.0 × 10⁻⁸ (err2) | 1.1 × 10⁻⁶† |
| PushBox_N100 | 138281 | SOLVED TO REDUCED ACCURACY (max rel error 3.4e-08) | 55.763 | 53.627 | 0 | 11.98502518 | 3.0 × 10⁻⁷ (err2) | 3.4 × 10⁻⁸ (err2) | 8.8 × 10⁻⁷ |
| PushBox_N200 | 276781 | SOLVED TO REDUCED ACCURACY (max rel error 2.7e-08) | 121.445 | 117.476 | 0 | 11.98505031 | 2.4 × 10⁻⁷ (err2) | 2.7 × 10⁻⁸ (err2) | 7.6 × 10⁻⁷ |
| PushBox_N300 | 415281 | DIRECT-ONLY FAILURE (the dense Schur complement (m = 415281, 1379.7 GB) exceeds half the memory limit (214.7 GB) and neither the sparse nor the envelope factorization takes it; BRISK would restart with the first-order engine) | 36.924 | None | 0 | – | – (–) | – (–) | – |
