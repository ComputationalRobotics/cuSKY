# SPOT trajectory-optimization SDPs: cuSKY, checked with the fixed DIMACS checker (2026-11-23)

**Question.** Run PushT, PushBox and "3D pendulum" from `~/SPOT_TrajOpt_SeDuMi`. Check each solution with the official DIMACS checker (fixed the same day) and with the sum normalization. Show the results in tables.

* **Not run: no 3D pendulum.** `SPOT_TrajOpt_SeDuMi` has no 3D pendulum. It holds PushBot, PushBox, PushT, PushBoxTunnel2 and PlanarHand (120 SDPs); its README, manifest and generator mention no pendulum. The only pendulum SDP on this account is cuADMM's planar pendulum N = 80, in cuADMM's own TXT format.
* **What was run:** all of PushBox and PushT, 60 SDPs: 10 initial states × the three term-sparsity modes TS = MF, MAX, NON, with CS = MF.

**Answer (60 instances).**

| normalization (Z := C − A*(y)) | ≤ 1e-8 | ≤ 1e-6 | ≤ 1e-4 |
|---|---|---|---|
| official DIMACS (node3: 1 + max\|b_i\|, 1 + max\|C_ij\|) | **15** | **47** | **58** |
| sum (BRISK's: 1 + Σ\|b_i\|, 1 + Σ\|C_ij\|) | 19 | 47 | 58 |

* **Solver status:** cuSKY reports 19 OPTIMAL, 28 SOLVED TO REDUCED ACCURACY and 13 NUMERICAL DIFFICULTIES. The 19 OPTIMAL are exactly the 19 instances with sum-normalized max ≤ 1e-8. Four of them do not reach 1e-8 officially: PushBox MF 04, 05, 09 and 10, where X has a negative eigenvalue at err2 = 2.3e-8 to 3.0e-8.
* **The two normalizations differ only in err1 and err2.** In these problems c = −e₁, so max|C| = Σ|C| = 1 and err3–err6 are identical in both. Σ|b| / max|b| is 8.5 for PushBox and 9.0 for PushT, with max|b| = 1.
* **Two instances miss even 1e-4,** both on the primal residual: PushT 07 MAX (err1 0.50) and PushT 09 MAX (err1 1.3e-2). cuSKY flagged both as NUMERICAL DIFFICULTIES. In both, the returned free variables (the equality multipliers' coefficients) have diverged: ‖x_f‖ = 2.9e16 and 2.6e14, against 1 to 2e5 elsewhere.
* **Bounds agree with Mosek:** on the 7 instances with Mosek references in the dataset, cuSKY's γ is within 2e-5.

## Setup

* **Solver:** cuSKY build d9 in the Direct-IPM experiment's configuration Direct-default (`bench/spot_trajopt/campaign.conf`):
  * BRISK's default tolerance (1e-8 on its sum-normalized measures);
  * direct-only mode, `-mixed 0`;
  * the PLATO campaigns' GPU settings;
  * 3600 s limit, 12 cores pinned on the GPU's NUMA node.
* **Runs:** one run per instance, writing x, y and z = c − A'y in SeDuMi's layout. Two H200 jobs (63148043, 63148047), both on holygpu8a12501; GPU unit tests passed.
* **The GPU was not used:** the peak device memory was 0 MiB in all 60 runs. These SOS problems have thousands of small blocks (up to 91; 1,316–18,875 blocks), and their Schur complement takes BRISK's sparse Cholesky. For PushT NON the factor is 8.7e10 flops; a dense one would be 3.4e14. cuSKY here is BRISK on 12 CPU cores, and times are BRISK's own `time: total`.
* **The nodes were shared** with other jobs (load averages up to 35), so times are indicative.
* **Free variables:** the 22,870 (PushBox) or 50,213 (PushT) free variables x(1:K.f), where x(1) = γ, the SOS bound.
  * BRISK keeps them as split pairs x⁺ − x⁻ in PushBox.
  * In PushT its presolve eliminates 40,062 of 50,213 by substitution.
* **Checker:** `tools/dimacs_check.py`, revision 2026-11-23 (`results/dimacs_checker_fix_2026-11-23/README.md`):
  * exact sums for ⟨C,X⟩, A(X) − b and b'y; extended precision for C − A*(y) and ⟨X,Z⟩;
  * free variables (K.f) supported; both normalizations in every result.
  * **Free-variable convention:** Z := C − A*(y) on every variable, the same rule as for all earlier checks. A free variable's z_f = c_f − A_f'y must be 0: its violation max|z_f| counts in err4, and x_f'z_f counts in err6.

## Results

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

## The free variables' convention

### T5. The free variables' convention: official max |DIMACS| with z_f := 0 (the residual c_f − A_f'y in err3, err4 and err6 over the PSD blocks only)

| | ≤1e-8 | ≤1e-6 | ≤1e-4 |
|---|---|---|---|
| Z := C − A*(y) on every variable (primary) | 15 | 47 | 58 |
| z_f := 0 | 13 | 34 | 58 |

Instances whose level differs between the two conventions: 15: PushBox_inst01 MF (≤1e-08 → ≤1e-06, err6 2.3e-09 → 1.4e-07), PushBox_inst02 MF (≤1e-06 → ≤1e-04, err6 3.2e-08 → 2.1e-06), PushBox_inst06 MF (≤1e-08 → ≤1e-06, err6 5.2e-10 → 2.8e-08), PushBox_inst01 MAX (≤1e-06 → ≤1e-04, err6 4.4e-08 → 2.1e-06), PushBox_inst03 MAX (≤1e-06 → ≤1e-04, err6 3.9e-08 → 1.5e-06), PushBox_inst05 MAX (≤1e-06 → ≤1e-04, err6 2.9e-08 → 1.2e-06), PushBox_inst06 MAX (≤1e-06 → ≤1e-04, err6 3.5e-08 → 1.0e-06), PushBox_inst07 MAX (≤1e-06 → ≤1e-04, err6 4.9e-08 → 1.9e-06), PushBox_inst08 MAX (≤1e-06 → ≤1e-04, err6 2.4e-08 → 1.2e-06), PushBox_inst09 MAX (≤1e-06 → ≤1e-04, err6 2.4e-08 → 1.7e-06), PushBox_inst10 MAX (≤1e-06 → ≤1e-04, err6 2.6e-08 → 1.5e-06), PushBox_inst04 NON (≤1e-06 → ≤1e-04, err6 3.5e-09 → 2.9e-06), PushBox_inst05 NON (≤1e-06 → ≤1e-04, err6 4.9e-08 → 2.4e-06), PushBox_inst06 NON (≤1e-06 → ≤1e-04, err6 7.6e-08 → 4.6e-06), PushT_inst07 MF (≤1e-06 → ≤1e-04, err6 2.4e-08 → 3.3e-06)

* **The two conventions:**
  * **Primary (Z := C − A*(y) on every variable):** what a solver that splits its free variables reports (BRISK, cuSKY), and the rule that the checker applies to every solver.
  * **Alternative (z_f := 0):** the slack a solver with native free variables returns. The residual c_f − A_f'y then goes to err3, and err6 covers the PSD blocks only.
* **Where they differ:** the two err6 differ by x_f'z_f / (1 + |c'x| + |b'y|).
  * In PushBox the free pairs stay split, so ‖c_f − A_f'y‖ sits at the level of the final μ (2e-11 to 1.4e-7), with ‖x_f‖ from 47 to 5,038. x_f'z_f then nearly cancels the PSD blocks' complementarity: in PushBox 01 MF (‖x_f‖ = 79), err6 is 2.3e-9 primary against 1.4e-7 with z_f := 0.
  * In PushT the presolve eliminates most free variables and ‖c_f − A_f'y‖ is 4e-15 to 1.3e-12, except at 07 MF (1.3e-7), 03 NON (2.2e-9) and 07 NON (3.7e-9). The conventions give the same level everywhere except PushT 07 MF.
* **What z_f := 0 would give:** 13 / 34 / 58 instead of 15 / 47 / 58.

## Files

| Path | What |
|---|---|
| `runs/Direct-default/<name>.{log,err,meta,time_v,gpumem}` | the runs (logs, wall time, exit code, peak RSS, GPU memory) |
| `runs/env/<job>/` | the jobs' environment, GPU unit tests, the scripts as run |
| `checks/Direct-default/<name>.json` | the fixed checker's result per instance (keys `dimacs`: official, `dimacs_brisk_norm`: sum; `free.zero_slack`: the alternative convention) |
| `analysis/cells.csv`, `summary.json`, `tables.md` | per instance and the tables above (`bench/spot_trajopt/analyze.py`) |
| `functest/brisk_ref/` | BRISK's CPU build on PushBox 01 MF (the first look at the problems; not a result) |

Solutions: `/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_trajopt_solutions/Direct-default/<name>.{X,y,Zr}`.

Reproduce (from `~/cuSKY`): `for k in 1 2; do sbatch bench/spot_trajopt/run_queue.sbatch; done` (the jobs share `queue_main.txt` through claims), then `sbatch bench/spot_trajopt/check_all.sbatch`, then `~/cusky-bench-env/bin/python3 -I bench/spot_trajopt/analyze.py`.
