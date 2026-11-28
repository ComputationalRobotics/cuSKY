# cuSKY results

The current H200 measurements for the SDP default of `1e-4` and the two stricter tolerances are in the [current results](../results/plato75_refresh/README.md) and [paired BRISK comparison](../results/brisk75_paired/README.md). The experiments documented below give the historical measurements for their respective builds.


## Stage 1: reference and feasibility (2026-11-11)

### Build and equivalence
- **BRISK from the pristine tree** (bin/brisk-ref-b6) builds with BRISK's own Makefile and flags. Its sha256 is
  f779912c…, the same in every rebuild (b2, b4, b5, b6). The 2026-11-11 CPU campaign's binary (2238cb9…) differs in
  bytes, because it was built with -march=native on another node of the same CPU model.
- **Line-for-line identical logs** (times removed) on 10 instances: rose15, taha1a, mater-6, yalsdp, neu2c, vibra4,
  1dc.1024, hand, G40_mb, theta12. The four builds compared are the campaign binary, brisk-ref, cuSKY with
  CUSKY_GPU=0, and cuSKY with the GPU on but no device present, which falls back to the CPU.
  Files: results/stage1_equiv/.

### Backend tests (tools/test_backend.cu)
- **Unit tests: 50 of 50 pass** on an A100-SXM4-40GB, at m = 700, 2,500 and 6,000. They cover the FP64 factor and
  its pivots against LAPACK, solves with 1 and 3 right-hand sides, products with M, the triangular solves of the NT
  line search, and refinement to LAPACK's floor. They also cover a shifted factor with refinement, the FP32 factor,
  the upper copy staying intact after four factorizations, and failure on indefinite and on NaN input.
  File: results/stage1_backend/unit_gpu_test.txt.
- **Real Schur complements: 74 of 74 snapshots pass.** The snapshots were dumped by BRISK's CPU path at early, middle
  and late factorizations of 12 instances, with m from 3,002 to 14,026 (20 GB, on netscratch cusky_dumps/). Each one
  runs BRISK's ladder and refinement on the GPU and with LAPACK, on the unshifted M:
  - The GPU's refined residual is 1.2 to 5.1 times LAPACK's, at LAPACK's own rounding floor.
  - The 9 near-singular late matrices fail an unshifted Cholesky on both backends, at the same or nearby pivots. Both
    then take the same shift (1e-12 to 1e-6) and refine to the same residual. These come from fap09, inc_1200,
    reimer5, swissroll and taha1c.
  - The FP32 factor is rejected where BRISK would reject it (pivot test).
  Files: results/stage1_backend/snap_gputest.{csv,txt}. The same 74 snapshots also pass on the H200
  (results/stage2_h200/snap.{csv,txt}).
- **Largest-memory dry run at m = 50,000 passes** first, on an A100-40GB MIG 3g.20gb slice, 21 GB; m² = 2.5e9 > 2³¹, so the 64-bit
  offsets are exercised). Allocation, upload of a page-locked host M (10.1 GB at 25.1 GB/s; page-locking 1.9 s, once
  per solve), mirror (0.03 s), FP64 Cholesky (5.8 s), solve with refinement against the unshifted M to 7.3e-13, and a
  retry at the shift m·u without a new upload (5.8 s, refined to 9.5e-13) all work.
  - Peak device memory in use: 20.11 GB for the 20.00 GB matrix, so everything else costs about 0.1 GB.
  - The FP32 array did not fit; the backend said so and stayed in FP64, as designed.
  - Projection for theta123 (m = 90,020): 64.8 GB in FP64, plus about 0.2 GB, plus 32.4 GB when BRISK's rule asks
    for an FP32 factor. That is about 97 GB of the H200's 141 GB.
- **Largest-memory dry run at m = 90,020 (theta123's order) passes on an H200** (holygpu8a12201; 150.1 GB as
  CUDA reports it). Files: results/stage2_h200/dry.{txt,json}.

  | step | result |
  |---|---|
  | device memory in use after allocation | 65.26 GB (matrix 64.83 GB) |
  | after the FP64 factor | 65.39 GB |
  | with the FP32 array | 97.80 GB, leaving 52 GB free |
  | upload of the lower triangle (32.6 GB, page-locked) | 0.59 s (55.6 GB/s, PCIe 5) |
  | page-locking the 65 GB host M | 10.6 s, once per solve |
  | FP64 Cholesky | 5.43 s |
  | retry at the shift m·u = 2e-11 (re-load from the upper copy, no upload) | 5.40 s |
  | FP32 Cholesky | 5.09 s (6 % faster than FP64) |
  | refinement against the unshifted M | 1.3e-12 in 1 step; 1.8e-12 after the retry; 2.4e-12 in 3 steps with FP32 |
  | one product with M / one solve | 29 ms / 22 ms |

  The first H200 the queue gave (holygpu8a12204, bus 3D:00.0) reported 2 uncorrected ECC errors and failed every
  device allocation. The unit-test guard stopped that session before any measurement
  (results/stage2_h200/unit_faulty_gpu_holygpu8a12204_3D.txt).
  Files: results/stage1_backend/dry_a100_m50000.{txt,json}. An earlier run on an ill-conditioned matrix (ridge 1e-7)
  stopped at its rounding floor, 1e-7; that is the matrix, not the path (…_ridge1e-7.*).

### Where BRISK's "other" time goes (tools/other_breakdown.py over the 66 CPU-campaign logs with a timer split)

"Other" totals 697 s. Of that, 250 s is whole earlier solves, which BRISK's timers do not count because the timers
belong to the returned solve. Most of the rest is end-phase work after the last iteration. The end-phase column is an
estimate from the iteration timestamps; it can include work BRISK's timers already count.

| instance | total s | other s | earlier solves s | end phase s (estimate) | earlier solve |
|---|---|---|---|---|---|
| biomedP | 579.7 | 289.0 | 0.0 | 316.0 | |
| diamond_patch | 275.0 | 153.1 | 67.8 | 80.8 | infeasible start, ended at 9.9e-2 |
| neosfbr30e8 | 180.0 | 46.4 | 44.4 | 0.2 | matrix-free attempt, ended at 1.0 |
| shmup5 | 113.3 | 40.9 | 38.2 | 7.5 | infeasible start, ended at 4.9e-7 |
| theta102 | 179.5 | 29.2 | 29.0 | 0.0 | matrix-free attempt, ended at 2.1e-3 |
| vibra5 | 54.0 | 26.3 | 14.6 | 11.0 | infeasible start, ended at 3.1e-5 |
| theta123 | 1517.9 | 21.2 | 20.8 | 0.0 | matrix-free attempt, ended at 7.6e-3 |
| trto5 | 26.2 | 12.9 | 8.4 | 5.0 | infeasible start, ended at 1.2e-6 |
| buck5 | 36.5 | 12.3 | 14.3 | 2.8 | infeasible start, ended at 2.8e-6 |
| NH4+ r18 | 120.2 | 11.1 | 0.0 | 9.8 | |
| theta12 | 30.6 | 9.8 | 9.5 | 0.0 | matrix-free attempt, ended at 2.1e-2 |
| inc_1200 | 60.7 | 9.5 | 0.0 | 8.8 | |

### The end phase and the CPU-retained phases, by routine

Scope timers on BRISK's CPU path (cuSKY with CUSKY_GPU=0), on 12 cores of a test node (results/stage1_profile/).
Times are inclusive wall-clock seconds; a nested routine is counted in its caller too.

| instance | total s | where "other" and the retained phases go |
|---|---|---|
| biomedP | 609 | aug_endgame (the augmented-system end phase) 271 s, almost all of "other" (304 s); postsolve 54 s (ps_lammin_tol 12 s); facial reduction 18.7 s of the 24 s presolve; polish_xmetric 11.8 s |
| diamond_patch | 291 | the earlier infeasible-start solve (about 68 s); polish_xmetric 80 s, of which sqrt_restore (the square-root-metric polish) is 72 s |
| G60_mb | 206 | facial reduction 17.8 s of the 23.7 s presolve; postsolve 11.8 s (ps_lammin_tol 5.8 s); the solve's dense block algebra (140 s) dominates |
| shmup5 | 119 | the earlier infeasible-start solve (about 38 s); minimum eigenvalues of the postsolve and the candidates (ps_lammin, cand_lammin) 6 to 7 s; probe_polish 1.6 s |

Two runs, foot and tiger_texture, were two to three times slower than in the campaign. They shared the node at first
with a cancelled job's processes, so only their split by routine is used: postsolve about 6 s each, aug_endgame 4 s
on tiger_texture. The minimum eigenvalue tests run as Cholesky verdicts on dense blocks, a GPU candidate for stage 4.
The augmented-system end phase and the polishes are policy questions: on biomedP the end phase did not change the
status.

## Stage 2: the dense Schur complement on the GPU

### theta123 on an H200 (results/stage2_h200/{ref,gpu,gpu64}/r1/theta123.*)

One H200 and 12 cores of an Intel Xeon Platinum 8480+ (holygpu8a12201); the CPU reference ran on the same 12 pinned
cores. theta123 has m = 90,020, so its dense M is 65 GB.

| | BRISK 1.6.5 on 12 cores | cuSKY (BRISK's precision rule) | cuSKY -mixed 0 (FP64 only) |
|---|---|---|---|
| total | 1501.5 s | 92.4 s (16.2×) | 93.0 s (16.1×) |
| status, iterations | OPTIMAL, 7 | OPTIMAL, 7 | OPTIMAL, 7 |
| max DIMACS error (original data) | 1.0e-12 | 1.0e-12 | 1.0e-12 |
| chol/solve | 1453.0 s | 50.5 s | 50.2 s |
| assembly ("schur", CPU) | 26.0 s | 18.8 s | 19.6 s |
| matrix-free first attempt (CPU) | 19.8 s | 19.7 s | 19.7 s |
| factorizations on the device | none | 6 FP32 (30.2 s) + 1 FP64 (5.4 s) | 7 FP64 (37.5 s) |
| uploads of M | none | 7 × 32.6 GB, 4.1 s at 55.6 GB/s; page-locking 3.3 s once | the same |
| peak device memory | none | 98.4 GB | 65.9 GB |

- **The plan's forecast.** The 2026-11-10 plan predicted about 96 s for theta123; the measurement is 92.4 s.
- **What is left.** BRISK's CPU assembly (19 s), its matrix-free first attempt (20 s, a policy choice; see the
  policy experiments) and the factorizations (36 s). The GPU assembly of stage 3 covers theta's unit constraints, which
  are light ones.

### Controlled comparison on the H200 node (results/stage2_h200/)

The same H200 node and the same 12 pinned cores ran the CPU reference (brisk-ref-b6) and cuSKY (cusky-b10, whose
stage-2 path is b6's, identical line for line). Instances under 100 s ran three times (medians); theta102,
neosfbr30e8 and theta123 ran once. "check" is tools/check_dimacs.py on the written X, y, Z of the GPU run.

| instance | m | runs | CPU s | GPU s | speedup | GPU FP64 s | speedup | chol/solve CPU → GPU s | status (CPU, GPU, FP64) | its | max DIMACS CPU / GPU | check |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| theta123 | 90020 | 1 | 1501.5 | 92.4 | 16.24 | 93.0 | 16.14 | 1453.0 → 50.5 | same: OPTIMAL | 7 / 7 / 7 | 1.0e-12 / 1.0e-12 | 3.4e-13 ok |
| theta102 | 37467 | 1 | 167.5 | 37.0 | 4.53 | 36.4 | 4.61 | 139.1 → 7.3 | same: OPTIMAL | 8 / 8 / 8 | 1.0e-12 / 1.0e-12 | 3.2e-13 ok |
| neosfbr30e8 | 25201 | 1 | 159.0 | 107.7 | 1.48 | 97.3 | 1.64 | 65.8 → 12.9 | same: OPTIMAL | 11 / 11 / 11 | 5.3e-10 / 1.7e-09 | 1.7e-09 ok |
| inc_1200 | 5174 | 3 | 56.1 | 58.4 | 0.96 | 48.7 | 1.15 | 5.7 → 1.1 | same: SOLVED TO REDUCED ACCURACY | 32 / 34 / 28 | 6.7e-08 / 3.8e-07 | 3.8e-07 ok |
| theta12 | 17979 | 3 | 27.3 | 14.1 | 1.93 | 13.2 | 2.07 | 16.3 → 2.1 | same: OPTIMAL | 8 / 8 / 8 | 1.0e-12 / 1.0e-12 | 5.5e-13 ok |
| swissroll | 3379 | 3 | 25.0 | 26.1 | 0.96 | 26.0 | 0.96 | 4.6 → 1.7 | same: NUMERICAL DIFFICULTIES | 50 / 61 / 61 | 3.9e-06 / 2.5e-06 | 2.5e-06 ok |
| fap09 | 14026 | 3 | 23.7 | 6.2 | 3.86 | 5.5 | 4.31 | 20.6 → 2.0 | same: OPTIMAL | 17 / 17 / 17 | 8.0e-10 / 8.5e-10 | 8.5e-10 ok |
| taha1c | 6187 | 3 | 13.7 | 13.8 | 0.99 | 13.4 | 1.02 | 2.5 → 0.5 | same: OPTIMAL | 12 / 13 / 12 | 5.4e-10 / 1.5e-10 | 1.5e-10 ok |
| sensor_1000 | 5549 | 3 | 11.5 | 10.3 | 1.11 | 9.9 | 1.16 | 2.6 → 0.6 | same: OPTIMAL | 20 / 20 / 20 | 4.1e-09 / 4.3e-09 | 4.3e-09 ok |
| neosfbr25 | 8126 | 3 | 10.0 | 7.5 | 1.34 | 6.4 | 1.56 | 4.9 → 1.4 | same: OPTIMAL | 12 / 12 / 12 | 8.8e-10 / 8.6e-10 | 8.6e-10 ok |
| reimer5 | 6187 | 3 | 9.9 | 8.6 | 1.14 | 9.0 | 1.09 | 2.8 → 0.5 | same: OPTIMAL | 13 / 14 / 14 | 1.2e-11 / 2.9e-11 | 2.9e-11 ok |
| 1dc.1024 | 6057 | 3 | 5.9 | 4.9 | 1.19 | 4.5 | 1.30 | 2.3 → 0.5 | same: OPTIMAL | 13 / 13 / 13 | 1.0e-12 / 1.0e-12 | 1.2e-13 ok |
| yalsdp | 5051 | 3 | 3.8 | 4.2 | 0.91 | 3.3 | 1.16 | 1.5 → 0.9 | same: OPTIMAL | 9 / 9 / 9 | 2.1e-11 / 2.1e-11 | 2.1e-11 ok |
| rose15 | 3860 | 3 | 3.6 | 2.2 | 1.64 | 2.0 | 1.81 | 1.4 → 0.7 | OPTIMAL, SOLVED TO REDUCED ACCURACY, OPTIMAL | 24 / 27 / 30 | 9.2e-09 / 5.7e-08 | 5.7e-08 ok |

Sum of medians over 14 instances: CPU 2018.5 s, GPU 393.5 s (5.13x), GPU FP64 368.6 s (5.48x).

- **Gains.** cuSKY is 5.1× faster than BRISK in sum with BRISK's precision rule, and 5.5× with FP64 only (`-mixed 0`).
  The gains concentrate where the Schur factorization dominates: theta123 16×, theta102 4.5×, fap09 3.9–4.3×,
  theta12 1.9–2.1×, neosfbr30e8 1.5–1.6×.
- **Accuracy.** The independent original-data check agrees with BRISK's printed errors on every GPU run.
- **One status regression, with BRISK's FP32 rule.** rose15 ends SOLVED TO REDUCED ACCURACY (5.7e-8) on the GPU,
  where BRISK's CPU run is OPTIMAL at 9.2e-9, just under the 1e-8 threshold. All three repeats agree. With
  `-mixed 0` it stays OPTIMAL. (On the A100 the rule kept it OPTIMAL.)
- **BRISK's FP32 rule is the wrong default on the H200.** With it, inc_1200 (0.96×), swissroll (0.96×), taha1c
  (0.99×) and yalsdp (0.91×) are not faster than the CPU. With FP64 only, they are 1.15×, 0.96×, 1.02× and 1.16×. The
  reasons:
  - An FP32 Cholesky is only 6 % faster than FP64 on the H200 (5.09 against 5.43 s at m = 90,020).
  - An FP32 factor costs more refinement steps.
  - With an FP32 factor, BRISK takes the products of its refinement from the host operator snapshot (`mv_ok`), not
    from the device M.

  Recommendation for stage 5: FP64 factors on the GPU, which is `-mixed 0` for the GPU path. Astra asked to settle
  mixed precision by measurement; this is that measurement.

### Controlled comparison on an A100-SXM4-40GB node (results/stage2_a100/)

The CPU reference (brisk-ref-b6) and cuSKY (cusky-b6) ran on the same gpu_test node and the same 8 pinned cores of an
Intel Xeon Platinum 8358. gpu_test allows 8 cores per GPU, and this node is not the H200 type. Each instance ran once
per variant: BRISK's mixed-precision rule ("GPU") and `-mixed 0` ("GPU FP64"). Instances under 100 s ran three times;
the tables give medians. theta123 is not here: its dense M (65 GB) does not fit in 40 GB.

| instance | m | runs | CPU s | GPU s | speedup | GPU FP64 s | speedup | chol/solve CPU → GPU s | status (CPU, GPU, FP64) | its | max DIMACS CPU / GPU | check |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| theta102 | 37467 | 1 | 202.8 | 59.3 | 3.42 | 59.9 | 3.39 | 171.3 → 27.7 | same: OPTIMAL | 8 / 8 / 8 | 1.0e-12 / 1.0e-12 | 3.2e-13 ok |
| neosfbr30e8 | 25201 | 1 | 196.3 | 147.4 | 1.33 | 129.3 | 1.52 | 79.1 → 26.1 | same: OPTIMAL | 11 / 11 / 11 | 5.3e-10 / 3.7e-10 | 3.7e-10 ok |
| inc_1200 | 5174 | 3 | 70.8 | 60.6 | 1.17 | 68.0 | 1.04 | 8.0 → 1.5 | same: SOLVED TO REDUCED ACCURACY | 32 / 28 / 32 | 6.7e-08 / 1.4e-08 | 1.4e-08 ok |
| theta12 | 17979 | 3 | 33.6 | 19.1 | 1.76 | 18.7 | 1.79 | 20.0 → 5.0 | same: OPTIMAL | 8 / 8 / 8 | 1.0e-12 / 1.0e-12 | 5.5e-13 ok |
| fap09 | 14026 | 3 | 29.3 | 9.7 | 3.02 | 9.8 | 3.00 | 25.2 → 5.2 | same: OPTIMAL | 17 / 17 / 17 | 8.0e-10 / 8.6e-10 | 8.6e-10 ok |
| swissroll | 3379 | 3 | 28.1 | 22.3 | 1.26 | 23.9 | 1.18 | 6.3 → 2.1 | same: NUMERICAL DIFFICULTIES | 50 / 51 / 51 | 3.9e-06 / 4.5e-06 | 4.5e-06 ok |
| taha1c | 6187 | 3 | 17.4 | 16.9 | 1.03 | 15.9 | 1.09 | 3.4 → 1.1 | same: OPTIMAL | 12 / 13 / 12 | 5.4e-10 / 1.8e-10 | 1.8e-10 ok |
| sensor_1000 | 5549 | 3 | 13.9 | 11.9 | 1.17 | 11.3 | 1.23 | 3.4 → 1.2 | same: OPTIMAL | 20 / 20 / 20 | 4.1e-09 / 4.1e-09 | 4.1e-09 ok |
| neosfbr25 | 8126 | 3 | 13.6 | 9.1 | 1.49 | 8.2 | 1.65 | 6.1 → 2.0 | same: OPTIMAL | 12 / 12 / 12 | 8.8e-10 / 8.8e-10 | 8.8e-10 ok |
| reimer5 | 6187 | 3 | 12.6 | 9.5 | 1.32 | 10.8 | 1.17 | 3.5 → 1.0 | same: OPTIMAL | 13 / 13 / 14 | 1.2e-11 / 3.9e-11 | 3.9e-11 ok |
| 1dc.1024 | 6057 | 3 | 8.3 | 6.4 | 1.30 | 6.0 | 1.38 | 3.2 → 1.0 | same: OPTIMAL | 13 / 13 / 13 | 1.0e-12 / 1.0e-12 | 2.6e-13 ok |
| yalsdp | 5051 | 3 | 5.6 | 5.2 | 1.09 | 4.3 | 1.32 | 2.1 → 1.3 | same: OPTIMAL | 9 / 9 / 9 | 2.1e-11 / 2.1e-11 | 2.1e-11 ok |
| rose15 | 3860 | 3 | 4.9 | 2.6 | 1.91 | 1.8 | 2.70 | 1.9 → 1.0 | same: OPTIMAL | 24 / 26 / 23 | 9.2e-09 / 9.5e-09 | 9.5e-09 ok |

Sum of medians over 13 instances: CPU 637.0 s, GPU 379.8 s (1.68x), GPU FP64 367.8 s (1.73x).

- **Status.** Every instance has the same status in all three variants. Iteration counts are equal or within ±4.
- **Original-data accuracy.** tools/check_dimacs.py recomputed the six DIMACS errors from the written X, y and Z of
  every GPU run. They agree with BRISK's printed errors once err2 and err4 are read as BRISK prints them: bounds at a
  1e-12 resolution (postsolve's ps_lammin_tol).
- **Determinism.** The three repeats of each variant give identical logs apart from times, on all 11 repeated
  instances, both GPU variants and the CPU reference.
- **Spread.** The repeats' times vary by at most 8 %.
- **Where the gain comes from.** It is the Schur complement's chol/solve time: theta102 171 → 28 s, neosfbr30e8
  79 → 26 s, fap09 25 → 5 s, theta12 20 → 5 s. On this A100 an FP32 factorization takes as long as an FP64 one
  (theta102: 2.5 s each). Uploads of M run at 24 to 25 GB/s (PCIe 4) with the host M page-locked.
- **What is left.** For theta102 it is BRISK's matrix-free first attempt (24.5 s of 59 s, on the CPU) and the
  remaining factorizations. For neosfbr30e8 it is the matrix-free attempt plus the assembly (50 s, on the CPU).

### Small dense Schur orders, 1,000 ≤ m < 3,500 (A100 node, same 8 cores; results/stage2_a100_smallm/)

There are 24 instances in this range, run once per variant.

- **Status.** 23 have the same status. foot improves, from SOLVED TO REDUCED ACCURACY on the CPU to OPTIMAL on the GPU.
- **Time.** The total is 367.7 s on the CPU, 352.7 s with the GPU (1.04×) and 354.2 s with FP64 only. At these sizes
  chol/solve is at most 6 s per run (vibra5 3.7 → 0.8 s, swissroll 6.2 → 2.1 s), so the gains are small: trto5 and
  swissroll gain 1.18×, e_moment_quadknap 1.24×.
- **Losses.** On runs under 2 s the GPU loses 0.1 to 0.3 s, about the cost of creating the CUDA context:
  e_moment_stable 0.6 → 0.9 s, biggs 0.7 → 0.8 s, spar060 0.5 → 0.6 s. Two runs lose because rounding changed their
  iteration count: neu2c 22 → 25 iterations, 6.1 → 6.7 s; taha1a 11 → 13 iterations, 4.0 → 4.4 s.
- **Consequence for dispatch (stage 5).** The default CUSKY_GPU_MINM stays 1000 in the unchanged baseline. The data
  favour either a higher threshold or a cost rule from BRISK's own work model. Creating the CUDA context in a
  background thread during reading and presolve would remove the fixed cost.

### Correctness over the benchmark (gpu_test A100-40GB, 8 cores; results/stage2_gputest/)

72 of the 73 runnable instances ran with cuSKY (cusky-b4; rendl1_2000_1e-6 with cusky-b6) and were compared with the
12-core CPU campaign's logs. theta123 needs more than 40 GB and ran on the H200 instead (OPTIMAL, as on the CPU;
see above). 70 have the same status. The 2 that differ are better: diamond_patch goes from NUMERICAL
DIFFICULTIES (1.3e-6) to SOLVED TO REDUCED ACCURACY (1.0e-6), and foot from SOLVED TO REDUCED ACCURACY (1.7e-8) to
OPTIMAL (8.7e-9). Both sit at a status threshold, where rounding decides. Over 33 of these runs, the time left once
the Schur factor is on the GPU is: assembly 565 s (AlH alone 432 s), dense block algebra 586 s (G60_mb and G60mc
338 s), step 103 s, other 108 s, presolve 86 s, chol/solve 59 s.

### Failure recovery inside real runs (results/stage2_inject/)
- **No device room** (CUSKY_INJECT_NOMEM): BRISK's CPU path; the log is identical to brisk-ref's on 1dc.1024 and
  theta12.
- **Three forced FP64 failures** (CUSKY_INJECT_FACTFAIL=3 with -mixed 0): BRISK's ladder goes 0 → 1.3e-12 → 1.3e-10
  → 1.3e-8, which succeeds. The hint then steps back down (1.3e-10, 1.3e-12). Both runs end OPTIMAL with the
  reference's iteration count.
- **Every FP32 factorization failing** (CUSKY_INJECT_FLOATFAIL): BRISK sets want_double after the first failure, and
  every later factorization is FP64. OPTIMAL, with the same iterations.

## Policy experiments, separate from the unchanged-policy baseline (results/policy_a100/)

Each BRISK option ran against cuSKY's baseline (BRISK's default policy, Schur complement on the GPU), on the same
A100 node and the same 8 pinned cores, once each. These are algorithm choices, not backend changes, so they are kept
out of stage 2's numbers.

| instance | option | baseline s | with option s | status | iterations | max DIMACS (baseline → option) |
|---|---|---|---|---|---|---|
| theta12 | -mftry 0 (no matrix-free first attempt) | 18.4 | 10.6 | OPTIMAL, same | 8 → 8 | identical |
| theta102 | -mftry 0 | 59.4 | 36.0 | OPTIMAL, same | 8 → 8 | identical |
| neosfbr30e8 | -mftry 0 | 140.2 | 102.9 | OPTIMAL, same | 11 → 11 | identical |
| biomedP | -nodd (no augmented-system end phase, no double-double endgame) | 689.9 | 377.1 | SOLVED TO REDUCED ACCURACY, same | 29 → 29 | 1.0e-8 → 1.2e-8 |
| diamond_patch | -nopolishx (no X-metric polish) | 339.2 | 327.7 | SOLVED TO REDUCED ACCURACY, same | 75 → 75 | identical |

- **The matrix-free attempt.** On these three instances it is pure cost. The factored solve that follows gives
  bit-identical results with or without it, because BRISK discards the attempt's iterate and starts cold. With the
  attempt skipped, theta102 takes 36 s against the CPU reference's 203 s on the same node (5.6×). BRISK's rule for
  attempting it was tuned for CPU costs; with the factorization on the GPU, the rule's cost model should use the
  device's rate (stage 5).
- **biomedP's end phase.** It costs 313 s and leaves the status and the original-data errors about where they were.
- These options are candidates for a GPU-aware policy in stage 5. They are not in the stage-2 baseline.

## Stage 3, first prototype: GPU assembly measured in place (results/stage3_probe/)

The probe (gpu/cusky_asm.cu, tools/apply_asm_hooks.py, CUSKY_ASM_PROBE=1,8,16,…) runs at chosen assemblies, between
BRISK's assembly and its factorization. It assembles the SDP part of M again on the GPU from BRISK's presolved
constraint data and the same X and Z⁻¹, compares every entry of the lower triangle with BRISK's M, and times both.
BRISK's run is unchanged: the probe's time is taken out of the timers that follow.

- **Light constraints**, whose X[:, R_a] and T_a = rows R_a of A_a Z⁻¹ fit in shared memory (nr_a ≤ 16), go
  through a gather kernel with one thread per later constraint.
- **Heavy constraints** go through BRISK's row-product idea on the GPU. They are sorted by row count and taken in
  batches of 64. For each batch, a strided-batched DGEMM forms Y_a = X[:, R_a] T_a, and a gather over every later
  constraint follows.
- Every pair (a, b ≥ a) is computed once, by its first constraint, in stream order. The result is deterministic,
  with no atomics.
- **Prototype limits.** Plain sparse SDP blocks only. LP blocks, dense constraints and BRISK's special routes
  (low-rank, dictionary, entry classes, Weyl, monomial) are reported and not compared.

A100-SXM4-40GB node, 8 cores; BRISK's CPU assembly on the same 8 cores:

| instance | m | blocks (max n) | BRISK CPU assembly s | GPU assembly s | ratio | max \|ΔM_ij\|/√(M_ii M_jj) |
|---|---|---|---|---|---|---|
| AlH (iterations 0, 7) | 7,230 | 22 (1,450) | 12.2–12.5 | 1.70 | 7.3× | 6.4e-8 to 7.8e-8: BRISK's products are in single precision then |
| AlH (iterations 15, 23) | 7,230 | 22 (1,450) | 18.6 | 1.70 | 10.9× | 6.4e-16 to 9.4e-16 |
| NH3 (iterations 0–14) | 2,964 | 22 (736) | 1.44–1.51 | 0.17–0.20 | 8.9× | 5.8e-16 to 9.1e-16 |
| BH2 (iterations 0–14) | 1,743 | 22 (490) | 0.36–0.37 | 0.05–0.07 | 7.5× | 4.3e-16 to 6.7e-16 |

No entry differs by more than 1e-6 of √(M_ii M_jj) in any probe.

- **The first kernel and why it was slow.** It used one warp per pair and the gather form for every constraint, and
  took 0.87 s on NH3, only 1.7× faster than the CPU. NH3's two blocks of order 736 hold 2,964 constraints with about
  60 entries each, spread over about 56 rows. There the gather form costs 1.4e10 per block, against GEMM-rate row
  products. Routing those constraints through batched GEMM gave the 5× improvement.
- **Effect on AlH.** BRISK's assembly is 421 of AlH's 558 s on 8 cores. At 1.7 s an iteration on the GPU, it would
  be about 44 s, and the dense block algebra (110 s) becomes the largest part (stage 4).
- **Next.** The heavy batches pad to the batch's largest row count, and the light kernel is not tuned. LP blocks
  (NH4, NH2) and the other routes are not yet covered.

### The GPU assembly used by the solve (CUSKY_GPUASM=1; results/stage3_gpuasm/)

With CUSKY_GPUASM=1, the assembly runs on the GPU straight into the dense backend's array instead of BRISK's CPU
loop over the blocks. The lower triangle is copied back to the host M, so every host consumer stays valid, and the
factorization skips its upload. Off by default.

Same binary (cusky-b10), same A100 node, same 8 pinned cores. "Stage 2" means the GPU factor with BRISK's CPU
assembly:

| instance | stage 2 s | + GPU assembly s | ratio | assembly ("schur") s | status, iterations | max DIMACS stage 2 / + GPU assembly |
|---|---|---|---|---|---|---|
| AlH | 555.1 | 174.7 | 3.18× | 424.8 → 44.8 | OPTIMAL, 26 → 26 | 1.1e-9 / 1.2e-9 |
| NH3 | 37.5 | 16.0 | 2.34× | 24.5 → 3.0 | OPTIMAL, 17 → 17 | identical |
| H3O+ | 33.8 | 14.9 | 2.27× | 21.6 → 2.6 | OPTIMAL, 15 → 15 | 1.9e-9 / 1.9e-9 |
| BH2 | 17.0 | 8.6 | 1.98× | 9.7 → 1.4 | OPTIMAL, 28 → 28 | 3.0e-9 / 2.3e-9 |
| CH2 | 13.9 | 7.0 | 1.98× | 8.0 → 1.2 | OPTIMAL, 23 → 23 | 3.3e-9 / 3.4e-9 |
| NH2 (LP block) | 17.5 | 17.4 | 1.00× | the CPU assembly: the GPU path steps aside | OPTIMAL, identical log | identical |

- **What dominates now.** The dense block algebra: 110.7 of AlH's 174.7 s, and 8.6 of NH3's 16.0 s. That is
  stage 4.
- **Rounding.** BRISK computes its early row products in single precision; the GPU assembly is FP64 throughout. The
  trajectories therefore differ in rounding, as with the GPU factor, but statuses and iteration counts did not
  change.

### The GPU assembly on the H200 (results/stage2_h200/{ref,gpu,gasm}/r1/)

Same H200 node and 12 pinned cores as the stage-2 comparison. "ref" is BRISK on the CPU, "gpu" is stage 2 (GPU
factor, CPU assembly), and "gasm" adds the GPU assembly (CUSKY_GPUASM=1).

| instance | ref s | gpu s | gasm s | gasm vs ref | assembly ("schur") ref → gasm s | GPU assembly per iteration | status, iterations |
|---|---|---|---|---|---|---|---|
| AlH | 322.4 | 319.3 | 134.7 | 2.39× | 191.2 → 9.2 | 0.33 s (A100: 1.7 s) | OPTIMAL, 26 → 26 |
| NH3 | 26.4 | 26.4 | 14.1 | 1.87× | 13.4 → 0.8 | 0.040 s | OPTIMAL, 17 → 17, identical errors |
| H3O+ | 24.6 | 24.3 | 13.2 | 1.87× | 11.8 → 0.7 | 0.040 s | OPTIMAL, 15 → 15, identical errors |

On AlH the assembly is now 22× faster than BRISK's on 12 cores. What remains is the dense block algebra: 106 of
135 s on AlH, and 8.2 of 14.1 s on NH3. That is stage 4.

## Where the Schur-dominated instances go: the measured improvements together (experiment; results/stage2_h200/combo/)

Same H200 node and 12 pinned cores. "combo" combines three things, each measured above:
- the GPU assembly (CUSKY_GPUASM=1, stage 3);
- FP64 factors (`-mixed 0`, the stage-5 recommendation);
- no matrix-free first attempt (`-mftry 0`, a policy experiment).

None of the three is in the default solver yet.

| instance | BRISK on 12 cores s | stage 2 (default) s | + GPU assembly s | combo s | combo vs BRISK | status, iterations |
|---|---|---|---|---|---|---|
| theta123 | 1501.5 | 92.4 | 83.7 | 71.3 | 21.1× | OPTIMAL, 7 → 7 |
| theta102 | 167.5 | 37.0 | 35.1 | 12.8 | 13.1× | OPTIMAL, 8 → 8 |
| theta12 | 27.3 | 14.1 | 13.5 | 4.5 | 6.1× | OPTIMAL, 8 → 8 |
| neosfbr30e8 | 159.0 | 107.7 | 107.4 (dense constraints: CPU assembly) | 56.0 | 2.8× | OPTIMAL, 11 → 11 |

- **Accuracy.** Every combo run keeps the reference's status and iteration count. The max DIMACS errors stay at the
  reference's level (1e-12 on the theta family, 5e-10 on neosfbr30e8).
- **What is left in theta123's 71 s.** The factorizations (about 37 s, FP64), and the "schur" time (21.8 s). The
  GPU kernels are only 1.6 s of that 21.8 s: the rest is moving M, the 32.6 GB host copy of the lower triangle per
  assembly and the first page-locking. A device-resident M without the host copy, where no host consumer needs it,
  is the next step there.

## Stage 3, continued (2026-11-12): LP blocks, dense constraints, free variables

New GPU routes in gpu/cusky_asm.cu (builds b11 to b18; the hooks in tools/apply_asm_hooks.py):
- **LP blocks.** Every pair of a variable's constraints adds v_a v_b x_p/z_p to M. The pairs are grouped by entry of M
  once per solve on the host (sorted by entry, stable in the variable) and summed in that order, one thread per entry:
  deterministic, no atomics. reimer5's LP block (102,144 variables) has 2.1 million pairs, grouped in 0.15 s.
- **Dense constraints** (BRISK's phase 2): G_a = X A_a Z⁻¹ by two DSYMMs, or BRISK's low-rank form when the constraint
  has rank ≤ 8; ⟨A_b, G_a⟩ for every sparse b by a gather; the dense-dense pairs by one DGEMM over the n² entries.
- **Free variables.** BRISK's saddle and Schur-complement modes (2 and 3) only read M after the assembly, so the GPU
  assembly runs there; the augmented-Lagrangian and bordered modes (1 and 4) still step aside.
- **Heavy route.** A batch's products are transposed once (cublasDgeam) so that the batch's values of one entry are
  contiguous, and a warp per later constraint gathers them coalesced (b15). Batches are capped by memory (4 GB).
- **Light route.** Only while its shared-memory staging stays within 24 KB (several thread blocks per SM); the rest
  goes to the heavy route (b16).
- **Not covered**, BRISK's CPU assembly runs (the solve path says why once): BRISK's entry-class route (neosfbr25,
  taha1a, taha1c, neu2c, Bex2, Bst), its dictionary route (yalsdp, swissroll), second-order cones, and blocks of order
  above 2,048 whose constraints have many rows (diamond_patch's union-pattern route: the GEMM route would cost more
  than BRISK's).

### The probe on the newly covered instances (A100 node, 8 cores, b11; assemblies 1, 4 and 8; results/stage3b_probe/)

| instance | what is new | BRISK CPU assembly s | GPU s | max \|ΔM_ij\|/√(M_ii M_jj) |
|---|---|---|---|---|
| NH4+ | LP block (190 variables, 89,424 pairs) | 3.65 | 0.58–0.67 | 6e-8 to 4e-7 (BRISK's row products in single precision then) |
| NH2 | LP block (122 variables) | 0.34–0.36 | 0.048–0.069 | 6e-16 to 8e-16 |
| neosfbr30e8 | 29 dense constraints | 5.7–6.0 | 4.8 | 4e-15 to 2e-12 |
| inc_1200 | LP block (5,174) and 4 dense constraints | 0.13–0.19 | 0.008–0.037 | ≤ 7e-12 |
| G60_mb | 1 dense constraint (rank one) | 0.32 | 0.086–0.13 | ≤ 9e-13 |
| biomedP | 1 dense constraint | 0.27 | 0.076–0.10 | ≤ 1.4e-12 |
| fap09 | LP block (28,050) | 0.11–0.13 | 0.013–0.026 | ≤ 4e-16 |
| reimer5 | LP block (102,144; 2.1 M pairs) | 0.17–0.30 | 0.094 | ≤ 2e-8 (single-precision row products) |
| vibra5, trto5, buck5 | LP blocks (3,280; 3,280; 1,680) | 0.04–0.09 | 0.012–0.025 | ≤ 6e-10 |

Every compared entry agrees to BRISK's own rounding. neosfbr25 (entry-class route) and diamond_patch (union-pattern
route in a block of order 5,477) were not compared.

### The solve path, GPU assembly against BRISK's CPU assembly (A100 node, same 8 cores, one run each)

Same binary per row, CUSKY_GPUASM=1 against 0, both with the GPU Schur factor (results/stage3b_gpuasm/). NH4+ and NH2:
the CPU-assembly run is b11's (stage3b_gpuasm/base) and the GPU-assembly run b14's (stage3c/gasm), on the same node
but other cores, in another job; their stage-2 paths are identical.

| instance | total s | assembly ("schur") s | status | iterations | max DIMACS |
|---|---|---|---|---|---|
| NH4+ (b14) | 188.6 → 69.8 | 131.2 → 15.0 | REDUCED, same | 26 → 26 | 1.9e-8 → 5.2e-8 |
| NH2 (b14) | 17.4 → 11.2 | 8.7 → 1.3 | OPTIMAL, same | 25 → 25 | 3.5e-9 → 9.9e-9 |
| neosfbr30e8 (b11) | 140.3 → 130.7 | 65.4 → 56.0 | OPTIMAL, same | 11 → 11 | 3.7e-10 → 2.0e-9 |
| G60_mb (b11) | 242.8 → 239.6 | 5.5 → 1.9 | OPTIMAL, same | 16 → 16 | 2.3e-9 → 2.3e-9 |
| vibra5 (b11) | 54.0 → 37.2 | 5.3 → 1.8 | OPTIMAL, same | 106 → 113 | 1.0e-8 → 1.0e-10 |
| buck5 (b11) | 36.5 → 14.6 | 2.4 → 0.8 | OPTIMAL, same | 114 → 59 | 1.0e-9 → 8.2e-9 |
| trto5 (b11) | 23.0 → 15.0 | 2.4 → 0.8 | OPTIMAL → REDUCED (2.2e-8) | 99 → 48 | 1.0e-9 → 2.2e-8 |
| inc_1200 (b11) | 50.2 → 63.7 | 3.8 → 0.8 | REDUCED, same | 28 → 37 | 1.4e-8 → 2.4e-7 |
| reimer5 (b11) | 9.7 → 8.2 | 3.2 → 1.7 | OPTIMAL, same | 13 → 14 | 3.9e-11 → 1.1e-11 |
| fap09 (b11) | 9.6 → 8.8 | 2.1 → 1.7 | OPTIMAL, same | 17 → 17 | 8.6e-10 → 3.9e-9 |

- **Where it pays.** NH4+ (assembly 131 → 15 s, total 2.7×) and NH2. neosfbr30e8's block (order 842, 25,172 constraints
  of 68 entries and about 6 rows each) ran 93 % of its constraints through the light route, whose staging (two 12 × 842
  panels) allowed one thread block per SM: 4.8 s an assembly. b16 sends them to the heavy route (pending measurement).
- **Rounding-sensitive instances.** trto5, buck5, vibra5 and inc_1200 spend 1 to 5 s in the assembly; the GPU's FP64
  products (BRISK's early row products are single precision) change their trajectories: buck5 halves its iterations,
  trto5 ends at 2.2e-8 instead of OPTIMAL, inc_1200 takes 9 more iterations. NH2 ends near the 1e-8 threshold
  (9.9e-9 here, 1.2e-8 with the candidate configuration below), where BRISK's CPU run polished to 3.5e-9. A CPU job
  measures how far BRISK's own rounding-only switches move these instances (results/sensitivity_cpu/, pending).
- **Robustness fix.** A failed device allocation in the assembly left CUDA's last-error state set, which the dense
  backend took as fatal (diamond_patch on a 20 GB MIG slice, exit 3). Handled failures now clear it (b18).

## Stage 4, first step (2026-11-12): BRISK's large dense kernels on the GPU

gpu/cusky_dn.cu with tools/apply_dense_hooks.py, CUSKY_DENSE=1 (off by default): pdgemm, pdsymm, pdtrsm, pdtrmm,
brisk_dpotrf, brisk_dpotri_full, brisk_dsytrd_low and sym_eig's dsyevd go to cuBLAS/cuSOLVER when the order is at least
1,000 (products: m n k ≥ 1,000³) and no OpenMP region is active; operands are copied in and out per call. FP64
throughout; cuBLAS without atomics, cuSOLVER deterministic. b17: pinned double-buffered staging with a parallel host
copy, one upload when a product's two operands are the same matrix, and only the lower triangle where LAPACK reads or
writes only that.

Timers per size class on these kernels (CUSKY_PROF_DENSE=1) measure where BRISK's "dense" time goes.

### G60_mb (A100 node, 8 cores, b14, GPU assembly on; results/stage4a/)

| | BRISK's CPU dense algebra | GPU offload |
|---|---|---|
| total | 229.8 s | 96.4 s (2.4×) |
| dense / step / postsolve | 168.3 / 19.0 / 12.2 s | 44.8 / 13.1 / 8.8 s |
| status, iterations, max DIMACS | OPTIMAL, 16, 2.3e-9 | OPTIMAL, 16, 2.4e-9 |
| the 7,000-order products (pdgemm, 127 calls) | 147.0 s | 29.2 s, of which transfers 17.5 s (pageable copies, b14) |
| Cholesky (brisk_dpotrf, 52 calls) / inverse (17 calls) | 14.9 / 9.4 s | 5.6 / 3.1 s |

What remains in the 96 s: presolve 23 s (facial reduction 16.9 s), reading the file 6.6 s, the step lengths 13 s
(Lanczos in sdp_maxstep_lam 8.2 s, Cholesky trials 4.2 s), postsolve 8.8 s, and the transfers.

## Correction (2026-11-12): two instances were run from other input files than the CPU campaign

The CPU campaign read hamming_9_5_6 and torusg3-15 from the DIMACS library's SeDuMi files (.mat), as Mittelmann's page
does. bench/run_one.sh took the .dat-s files of the same name, converted on 2026-11-11 (analysis/sedumi_to_sdpa.py),
and these are other problems: hamming_9_5_6.dat-s solves to 0 (the .mat to −85.3333, Mittelmann's BRISK log too;
the conversion lost the objective), torusg3-15.dat-s to −3.18811e8 (the .mat to −3.13457e8). BRISK's own reference
build gives the same numbers on the .dat-s files, so the solver is not involved.

- **Effect on the stage-2 correctness claim.** Those two "same status" results compared different problems. The
  statement above becomes: 70 of 72 runnable A100 instances compared on the campaign's input; 68 have the same status
  and 2 are better. hamming_9_5_6 and torusg3-15 are rerun from the .mat files.
- **Fix.** bench/run_one.sh and bench/run_one_sol.sh now take the input file named in the campaign's log; the .dat-s,
  then the .dat, only for instances without one. The converted files are left as they are.
- **Lesson.** compare_result.py printed the objectives' relative difference (1.0 on hamming_9_5_6) but the check
  compared statuses, iterations and errors only. The objectives are now part of the acceptance check.

## The candidate configuration over the benchmark (A100 node, 8 cores; results/stage4_full_a100/)

b16 with the GPU assembly forced on, the dense offload from order 1,000 and FP64 factors (`-mixed 0`), 72 instances
(theta123 needs the H200), each compared with the 12-core CPU campaign by status, iterations, objectives and DIMACS
errors.

- **Same status on 66 of the 70 instances run from the campaign's input**; 2 better: diamond_patch (NUMERICAL
  DIFFICULTIES → SOLVED TO REDUCED ACCURACY) and foot (REDUCED → OPTIMAL), both at a threshold, as in stage 2.
- **2 worse**, both near the 1e-8 threshold: NH2 (OPTIMAL 3.5e-9 → REDUCED 1.2e-8) and trto5 (OPTIMAL 1.8e-9 →
  REDUCED 2.6e-8, 98 → 49 iterations).
- **hamming_9_5_6 and torusg3-15** were run from the converted .dat-s files (see the correction above); they are rerun
  from the .mat files.
- **The structural-design instances move most:** trto5 98 → 49 iterations, vibra4 96 → 45, buck5 113 → 59, vibra5
  106 → 113. Their blocks are of order 1,761 and their assemblies cost about 0.02 s on the CPU: both GPU routes change
  only their rounding there, at little gain. vibra5's optimal value is itself poorly determined: −165.90096 (the CPU
  campaign), −165.90198 (Mittelmann's BRISK log), −165.90285 here, all OPTIMAL.

### BRISK's own sensitivity (results/sensitivity_cpu/)

BRISK's rounding-only switches (BRISK_ASMF=0, BRISK_SYTRF=0, BRISK_MVFREE=0, BRISK_ASMSERIAL=1) leave trto5 and
inc_1200 bit-identical, so they cannot show those instances' spread. On NH2 the LAPACK saddle factorization (SYTRF=0)
moves the polished result from 3.5e-9 to 5.9e-9 (24 iterations instead of 25), still OPTIMAL; cuSKY's runs end at
9.9e-9 (GPU assembly alone) and 1.2e-8. NH2's last iterations stall in every run; the result depends on which point
the end phase polishes.

### The device-only M (b20, CUSKY_GPUASM_NOHOST=1; results/stage3d_nohost/)

No host copy of a device-assembled M and no zeroing of the host M before the next assembly; the factorization takes
M's diagonal from the device; the free-variable modes keep the host copy. Logs identical to the host-copy mode apart
from times on theta12, NH3, fap09, 1dc.1024 and theta102 (a stale host M read anywhere would have changed them).
Assembly ("schur") time on the A100 node (MIG 3g.20gb slice): theta102 5.5 → 1.3 s, theta12 1.3 → 0.3 s.

### The cost rule (b19) and the configuration for the H200 campaign

BRISK's own estimate of the assembly's work (its blocks' asm_cost, results/asmcost_cpu/) against the campaign's
measured assembly time per iteration: AlH 2.2e12 flops / 9.2 s, NH3 1.9e11 / 1.0 s, theta102 4.4e10 / 0.48 s,
BH2 4.4e10 / 0.22 s; trto5 1.0e10 / 0.017 s, buck5 9.3e9 / 0.014 s, fap09 4.9e9 / 0.08 s, inc_1200 4.3e9 / 0.04 s.
G60_mb and biomedP (6e8, but 0.24 to 0.35 s: memory-bound gathers) are the exceptions; the GPU saves them little.

The H200 campaign's candidate ("best"): b20, CUSKY_GPUASM=1 with CUSKY_GPUASM_MINFLOPS=3e10, CUSKY_GPUASM_NOHOST=1,
CUSKY_DENSE=1 with CUSKY_DENSE_MINN chosen from stage 4b, `-mixed 0`. The policy experiment adds `-mftry 0` on the
four instances with a matrix-free first attempt.

## Stage 4, continued: where the dense time is, and two more offloads (A100 node, 8 cores, MIG 3g.20gb slice)

### The offload against BRISK's CPU dense algebra (b20, GPU assembly forced on, FP64 factors; results/stage4b/)

Same binary, node and cores; CUSKY_DENSE=1 against 0. The slice has 3/7 of an A100's SMs, so the GPU's share is
measured conservatively.

| instance (largest block) | total s | dense s | status, iterations | offloaded kernels |
|---|---|---|---|---|
| G60_mb (7,000) | 232.2 → 86.4 | 165.1 → 32.0 | OPTIMAL, 16 → 16 | products 17.5 s (transfers 6.2 s, pinned), Cholesky 2.9 s, inverse 2.1 s |
| biomedP (6,514) | 689.1 → 277.8 | 277.6 → 44.1 | REDUCED, 31 → 24 | products 29.2 s, symmetric products 6.3 s, Cholesky 4.6 s, eigensolver 4.7 s |
| diamond_patch (5,477) | 387.8 → 333.2 | 87.0 → 82.5 | ND (2.4e-5) → REDUCED (7.5e-7) | Cholesky 5.2 s, one eigensolve 0.8 s |
| NH4+ (1,053) | 78.8 → 59.1 | 30.0 → 12.9 | REDUCED, 24 → 24 | products, triangular, Cholesky |
| inc_1200 (1,200) | 60.2 → 41.5 | 34.5 → 18.5 | REDUCED, 30 → 33 | products, triangular, Cholesky |
| AlH (1,450) | 222.8 → 189.1 | 141.1 → 114.2 | OPTIMAL, 26 → 25 | symmetric products, triangular |
| shmup5 (3,721) | 117.6 → 109.1 | 26.7 → 26.8 | OPTIMAL, 120 → 120 | Cholesky only (its blocks use BRISK's sparse-Z route) |

### Where AlH's dense time goes (gdb stack samples of BRISK's CPU reference, 12 cores, 529 samples; results/sample_alh/)

57 % of the main thread's samples are in the assembly (the row products' GEMMs 30 %, the gather 25 %, dsyr2k 2 %),
which the GPU assembly takes. 22 % are in prod_pat (Z⁻¹ F R on a constraint pattern; called from the main loop and
the corrector), whose routes 0 and 1 are serial loops on the main thread outside any parallel region: none of the
offloaded kernels covers it. 5.5 % are symmetric products.

### prod_pat on the GPU (b21; results/cand_b21/)

Z⁻¹ F R by two DGEMMs from order 1,024 (Z⁻¹ and R are in full symmetric storage, as BRISK's dense route uses them).
In the configuration of the H200 campaign's candidate (GPU assembly by the cost rule at 5e10 flops, device-only M,
the dense offload and prod_pat from order 1,024, FP64 factors), against the CPU campaign:

| instance | total s (A100 slice, 8 cores; campaign: 12 cores) | status | iterations |
|---|---|---|---|
| AlH | 94.7 (b20: 189.1; campaign 392.3) | OPTIMAL, same | 26 → 25 |
| G60_mb | 81.3 (campaign 209.0) | OPTIMAL, same | 16 → 16 |
| NH4+ | 59.1 (campaign 120.2) | REDUCED, same | 23 → 24 |
| shmup5 | 107.7 (campaign 113.3) | OPTIMAL, same | 120 → 120 |
| trto5, vibra4, vibra5, buck5 | 19.3, 6.7, 41.4, 35.9 | OPTIMAL, same | 98 → 99, 96 → 96, 106 → 106, 113 → 114 |
| NH3, H3O+ | 17.2, 15.7 | OPTIMAL, same | 17 → 17, 15 → 15 |
| inc_1200 | 33.9 (campaign 60.7) | REDUCED (6.7e-8) → NUMERICAL DIFFICULTIES (1.9e-6) | 32 → 33 |

inc_1200's outcome has followed every rounding change so far (28 to 37 iterations, 1.4e-8 to 2.4e-7 in the earlier
variants); here it ends at 1.9e-6. The structural-design instances keep BRISK's iteration counts once their (cheap)
assembly stays with BRISK: their earlier changes came from the GPU assembly's rounding, not from the dense offload.

### The H200 campaign's candidate (bench/plato_h200.conf, phase B)

b21; CUSKY_GPUASM=1, CUSKY_GPUASM_MINFLOPS=5e10, CUSKY_GPUASM_NOHOST=1, CUSKY_DENSE=1, CUSKY_DENSE_MINN=1024;
`-mixed 0`. The 5e10 threshold (rather than 3e10) also keeps NH2, BH2, CH2 and theta102 on BRISK's assembly: with
the GPU assembly NH2 ended at 1.2e-8 (REDUCED), and the four save only seconds on the GPU.

### The end phase's step lengths on the GPU (b22; results/sample_biomedp/, results/cand_b22/)

gdb samples of biomedP with b21 (the candidate configuration, 7 threads): 30 % of the run in LAPACK's dsyev("N")
(eigenvalues only, order 6,514, one thread) inside aug_maxstep, the step length of the augmented-system end phase;
then waits on prod_pat's GPU work (10 %), the end phase's operators A(X) and A'y on the CPU (about 10 %), sparse sorting
(about 8 %), Lanczos (5 %). b22 computes aug_maxstep's eigenvalues with cuSOLVER (syevd, no vectors) from order 1,024.

| biomedP, same node and cores (A100 slice, 8 cores) | b21 | b22 |
|---|---|---|
| total | 296.6 s | 203.8 s |
| "other" (the end phase) | 148.3 s | 55.6 s |
| status, iterations, end phase | OPTIMAL, 41, polished 4.1e-8 → 1.9e-9 | the same |

(The CPU campaign ends biomedP at SOLVED TO REDUCED ACCURACY, 26 iterations; b21's prod_pat rounding sends it on
another path, 41 iterations, which ends OPTIMAL.) G60_mb, which has no end phase, is identical under b21 and b22.
The H200 campaign's candidate uses b22.

### The Lanczos step lengths on the GPU (b23; results/cand_b23/; not in the H200 campaign)

BRISK's Lanczos logic is unchanged; the operator x → L⁻¹ D L⁻ᵀ x (two triangular solves and a symmetric product per
step) runs on the device where BRISK's own parallel operator would (order ≥ 1,024, no parallel region), with L and D
uploaded once per call. Same node and cores as b22 (A100 slice, 8 cores, the candidate configuration):

| instance | total s (b22 → b23) | sdp_maxstep_lam s | status, iterations |
|---|---|---|---|
| G60_mb | 81.4 → 77.1 | 8.1 → 4.0 (64 calls on the GPU, 2.1 s of it transfers) | OPTIMAL, 16 → 16 |
| AlH | 95.0 → 94.7 | 7.9 → 7.6 (624 of 6,540 calls at order ≥ 1,024) | OPTIMAL, 25 → 25 |

A modest step: the transfers of L and D are half of its GPU time; with device-resident factors they would go.

### Where diamond_patch's time goes with the GPU paths (b22, 7 threads, gdb samples; results/sample_diamond/)

About 30 % of the main thread's samples are in prod_zsp: BRISK keeps the order-5,477 block's Z as a sparse Cholesky
factor (its sparse-Z route), so Z⁻¹ F R runs as sparse triangular solves on the CPU, outside the dense offload. About
26 % are the union-pattern assembly on the CPU (not covered by the GPU routes), 5 % the X-metric polish, 6 % Lanczos.
Next for stage 4: a dense GPU route for sparse-Z blocks of large order (Z factored on the device, Z⁻¹ F R by GEMMs,
about 3e11 flops at order 5,477), and a GPU union-pattern assembly.

## The H200 PLATO campaign (2026-11-12; results/plato_h200/, bench/plato_h200.sh)

One H200 node (holygpu8a12402, GPU bus 4E:00.0, unit tests pass), 12 cores pinned to the GPU's NUMA node, one instance
at a time, every runnable instance (73; prob_2_4_0/1 exist only as MATLAB generators), each from the input the CPU
campaign used (the .mat files for hamming_9_5_6 and torusg3-15). Variants:
- **ref**: BRISK 1.6.5 (bin/brisk-ref-b6), BRISK's defaults.
- **s2**: cuSKY's stage-2 default (b18 with every switch off: the Schur factor, solves and products on the GPU;
  BRISK's precision rule).
- **best**: the candidate (b22): GPU assembly by the cost rule (5e10 flops an assembly), device-only M, BRISK's dense
  block kernels, prod_pat and the end phase's step-length eigenvalues on the GPU from order 1,024, FP64 factors
  (`-mixed 0`). BRISK's policies unchanged.
- **best_mf0**: best with `-mftry 0` (no matrix-free first attempt), a policy experiment on four instances.

### First runs (every instance once; results/plato_h200/summary.md; medians of three runs for the short instances follow)

| variant | sum of times | shifted geometric mean (shift 10 s) | OPTIMAL / REDUCED / ND | same status as ref |
|---|---|---|---|---|
| ref | 4,183.5 s | 14.19 s | 64 / 7 / 2 | |
| s2 | 2,600.3 s (1.61×) | 12.50 s | 63 / 9 / 1 | 71 of 73 (diamond_patch better; rose15 REDUCED under BRISK's FP32 rule) |
| best | 1,257.7 s (3.33×) | 9.51 s (1.49×) | 64 / 7 / 2 | 73 of 73 |

| instance | ref s | s2 s | best s | best vs ref | status | page: BRISK s | page: fastest accurate |
|---|---|---|---|---|---|---|---|
| theta123 | 1522.6 | 93.0 | 70.0 | 21.7× | OPTIMAL | 1842 | COPTPUB 2 |
| biomedP | 594.8 | 654.8 | 154.2 | 3.9× | REDUCED | 633 | COPTPUB 19 |
| AlH | 325.8 | 321.2 | 45.1 | 7.2× | OPTIMAL | 523 | COPTPUB 39 |
| diamond_patch | 261.9 | 262.8 | 191.8 | 1.4× | ND (all) | 371 | COPTPUB 8 |
| G60_mb | 199.6 | 199.3 | 66.8 | 3.0× | OPTIMAL | 256 | cuLoRADS 1 |
| G60mc | 199.1 | 199.5 | 66.6 | 3.0× | OPTIMAL | 257 | cuLoRADS 1 |
| theta102 | 166.4 | 35.7 | 36.5 | 4.6× | OPTIMAL | 211 | COPTPUB 2 |
| neosfbr30e8 | 156.7 | 105.7 | 64.1 | 2.4× | OPTIMAL | 213 | cuLoRADS 46 |
| NH4+ | 100.9 | 101.3 | 39.2 | 2.6× | REDUCED | 189 | cuLoRADS 2 |
| shmup5 | 97.1 | 97.8 | 91.5 | 1.06× | OPTIMAL | 123 | cuLoRADS 90 |
| inc_1200 | 55.5 | 57.4 | 28.3 | 2.0× | REDUCED | 42 | BRISK 42 |
| vibra5 | 47.0 | 42.6 | 32.8 | 1.4× | OPTIMAL | 52 | BRISK 52 |
| fap09 | 23.7 | 5.8 | 5.6 | 4.2× | OPTIMAL | 31 | COPTPUB 9 |
| NH3 | 26.3 | 26.2 | 14.2 | 1.9× | OPTIMAL | 40 | cuLoRADS 2 |
| H3O+ | 23.9 | 23.9 | 13.4 | 1.8× | OPTIMAL | 36 | MOSEK 27 |

(The full table of 73 rows is results/plato_h200/summary.md.)

- **Where it stands.** On the instances where BRISK's time is the Schur factorization, the dense block algebra or
  the assembly, the candidate is 2 to 22 times faster than BRISK on the same node. On about 40 short instances
  (under 15 s) it is within a second of BRISK either way: a few lose 0.5 to 1.2 s to the CUDA start-up and to
  transfers that do not pay at that size (1et.2048, G48_mb, shmup4, buck5, NH2, BH2, CH2): a stage-5 dispatch item.
- **Against the PLATO page** (other machines; indicative only, tools/page_compare.py): of the 71 instances the
  candidate solves accurately, it is faster than the page's fastest accurate code on 33, within 2× on 26, and more
  than 2× slower on 12. The 12 are the low-rank and first-order codes' instances (cuLoRADS: G60_mb, G60mc, G40_mb,
  G48_mb, NH3, NH4+; COPT and COPTPUB: theta123, theta102, theta12, biomedP, chs_5000) and hamming_9_5_6 (2.0 s against
  BRISK's 1 s there). A factored interior-point method cannot reach those times; theta123's seven FP64 factorizations
  alone take 38 s on the H200.

### The candidate over the benchmark on the A100 (b22, the campaign's configuration; results/stage4_full_a100/b22_candidate/)

72 instances (theta123 needs the H200), all from the campaign's inputs, against the 12-core CPU campaign: 67 with the
same status, 3 better (biomedP REDUCED → OPTIMAL, foot REDUCED → OPTIMAL, diamond_patch ND → REDUCED), swissroll ND
in both (its objectives differ by 6e-3, as two ND points can), and inc_1200 REDUCED (6.7e-8) → ND (1.9e-6) on this
A100 slice. On the H200 inc_1200 keeps REDUCED (1.8e-7). NH2 and trto5, which moved with the GPU assembly forced on,
keep BRISK's status and iteration counts under the cost rule.

### Final: medians, the policy experiment, determinism (campaign done 2026-11-12 22:00; results/plato_h200/summary.md)

Instances under 100 s in the CPU campaign ran three times per variant (medians); the others once.

| variant | sum of times | shifted geometric mean (shift 10 s) | OPTIMAL / REDUCED / ND | same status as ref |
|---|---|---|---|---|
| ref (BRISK 1.6.5) | 4,186.2 s | 14.21 s | 64 / 7 / 2 | |
| s2 (stage-2 default) | 2,605.7 s (1.61×) | 12.54 s | 63 / 9 / 1 | 71 of 73 |
| best (the candidate) | 1,255.0 s (3.34×) | 9.46 s (1.50×) | 64 / 7 / 2 | 73 of 73 |

- **Determinism.** Every repeat is identical to its first run apart from times: 126 comparisons per variant
  (63 instances × 2 repeats), for ref, s2 and best.
- **Objectives.** Every best and s2 objective agrees with ref within what the errors allow, except swissroll's, which
  ends with numerical difficulties in all three variants (its objectives differ by 6e-3, as two such points can).
- **The policy experiment** (best with `-mftry 0`: no matrix-free first attempt; a change of BRISK's policy, kept
  apart): theta123 51.6 s (best 70.0 s, ref 1,522.6 s: 29.5×), theta102 11.9 s (36.5 s; 14.0×), theta12 4.6 s
  (13.5 s; 5.9×), neosfbr30e8 19.6 s (64.1 s; 8.0×), all OPTIMAL. BRISK's rule for the attempt prices it against a
  CPU factorization; with the factorization on the GPU the attempt is pure cost on these four.
- **Against the PLATO page** (medians; other machines, indicative only): faster than the page's fastest accurate
  code on 34 of the 71 instances solved accurately, within 2× on 25, more than 2× slower on 12. With `-mftry 0`
  neosfbr30e8 (19.6 s) is also below cuLoRADS's 46 s.

### The independent original-data check of the campaign (results/plato_h200/check/, tools/check_tally.py)

tools/check_dimacs.py (numpy only, no BRISK code) recomputed the six DIMACS errors from every first run's written X,
y and Z on the original SDPA data: 71 instances per variant (hamming_9_5_6 and torusg3-15 are SeDuMi files, which the
checker does not read).
- **ref:** 71 of 71 agree with their logs; **s2:** 70 of 71; **best:** 70 of 71.
- **The two disagreements** (s2 on diamond_patch, best on foot) are both in the primal infeasibility, and the
  recomputed value is the smaller one: 1.1e-13 against the log's 3.2e-12, 2.7e-13 against 2.0e-12. At that level
  the text-written solution's rounding dominates and the checker's factor-of-3 rule is stricter than the noise;
  every other error agrees.
- **Against BRISK:** no instance where s2's or best's recomputed error exceeds ten times ref's (and 1e-8). The
  largest recomputed errors: ref 3.9e-6, s2 2.5e-6, best 2.5e-6 (swissroll, NUMERICAL DIFFICULTIES in all three).

## Round 2 (2026-11-13): the sparse-Z route, large blocks, the end phase, presolve's sort, a policy option

### Where the candidate's time was left (the H200 campaign, best variant)

diamond_patch (192 s), biomedP (154 s) and shmup5 (92 s, 1.06×) were 35 % of the candidate's 1,255 s. diamond_patch and
shmup5 (and vibra5, trto5, tiger_texture, buck5) keep Z as a sparse Cholesky factor (BRISK's sparse-Z route, 5.12),
which none of the GPU paths covered.

### Measured first (b24 = b22 + scope timers on the sparse-Z routines; A100 node, 7 threads; results/zsp_measure/)

| instance | total | Z⁻¹ F R through the sparse factor (prod_zsp, prod_zsp2) | of which the sparse solves | Z⁻¹ from the factor | step lengths | CPU assembly |
|---|---|---|---|---|---|---|
| diamond_patch (n 5,477) | 258.9 s | 98.6 s (385 calls, 257 ms each) | 72.3 s | 6.8 s | 20.1 s | 40.6 s (BRISK's split) |
| shmup5 (4 blocks, n 1,860) | 115.5 s | 28.4 s (2,484 calls) | 23.0 s | 2.1 s | 19.7 s | 12.8 s |

diamond_patch's constraints (tools/sdpa_stats.py): 5,478, median 2 entries and 2 rows, one with 19,167 entries on all
5,477 rows; their union pattern is 0.11 % of n². The GPU assembly had declined the block (a many-row constraint in a
block above order 2,048), and the cost rule (3.5e10 flops an assembly, under 5e10) would have kept it on the CPU anyway.

### The sparse-Z products on the GPU (CUSKY_ZSP=1; gpu/cusky_dn.cu, tools/apply_dense_hooks.py)

prod_zsp returns (Z⁻¹ F_p R)′ = (R F_p′) Z⁻¹, F_p = F on the pattern of Z. On the GPU: T = R F_p′ by a kernel that makes
BRISK's own sums in BRISK's order (T is bit-identical to BRISK's before its solves), then one DGEMM with a device copy
of the dense Z⁻¹. That copy is the Z⁻¹ BRISK forms every iteration from the factor (schol_inverse), uploaded right
after and tied to the factor's address and its count of factorizations (schol_fgen, added to sparsechol.c), so a
product for any other state of the factor runs BRISK's sparse solves; the entry is dropped before the factor is freed.
The calls come from BRISK's loops over blocks, also inside parallel regions: one lock serializes them.

- **Probe** (CUSKY_ZSP_PROBE=k: every product runs BRISK's sparse solves, the first k are also computed on the GPU
  and compared; the solve's log is identical to b24's): shmup5 16 of 16 within 2.7e-16 to 1.1e-15 relative (all four
  blocks, both product forms); diamond_patch 12 of 12 within 6.2e-15 to 1.2e-13.
- **Cost per call** (diamond_patch, A100, CUSKY_ZSP_TIMING=1): 77 ms against BRISK's 257 ms on 7 threads: the DGEMM
  45 ms, the uploads of R 15 ms, the download 11 ms, the T kernel 5 ms. cuBLAS's DGEMM runs at 7.4-7.5 TF/s on these
  A100 nodes at every order tried, odd or padded (tools/gemm_bench.cu; results/gemm_bench_a100.txt); the H200 ran the
  same products at about 43 TF/s in round 1. A padded leading dimension (CUSKY_ZSP_LDPAD=1) changes nothing.
- shmup5's calls (order 1,860, four blocks from a parallel loop) cost 6.3 ms, 3.9 of it the two 28 MB transfers,
  copied on one thread inside the loop: 16.2 s against 28.4 s.

### The GPU assembly of large blocks (gpu/cusky_asm.cu, b26-b28)

- In a block above order 2,048 the light constraints (up to 16 rows) read X[:, R_a] and T_a from global memory instead
  of shared memory (the same sums in the same order); only constraints with more rows take the GEMM route, and the
  block is declined only past CUSKY_ASM_BIGHEAVY (64 × 4,096²) product entries an assembly.
- In such a block the pair of a light and a heavy constraint is computed from the heavy one's product (its n × n
  X A Z⁻¹ is formed anyway; the light one has about two entries to read), not from the light side: one thread had
  run 38,000 steps per light constraint for diamond_patch's 19,167-entry constraint.
- The row kernel (T_a = A_a Z⁻¹ on a's rows) runs over (constraint, chunk of 128 columns) instead of one block per
  constraint: the same operations per element, so every instance's assembly is bit for bit as before; diamond_patch's
  19,167-entry constraint had made it 0.57 s an assembly.
- **Probe** (CUSKY_ASM_PROBE, BRISK's M against the GPU's at assemblies 1, 2, 10, 25): max |ΔM| 4e-16 to 9e-14, no
  entry above 1e-6 in |ΔM_ij|/√(M_ii M_jj).
- diamond_patch's assembly: 0.13 s on the GPU (X and Z⁻¹ uploads 0.05 s, kernels 0.08 s) against 1.0-2.2 s on 7 CPU
  threads (the node's other load moves BRISK's time).
- **The cost rule for large blocks** (CUSKY_GPUASM_LARGEN 4,096, CUSKY_GPUASM_LARGEDIV 5): the threshold is divided by 5
  when a block of order ≥ 4,096 has an estimate. BRISK's estimate prices its sparse routes in flops, and on the
  campaign's CPU reference they ran at 2-85 GF/s on blocks of order ≥ 4,096 (G60_mb/G60mc 2.0, biomedP 2.0,
  diamond_patch 85) against 115-820 GF/s on smaller blocks: the n × n gather arrays leave every cache. Of the PLATO
  instances it moves only diamond_patch (3.5e10); G60_mb, G60mc and biomedP estimate 6e8 or less.

### The end phase's and the postsolve's direct LAPACK calls (b27)

BRISK runs OpenBLAS on one thread; a few routines call LAPACK directly at the block's order: sqrt_restore (X^{1/2} by
dsyrk, the trial Choleskys), polish_xmetric (Z⁻¹ by dpotrf and dpotri) and the postsolve (the recovery's Cholesky
ladder chol_reg, the λ_min ladders of ps_lammin, the recovery's triangular solves, products and rank-k updates: 16
call sites, rewritten as "GPU if the layer takes it, else the same call"). A GPU syrk (lower triangle, written back as
BLAS leaves it) joins the dense layer. diamond_patch: sqrt_restore 11.9 → 3.9 s; biomedP: postsolve 12.7 → 8.0 s.

### Presolve's sort (b27; tools/apply_cpu_hooks.py, CUSKY_CPUFAST in the cuSKY build, CUSKY_SORT=0 restores qsort)

sp_from_entries sorted a rebuilt matrix's entries with qsort, which glibc 2.28 runs as a stable merge sort; two
counting passes (by row, then by column) give the same order, so duplicate entries are summed in the same order.
- **Equivalence** (CPU node, 12 cores per run, CUSKY_GPU=0; results/equiv_b27/): biomedP, shmup5, rose15, hand, neu2c,
  yalsdp and mater-6 give logs identical to BRISK's reference (bin/brisk-ref-b6) with the counting sort and with qsort.
- biomedP's facial reduction 18.2 → 5.0 s (presolve 23.3 → 10.1 s); hand's 0.92 → 0.26 s.

### A policy option: the matrix-free attempt priced with the device (CUSKY_MFTRY_GPU=1; tools/apply_policy_hooks.py)

BRISK's rule tries the matrix-free method first when its estimate times 3.5 is below the factored method's, whose
m³/3 term is priced at a reference 6e9 flop/s. With the option, and when the dense Schur complement would be factored
on the device (cusky_gpu_fits: switch, threshold, free memory), that term is priced at CUSKY_MFTRY_RATE (default 1e13
flop/s). On PLATO the attempt runs on theta12, theta102, theta123 and neosfbr30e8 and fails on all four (the
interior-point result is returned each time); the priced rule declines it on all four for any rate above 1.3e12.
theta12 (A100, b27): 18.0 → 10.1 s, OPTIMAL in 8 iterations either way; the log says why the attempt was not made.
A change of BRISK's policy: reported apart from the unchanged-policy variants.

### Same node, same configuration otherwise (A100, 7 threads; results/b27_test/, results/b29_test/)

| instance | round-1 candidate (b24, = b22 + timers) | round 2 (b27) | status, iterations |
|---|---|---|---|
| diamond_patch | 340.9 s | 154.5 s; b29 128.7 s (another node) | REDUCED 7.5e-7, 72 → REDUCED 1.2e-7, 70 |
| biomedP | 217.7 s | 167.7 s | OPTIMAL, 41 → 31 |
| shmup5 | 116.8 s | 105.4 s | OPTIMAL, 120 → 125 |

(b24 on the zsp_measure node: diamond_patch 258.9 s, shmup5 115.5 s: the gpu_test nodes are shared and differ by up to
1.3× in BRISK's CPU time; only same-node pairs are compared.)

### The CUDA start-up (tools/init_bench.cu; results/init_bench_a100.txt)

On an A100 node the first CUDA call takes 170-190 ms (the driver), a cuBLAS handle 14 ms, the first DGEMM 28 ms and the
first potrf 6 ms (their kernels load), two 64 MB pinned buffers 38 ms. In the H200 campaign BRISK's "solver setup"
grew from about 0.07 s to 0.8-1.1 s wherever the stage-2 backend started, and six short instances lost about 0.5 s
each (e_moment_stable 0.63 → 1.39 s, biggs, spar060, taha1b, Bex2_1_5, Bst_jcbpaf2: Schur orders of 1,100-1,900,
where the device cannot pay its start). The H200 round-2 job measures the same steps on the H200.

### The round-2 configuration over the benchmark (A100 node, 8 cores, b29; results/stage4_full_a100/b29_best2/)

The 72 instances the A100 holds (theta123 needs the H200), each compared with the 12-core CPU campaign's log by
bench/compare_result.py: **68 same status**, 3 better (biomedP REDUCED → OPTIMAL, diamond_patch NUMERICAL DIFFICULTIES
→ REDUCED, foot REDUCED → OPTIMAL), and swissroll, NUMERICAL DIFFICULTIES in both with its objective spread of 6e-3
(as in every variant so far). inc_1200 keeps BRISK's status here (REDUCED; round 1's A100 pass had it at ND).

### The dispatch of small Schur complements (b30, CUSKY_GPU_SOFTM=3000; results/softm_test/)

Below order 3,000 the dense Schur complement stays on the CPU unless the GPU assembly takes it (its cost rule needs M
on the device: NH3 and H3O+, order 2,964). Same A100 node and 7 cores, the round-2 configuration with and without the
rule, against BRISK, on the 16 PLATO instances of order 1,000-3,000: every status the same as without the rule or as
BRISK's (foot: OPTIMAL with M on the GPU, REDUCED, BRISK's own, without); times within the node's noise (±0.3 s on the
short ones; buck5 36.5 → 35.4 s), as expected where the device starts in about 0.26 s. The H200, where the start
costs about 0.8 s, decides: round 2 runs the candidate with and without it (bench/plato_h200_r2.conf: best2, best2s).

### Aop_ZR0X on the threads (b31; tools/apply_cpu_hooks.py)

The infeasible-start loop's A(Z⁻¹ R0 X) on the constraints' union pattern ran on one thread (8 % of a gdb-sampled
round-2 run of diamond_patch, results/sample_diamond_b29/). Each pattern entry writes its own element of G with the
same sum in the same order, so the loop runs on the threads with the same bits. diamond_patch, same A100 node, round-2
configuration: 118.5 and 118.2 s (b30) → 110.8 and 110.9 s (b31), logs identical; CPU path (CUSKY_GPU=0) identical to
BRISK's reference (results/equiv_b31/). The H200 round 2 runs b31.

## The H200 PLATO campaign, round 2 (2026-11-13 15:17-18:20; results/plato_h200_r2/, bench/plato_h200_r2.sh)

One H200 node (holygpu8a12203, GPU bus DD:00.0, unit tests pass), 12 cores on the GPU's NUMA node, one instance at a
time, the 73 instances of round 1 from the same inputs; instances under 100 s in the CPU campaign three times (medians).
Variants: **ref** (BRISK 1.6.5, bin/brisk-ref-b6); **best2** (b31: round 1's candidate plus the sparse-Z products, the
large-block assembly, the end phase and postsolve on the device, presolve's sort, Aop_ZR0X on the threads, and the b23
Lanczos step lengths, which round 1 did not run; `-mixed 0`); **best2s** (best2 with CUSKY_GPU_SOFTM=3000);
**best2_mfg** (best2 with CUSKY_MFTRY_GPU=1, a policy option, on the four instances with a matrix-free first attempt).

**The reference's first runs were slowed.** Phase A (BRISK's first runs, 15:17-16:44) ran while the node was
intermittently loaded: inc_1200 98.1 s against 55.6 s in its repeats, vibra5 65.8 against 47.2, mater-6 7.6 against 3.7.
The candidates' first runs (from 16:45) match their repeats within 2 %. The ten instances run once therefore carry
inflated reference times (AlH 577 s, round 1 326 s). On the 63 repeated instances, round 1's node and this one agree
within 2 % (median ratio 0.99), so the table uses round 1's reference times for those ten (tools/combine_ref.py; marked *).

| variant | sum of times | shifted geometric mean (shift 10 s) | OPTIMAL / REDUCED / ND | same status as ref |
|---|---|---|---|---|
| ref (BRISK 1.6.5) | 4,182.2 s | 14.15 s | 64 / 7 / 2 | |
| round 1's candidate (b22) | 1,255.0 s (3.33×) | 9.46 s (1.49×) | 64 / 7 / 2 | 73 of 73 |
| **best2** (b31) | **993.8 s (4.21×)** | **8.56 s (1.65×)** | 65 / 6 / 2 | 70 of 73 |
| best2s (b31, SOFTM 3000) | 994.2 s (4.21×) | 8.54 s (1.66×) | 66 / 5 / 2 | 69 of 73 |

| instance | ref s | b22 s | best2 s | best2 vs ref | status (ref, best2) |
|---|---|---|---|---|---|
| theta123 | 1522.6* | 70.0 | 70.2 | 21.7× | OPT, OPT |
| biomedP | 594.8* | 154.2 | 101.7 | 5.8× | RED, **OPT** |
| AlH | 325.8* | 45.1 | 42.3 | 7.7× | OPT, OPT |
| diamond_patch | 261.9* | 191.8 | 72.8 | 3.6× | ND, **RED** |
| G60_mb | 199.6* | 66.8 | 53.7 | 3.7× | OPT, OPT |
| G60mc | 199.1* | 66.6 | 53.4 | 3.7× | OPT, OPT |
| theta102 | 166.4* | 36.5 | 35.2 | 4.7× | OPT, OPT |
| neosfbr30e8 | 156.7* | 64.1 | 62.5 | 2.5× | OPT, OPT |
| NH4+ | 100.9* | 39.2 | 36.4 | 2.8× | RED, RED |
| shmup5 | 97.1* | 91.5 | 70.5 | 1.4× | OPT, OPT |
| inc_1200 | 55.6 | 28.2 | 25.3 | 2.2× | RED, **ND** |
| vibra5 | 47.2 | 32.8 | 26.8 | 1.8× | OPT, OPT |
| trto5 | 22.4 | 15.0 | 12.6 | 1.8× | OPT, OPT |
| foot | 19.3 | 14.2 | 10.0 | 1.9× | RED, RED (best2s: OPT) |
| G40_mb | 15.8 | 7.1 | 5.4 | 2.9× | OPT, OPT |

(The full table: results/plato_h200_r2/summary.md; the reference corrected as above: `python3 tools/combine_ref.py`.)

- **Statuses.** Two better (biomedP REDUCED → OPTIMAL, diamond_patch ND → REDUCED), one worse: inc_1200 REDUCED
  (6.7e-8) → ND (1.0e-6, at the 1e-6 boundary). inc_1200 is rounding-sensitive under the GPU paths: of 12 earlier
  GPU-path runs, 10 ended REDUCED (1.4e-8 to 3.9e-7) and two ND (A100 b21 and b22, 1.9e-6); BRISK's CPU runs give 6.7e-8
  every time. Here the method ends at a slightly better point than BRISK's (score 6.7e-6 against 9.3e-6), but the
  square-root-metric polish gains little from it (to 6.5e-6; BRISK's to 6.8e-7), and the returned pre-polish point is
  at 1.0e-6. best2s also moves foot to OPTIMAL (M on the CPU below order 3,000: BRISK's own factorization).
- **Determinism.** Every repeat is identical to its first run apart from times: 126 comparisons for each of ref,
  best2 and best2s.
- **The independent original-data check** (bench/check_plato_r2.sbatch, tools/check_tally.py; results/plato_h200_r2/
  check/): ref 71 of 71 agree with their logs; best2 and best2s 70 of 71; best2_mfg 4 of 4. No instance's
  recomputed error exceeds ten times BRISK's (and 1e-8) except inc_1200's (the ND above). The one disagreement,
  biomedP's complementarity (log -1.8e-10, recomputed 2.4e-9), comes from BRISK's own measurement:
  ps_measure_xc adds the 42 million products of the 6,514-block in sequence, and this point's dual is large
  (sum of |X_ij Z_ij| 1.3e10 against 7.3e7 at BRISK's point). tools/xz_order.py reproduces the log's value with the
  sequential sum in BRISK's order (-1.846e-10) and gives 2.376e-9 correctly rounded. biomedP's OPTIMAL holds (2.4e-9).
- **The policy option** (CUSKY_MFTRY_GPU=1) takes the same choice as round 1's `-mftry 0` on the four instances, with
  the same times: theta123 51.3 s, theta102 11.9 s, theta12 4.7 s, neosfbr30e8 19.6 s, all OPTIMAL.
- **SOFTM** (best2s) makes no net difference (994.2 against 993.8 s). It helps where no other path starts CUDA
  (e_moment_stable 1.4 → 0.6 s, neu1 0.3 → 0.2 s), but not on biggs, spar060 and taha1b: with M left on the CPU,
  BRISK's own potrf of M (order 1,643-1,891) passes through the dense offload hook (CUSKY_DENSE_MINN 1024), which
  starts CUDA anyway. Fixed in b32 (the cold start, below).

### What the round-2 node measured (results/plato_h200_r2/init_bench.txt, gemm_bench.txt)

- **CUDA's start-up:** cudaGetDeviceCount 685-692 ms (A100 nodes 171-193 ms), the first DGEMM 40-57 ms, the pinned
  staging buffers 46 ms: about 0.8 s, paid by any run that touches the device.
- **cuBLAS DGEMM by order:** 42.2 TF/s at 5,477 and 43.5 at 6,513, but 63.4 at 5,504, 64.8 at 6,528 and 63.2 at
  4,096 (multiples of 128). The A100 slices show no such effect.

### Padding on the H200 (tools/pad_bench.cu, bench/pad_h200.sbatch; results/pad_bench/h200-60371192.out)

Five layouts per operation and order: the leading dimension n (cuSKY now), rounded up to a multiple of 8, 32 or 128
doubles, and the order itself rounded up to a multiple of 128 (zero/identity padding). Rates count the flops of order n.

| operation, order | lda = n | lda multiple of 8 | of 32 | of 128 | order multiple of 128 |
|---|---|---|---|---|---|
| potrf 90,020 (theta123's M) | 46.6 TF/s | 46.5 | 47.0 | 47.0 | 47.0 |
| potrf 37,467 (theta102) | 38.3 | 41.8 | 41.7 | 41.6 | 44.8 |
| potrf 25,201 (neosfbr30e8) | 36.3 | 38.3 | 40.1 | 39.5 | 42.9 |
| potrf 7,001 (G60) | 17.9 | 18.4 | 18.4 | 18.4 | 21.9 |
| gemm 1,450 (AlH's blocks) | 27.6 | 44.2 | 44.5 | 44.6 | 42.5 |
| gemm 3,721 (shmup5's sparse-Z products) | 38.8 | 43.4 | 44.2 | 44.8 | 56.2 |
| gemm 5,477 (diamond_patch's) | 41.8 | 44.8 | 47.1 | 47.1 | 60.8 |
| gemm 6,514 (biomedP) | 55.1 | 59.2 | 61.9 | 61.8 | 61.0 |
| syrk 6,514 | 44.6 | 53.5 | 54.5 | 54.7 | 54.1 |
| trsm 6,514 | 22.6 | 27.5 | 27.4 | 29.1 | 23.0 |

- **theta123's factorization is at the device's rate:** cuSOLVER's potrf runs at 46.5-47.0 TF/s at m = 90,020
  whatever the layout. Its 42 s of chol/solve on the H200 cannot be cut by padding, only by fewer factorizations.
- **Where padding pays,** the gains are small in the campaign's terms: the order padded to a multiple of 128 would
  take the sparse-Z products' DGEMM from 38.8 to 56.2 TF/s on shmup5 (2,564 products: about 2 s) and from 41.8 to
  60.8 on diamond_patch (452: about 1 s); the leading dimension alone, about a third of that (CUSKY_ZSP_LDPAD=1, an
  existing switch, pads it to a multiple of 32); theta102's and neosfbr30e8's factorizations about 0.5 s each. In all
  about 3-5 s of round 2's 994 s. Not taken into the final campaign (its configuration was fixed first); a measured
  option for later.
- **CUDA's start-up on another H200 node** (holygpu8a12603, persistence mode enabled): cudaGetDeviceCount 646-666 ms,
  so the cost does not come from persistence being off. Eager module loading (CUDA_MODULE_LOADING=EAGER) makes the
  first cublasCreate take 3.3 s: the default lazy loading is the right one.

### Where the short instances still lose (round 2, best2s against ref, H200)

- **CUDA's start-up for nothing:** biggs +0.55 s, spar060 +0.48, taha1b +0.58, NH2 +0.86, BH2 +0.40, CH2 +0.50,
  1et.2048 +0.93, shmup4 +0.37. In each, two to 28 dense calls of order 1,024-2,048 (at most 5e10 flops in the run)
  started CUDA (0.8 s).
- **The scope timers' lock:** every timed call took one global mutex; with 12 threads timing hundreds of thousands
  of small calls in parallel regions, that cost 0.14 s on mater-6 (1.3 million calls), 0.28 s on chs_5000 (0.9
  million) and 0.15 s on ros_2000 (0.4 million; its iterations are identical to BRISK's, 0.026 s against 0.017 s each).

## Stage 5: the short instances and failure handling (b32, b33; 2026-11-13 evening)

### The dense offload's cold start (gpu/cusky_dn.cu, CUSKY_DN_COLDFLOPS)

While no cuSKY part has started CUDA in the process (the Schur backend and the GPU assembly call cusky_cuda_warm when
they do), a dense call is left to BRISK's CPU code until the work so left reaches CUSKY_DN_COLDFLOPS; then the layer
starts CUDA and takes the calls as before. The choice depends only on the sequence of calls (runs stay deterministic:
three repeats identical, results/b32_test/). The threshold: most such calls are BRISK's own potrf of the Schur
complement (order 1,000-2,000), measured at about 4e10 flops/s on 7 A100-node cores (vibra4 left entirely to the CPU,
96 calls and 5.5e10 flops, cost 1.08 s more than b31); round 2's H200 runs used at most 4.9e10 flops of such calls on
the instances the device does not help (BH2) and at least 2.2e11 on those it helps (buck5). b32 took 2e11 (the
GPU-helped mid-size instances lost 0.5-0.65 s on the A100), 1e11 halved that, **b33 takes 6e10**.

b33 against b31 and BRISK, same A100 node and 7 cores, round 2's best2s configuration (results/b33_time/):

| instance | BRISK s | b31 s | b33 s | b33's cold start |
|---|---|---|---|---|
| biggs | 0.687 | 0.801 | 0.649 | 20 calls, 4.0e10 flops; CUDA not started |
| spar060-020-1_LS | 0.503 | 0.733 | 0.498 | 17 calls, 3.8e10 flops; CUDA not started |
| taha1b | 1.254 | 1.496 | 1.243 | 18 calls, 2.7e10 flops; CUDA not started |
| ros_2000 | 0.437 | 0.511 | 0.442 | (the scope timers, below) |
| chs_5000 | 3.008 | 3.113 | 2.993 | (the scope timers) |
| BH2 | 18.147 | 18.299 | 18.117 | 28 calls, 4.9e10 flops; CUDA not started |
| NH2 | 18.215 | 18.596 | 18.361 | 3 calls; CUDA not started |
| 1et.2048 | 7.054 | 7.107 | 7.022 | 3 calls; CUDA not started |
| shmup4 | 12.668 | 12.343 | 12.034 | 2 calls; CUDA not started |
| G48_mb | 11.380 | 9.257 | 8.662 | 4 calls; CUDA not started |
| vibra4 | 7.891 | 7.002 | 7.926 | 96 calls, 5.5e10 flops; CUDA not started |
| buck5 | 36.693 | 34.426 | 35.292 | 37 calls, 5.9e10 flops, then CUDA |
| hand | 6.636 | 2.767 | 3.065 | 16 calls, 5.7e10 flops, then CUDA |
| foot | 21.808 | 10.587 | 10.107 | 5 calls, 2.2e10 flops, then CUDA |
| rendl1_2000_1e-6 | 11.932 | 5.162 | 5.044 | 6 calls, 4.8e10 flops, then CUDA |
| G40_mb | 14.329 | 6.055 | 6.047 | 6 calls, 4.8e10 flops, then CUDA |
| tiger_texture | 15.485 | 10.106 | 10.567 | 38 calls, 5.9e10 flops, then CUDA |

Every small instance is back at BRISK's time or below. The price is on the A100 node, where CUDA starts in 0.26 s:
vibra4 gives up its GPU gain (back to BRISK's time), buck5 +0.9 s, tiger_texture +0.5 s, hand +0.3 s against b31.
Where CUDA's start costs 0.8 s (the H200 nodes) the small instances gain about three times as much; the final
campaign measures it there.

### Lock-free scope timers (gpu/cusky_prof.c)

Each thread accumulates into its own block (allocated once, registered in a list, summed at exit): a timed call takes
no lock. ros_2000 0.511 → 0.442 s, mater-6 3.951 → 3.878 s, chs_5000 3.113 → 2.993 s (b31 → b33, same node).

### Failure handling of the round-2 paths (b33; results/harden_b33/, results/nodev_b33/)

- **The GPU assembly** reported a CUDA error and returned nothing, and its eight cuBLAS calls were not checked: a
  device failure mid-assembly would have left a partly assembled M on the device for the factorization. Now the block,
  LP and zeroing functions return a status; on a failure gpuasm_try prints "[cuSKY GPU assembly: device failure:
  BRISK's CPU assembly from here on]", releases the GPU assembly and returns 0, and BRISK assembles this M (the host M
  zeroed by the wrapper) and every later one. A device that is broken for good then stops the run at the backend's
  next call with a clear message (stage 2's design: no factor exists on the host).
- **The Lanczos operator** aborted the run on any device error. It now returns 0, and the Lanczos loop applies BRISK's
  CPU operator (which writes all of its output from its own copy of the input) for that application and the rest of
  the run; the layer goes off at the end of that Lanczos run.
- **Injection switches:** CUSKY_DN_INJECT=k (the k-th device operation of the dense offload fails, any kind) and
  CUSKY_ASM_INJECT=k (the k-th block assembly fails).
- **No device** (CPU node, results/nodev_b33/): b33 with round 2's whole configuration and CUDA_VISIBLE_DEVICES empty
  gives BRISK's logs line for line on all 11 instances tried (biggs, hand, vibra4, G40_mb, rendl1, foot, trto5, NH3,
  inc_1200, shmup5, diamond_patch: every new path's hook declines), and so does CUSKY_GPU=0. Both sides run `-mixed 0`:
  the flag changes BRISK's own CPU factorizations, so the comparison must match it (the first attempt of this test, on
  the A100 node against BRISK's default, showed differences from the first factorization for that reason only).
- **Injected failures** (A100, round 2's best2s configuration; results/harden_b33/):

| instance | injection | what happened | status (BRISK's) | iterations (BRISK's) |
|---|---|---|---|---|
| G40_mb | CUSKY_DN_INJECT=1 | the first gemm fails: the layer goes off | OPTIMAL (OPTIMAL) | 17 (17) |
| G40_mb | CUSKY_DN_INJECT=40 | a Lanczos application fails: BRISK's CPU operator | OPTIMAL (OPTIMAL) | 17 (17) |
| G40_mb | CUSKY_DN_INJECT=400 | the same, later; run twice: identical logs | OPTIMAL (OPTIMAL) | 17 (17) |
| hand | CUSKY_DN_INJECT=100 | a Lanczos application fails | OPTIMAL (OPTIMAL) | 15 (15) |
| rendl1_2000_1e-6 | CUSKY_DN_INJECT=250 | a Lanczos application fails | OPTIMAL (OPTIMAL) | 19 (19) |
| trto5 | CUSKY_DN_INJECT=150 | a Lanczos application fails | OPTIMAL (OPTIMAL) | 99 (98) |
| inc_1200 | CUSKY_DN_INJECT=300 | a Lanczos application fails; the first solve ends at 1.5e-5, BRISK's re-solve returns 7.3e-7 | REDUCED (REDUCED, 6.7e-8) | 61 (32) |
| NH3 | CUSKY_ASM_INJECT=1 | the first block assembly fails: BRISK's CPU assembly from the first M | OPTIMAL (OPTIMAL), BRISK's objective | 17 (17) |
| NH3 | CUSKY_ASM_INJECT=8 | the eighth fails: BRISK's CPU assembly from there | OPTIMAL (OPTIMAL), BRISK's objective | 17 (17) |

  Every injected run ends in BRISK's status class. inc_1200, the rounding-sensitive instance of round 2, takes a
  re-solve after the switch to the CPU operator (100.6 s against BRISK's 60.1 s) and returns a reduced-accuracy point
  whose objective differs from BRISK's by 2.1e-5 relative (its errors: 7.3e-7 against BRISK's 6.7e-8).
- Unit tests of the backend: 0 failures (bin/test_backend-b33).

### The candidate over the benchmark on the A100 (b33, the final campaign's configuration; results/stage4_full_a100/b33_cand/)

The 72 instances the A100 holds, round 2's best2s configuration with b33 (`-mixed 0`), each compared with the 12-core
CPU campaign's log (bench/compare_result.py): **69 same status**, 2 better (biomedP REDUCED → OPTIMAL at 2.0e-9,
diamond_patch NUMERICAL DIFFICULTIES → REDUCED at 1.2e-7), and swissroll NUMERICAL DIFFICULTIES in both (flagged only
for its objective spread of 6.1e-3, as in every variant so far). inc_1200 keeps BRISK's REDUCED here (it was ND on
round 2's H200 run of b31), and foot BRISK's REDUCED (OPTIMAL in b29's pass): both are rounding-sensitive.

## The final H200 PLATO campaign (2026-11-13 20:23 to 2026-11-14 02:22; results/plato_h200_final/, bench/plato_h200_final.sh)

One H200 node (holygpu8a12603, GPU bus DD:00.0, persistence on; backend unit tests 0 failures), 12 cores on the GPU's
NUMA node (64-75), one run at a time, all 73 runnable instances. BRISK 1.6.5 (bin/brisk-ref-b6, its default flags)
against the candidate (bin/cusky-b33 with `-mixed 0` and bench/plato_h200_final.conf: the Schur backend from order
3,000, the GPU assembly by BRISK's cost estimate with M on the device only, the dense offload from order 1,024 with the
cold start, the sparse-Z products; BRISK's policies unchanged), at BRISK's default tolerance (1e-8) and at `-acc low`
(1e-6). For each instance the four variants ran back to back (ref8, cand8, ref6, cand6), so both sides met the same
node; every instance ran twice per variant and the 63 under 100 s in the CPU campaign three times; times are medians.
860 runs in 358 min. The first runs wrote X, y and Z for the independent check. Summary: results/plato_h200_final/
summary_final.md (bench/summarize_final.py).

| accuracy | BRISK: sum, shifted geometric mean (10 s) | cuSKY | cuSKY's gain (sum, SGM) | OPTIMAL / REDUCED / ND, BRISK → cuSKY | same status |
|---|---|---|---|---|---|
| 1e-8 (BRISK's default) | 4,133.8 s, 14.14 s | **990.0 s, 8.57 s** | **4.18×, 1.65×** | 64/7/2 → 66/5/2 | 69 of 73 (3 better, 1 worse) |
| 1e-6 (`-acc low`) | 2,927.2 s, 11.57 s | **800.6 s, 7.23 s** | **3.66×, 1.60×** | 70/3/0 → 70/3/0 | 73 of 73 |
| 1e-8, with the policy option on its 4 instances | | 895.6 s, 7.98 s | 4.62×, 1.77× | | |
| 1e-6, with the policy option on its 4 instances | | 681.3 s, 6.56 s | 4.30×, 1.76× | | |

The instances over 10 s at 1e-8 (all 73: summary_final.md):

| instance | BRISK 1e-8 s | cuSKY 1e-8 s | gain | status | BRISK 1e-6 s | cuSKY 1e-6 s | gain | status |
|---|---|---|---|---|---|---|---|---|
| theta123 | 1486.6 | 68.5 | 21.72× | OPT, OPT | 1131.0 | 85.5 | 13.22× | OPT, OPT |
| biomedP | 585.5 | 95.3 | 6.14× | RED, **OPT** | 198.8 | 53.0 | 3.75× | OPT, OPT |
| AlH | 323.8 | 42.4 | 7.64× | OPT, OPT | 217.7 | 30.6 | 7.12× | OPT, OPT |
| diamond_patch | 260.1 | 74.0 | 3.52× | ND, **RED** | 194.6 | 72.3 | 2.69× | OPT, OPT |
| G60_mb | 199.2 | 53.3 | 3.74× | OPT, OPT | 179.6 | 44.1 | 4.07× | OPT, OPT |
| G60mc | 198.9 | 53.2 | 3.74× | OPT, OPT | 180.4 | 44.0 | 4.10× | OPT, OPT |
| theta102 | 165.9 | 35.8 | 4.64× | OPT, OPT | 129.8 | 28.6 | 4.53× | OPT, OPT |
| neosfbr30e8 | 157.2 | 62.3 | 2.53× | OPT, OPT | 143.6 | 59.7 | 2.41× | OPT, OPT |
| NH4+ | 101.0 | 35.9 | 2.81× | RED, RED | 71.1 | 21.6 | 3.29× | OPT, OPT |
| shmup5 | 97.8 | 70.8 | 1.38× | OPT, OPT | 33.6 | 28.5 | 1.18× | OPT, OPT |
| inc_1200 | 55.6 | 25.7 | 2.17× | RED, **ND** | 41.5 | 17.9 | 2.32× | OPT, OPT |
| vibra5 | 47.1 | 26.9 | 1.75× | OPT, OPT | 34.6 | 24.2 | 1.43× | OPT, OPT |
| buck5 | 32.1 | 32.1 | 1.00× | OPT, OPT | 22.1 | 21.6 | 1.02× | RED, RED |
| theta12 | 27.3 | 13.0 | 2.09× | OPT, OPT | 32.6 | 18.6 | 1.75× | OPT, OPT |
| NH3 | 26.4 | 14.1 | 1.88× | OPT, OPT | 21.4 | 11.5 | 1.86× | OPT, OPT |
| swissroll | 25.1 | 25.9 | 0.97× | ND, ND | 25.3 | 25.8 | 0.98× | RED, RED |
| H3O+ | 24.1 | 13.4 | 1.80× | OPT, OPT | 22.1 | 12.0 | 1.84× | OPT, OPT |
| fap09 | 23.8 | 5.5 | 4.32× | OPT, OPT | 19.4 | 5.1 | 3.83× | OPT, OPT |
| trto5 | 22.4 | 12.8 | 1.76× | OPT, OPT | 6.9 | 6.7 | 1.03× | OPT, OPT |
| foot | 19.3 | 12.7 | 1.52× | RED, **OPT** | 13.8 | 7.2 | 1.91× | OPT, OPT |
| G40_mb | 15.8 | 5.8 | 2.74× | OPT, OPT | 14.4 | 5.4 | 2.65× | OPT, OPT |
| tiger_texture | 15.5 | 10.4 | 1.49× | OPT, OPT | 9.7 | 8.3 | 1.18× | RED, RED |
| taha1c | 13.8 | 13.5 | 1.02× | OPT, OPT | 11.0 | 11.5 | 0.96× | OPT, OPT |
| NH2 | 12.4 | 12.4 | 1.00× | OPT, OPT | 6.9 | 6.8 | 1.02× | OPT, OPT |
| G48_mb | 12.2 | 9.6 | 1.27× | OPT, OPT | 12.1 | 9.7 | 1.25× | OPT, OPT |
| BH2 | 12.1 | 12.1 | 1.00× | OPT, OPT | 8.5 | 8.5 | 1.00× | OPT, OPT |
| broyden25 | 11.6 | 11.6 | 1.01× | OPT, OPT | 11.0 | 11.0 | 1.00× | OPT, OPT |
| sensor_1000 | 11.5 | 10.3 | 1.12× | OPT, OPT | 10.6 | 9.6 | 1.11× | OPT, OPT |
| shmup4 | 11.2 | 10.7 | 1.04× | RED, RED | 7.0 | 6.5 | 1.07× | OPT, OPT |
| 1tc.2048 | 10.3 | 9.9 | 1.04× | OPT, OPT | 9.9 | 9.9 | 1.00× | OPT, OPT |

- **Statuses.** At 1e-8, three better: biomedP REDUCED → OPTIMAL (1.5e-9), diamond_patch NUMERICAL DIFFICULTIES →
  REDUCED (1.3e-8; better by the DIMACS errors, but its objective is less accurate than BRISK's, see diamond_patch's
  objective below), foot REDUCED → OPTIMAL (7.4e-9; its M, order 2,208, stays on the CPU below order 3,000, as with
  round 2's best2s). One worse: inc_1200 REDUCED (6.7e-8) → NUMERICAL DIFFICULTIES (1.0e-6), the rounding-sensitive
  instance (the same on round 2's H200 run of b31; b33 on the A100 kept REDUCED). At 1e-6 every status is BRISK's.
- **The independent original-data check** (bench/check_plato_final.sbatch, tools/check_tally.py; results/
  plato_h200_final/check/; every first run's X, y and Z against the original .dat-s, 71 instances: hamming_9_5_6 and
  torusg3-15 have no SDPA input). BRISK: 71 of 71 agree with their logs at both accuracies; the policy option 4 of 4 at
  both. cuSKY at 1e-8: 70 of 71, the exception biomedP's complementarity (log −1.8e-10, recomputed 2.4e-9: BRISK's
  sequential sum in ps_measure_xc, as in round 2). At 1e-6: 68 of 71. foot and diamond_patch differ only in err1 at
  the 1e-12 level (log 5.4e-13 and 1.8e-12, recomputed 1.8e-14 and 2.3e-13). tiger_texture's complementarity is
  logged at 1.4e-6 and recomputed at 3.8e-7: tools/xz_order.py reproduces the logged value by summing in BRISK's order
  (1.42e-6) and gives 3.98e-7 correctly rounded (the sum of |X_q Z_q| is 2.2e12 against a result of about 3e-4;
  check/xz_order_tiger_texture.txt). BRISK's own 1e-6 point is overstated the same way (1.8e-6 logged, 6.6e-7
  correctly rounded) and passes only because the tally allows a factor of 3. In the three disagreements at 1e-6 the
  recomputed error is the smaller one; biomedP's (2.4e-9) is larger than its log's but within OPTIMAL's 1e-8, so its
  OPTIMAL holds. Against BRISK's recomputed errors, the candidate's exceed max(10 × BRISK's, 1e-8) only on
  inc_1200 at 1e-8 (1.008e-6 against 6.7e-8: its complementarity, just above 1e-6). The largest recomputed errors are
  swissroll's (BRISK 3.9e-6, cuSKY 2.5e-6).
- **Determinism.** 560 repeats identical to their first runs in status, iterations, both objectives (11 digits) and
  the six DIMACS errors, BRISK's and cuSKY's alike, on a node shared with other jobs.
- **The node was shared.** The 1-minute load before a run was 11.9 in the median (the run's own 12 threads), above 14
  before 240 of the 860 runs and up to 50.8. With the variants interleaved both sides met the same conditions, and the
  repeats of every instance over 10 s agree within 4.1 %. BRISK's ten longest instances agree with round 1's times
  within 1.6 % (theta123 2.4 % faster here), and the candidate's with round 2's best2s within 2.2 % (theta123: 68.5 s
  against 70.2 and 76.2 s in round 2's single runs of best2 and best2s).
- **Distribution.** At 1e-8, 31 instances are faster by more than 10 %, 39 within ±10 %, 3 slower by more than 10 %
  (Bex2_1_5 +0.64 s, Bst_jcbpaf2 +0.70 s, taha1a +0.50 s); at 1e-6, 27, 42 and 4 (the same and e_moment_quadknap
  +0.17 s).
- **The short instances.** The cold start holds on the H200: biggs, spar060, taha1b, BH2, CH2, NH2, 1et.2048 and
  vibra4 run at BRISK's time (0.99-1.00×; round 2 lost 0.4-0.9 s on most of them). What is left is the Schur
  backend's start at orders 3,002-3,214 (Bex2_1_5, Bst_jcbpaf2, taha1a, neu2c, e_moment_quadknap). Its setup, mostly
  CUDA's start, depended on the node: 0.45-0.55 s while the node was quiet (pass 2, 01:37-01:43, load 4-8) and
  0.9-1.3 s while other jobs loaded it (passes 1 and 3, load 14-50), against 0.3-0.7 s of factorization saved;
  BRISK's times did not move. In the quiet pass only Bex2_1_5 (+0.15 s) and Bst_jcbpaf2 (+0.24 s) lost, and
  e_moment_quadknap and neu2c gained; the medians of three take the busy passes. rose15 (order 3,860) gains 1.65×,
  swissroll (3,379) loses 0.8 s. A backend threshold near 3,500, or the dense offload's cold start extended to the
  backend, would remove these losses; neither is measured.
- **1e-6 slower than 1e-8 on the theta family** (theta123 85.5 against 68.5 s, theta12 18.6 against 13.0 s). At `-acc
  low` BRISK's matrix-free first attempt runs longer before giving way to the factored method (theta123: 2,027 CG
  steps against 866; 42.6 s against 19.6 s in BRISK, 45.8 s against 19.7 s in the candidate). On the CPU that pays:
  the factored phase then takes 6 iterations instead of 7 (chol/solve 1,441 → 1,064 s). On the GPU it saves 6.8 s of
  factorization for 26 s more of the attempt. The policy is BRISK's, unchanged; the policy option skips the attempt
  (theta123 41.1 s at 1e-6).
- **The policy option** (CUSKY_MFTRY_GPU=1, reported apart): neosfbr30e8 19.7 s, theta102 12.0 s, theta12 4.7 s,
  theta123 48.7 s at 1e-8 (17.2, 10.4, 4.5 and 41.1 s at 1e-6), all OPTIMAL, as in rounds 1 and 2.
- **diamond_patch's objective is not settled by its DIMACS errors** (tools/cross_bound.py, bench/cross_bound_diamond.sbatch;
  results/plato_h200_final/cross_bound/). The four returned objectives differ by up to 2.7e-4 relative although no
  point's largest DIMACS error exceeds 1.3e-6: BRISK 16.259850 (1e-8, ND at 1.3e-6) and 16.258781 (1e-6, OPTIMAL at
  3.2e-7), the candidate 16.256261 (1e-8, REDUCED at 1.3e-8) and 16.255384 (1e-6, OPTIMAL at 2.0e-8). Each primal
  point against each dual point on the original data, <C,X> − b'y = <Z,X> + y'(A(X) − b) with Z = C − A'y:
  - BRISK's 1e-8 dual slack has eigenvalues up to 2.4e6 (trace 1.2e7) while ‖b‖₁ = 1 and tr X ≈ 1,370. Every returned X
    has about 1,360 slightly negative eigenvalues (BRISK's 1e-8 point: λmin −2.1e-6, sum −5.9e-4; the candidate's:
    −2.6e-8 and −3.0e-6), and along them Z is large (about 1.7e4 on average for the candidate's), so they move <Z,X> by
    far more than the DIMACS error, which divides λmin(X) by 1 + ‖b‖₁ and does not weigh it by Z.
  - BRISK's 1e-8 dual point (computed λmin(Z) +4.8e-8) bounds the optimum from below at b'y = 16.259818 by weak
    duality. Not certified: the bound moves by λmin(Z) · tr X, and the worst-case rounding of λmin at ‖Z‖ = 2.4e6 is
    2.9e-6 (4e-3 in the bound); a typical rounding (about 5e-10) moves it by under 1e-6. With the bound, the candidate's
    primal values are 2.2e-4 (1e-8) and 2.7e-4 (1e-6) relative below the optimum, through <Z,X> alone (−3.6e-3 and
    −4.4e-3; the residual term is 3e-9); BRISK's 1e-6 value is 6.4e-5 below, its 1e-8 value 1.9e-6 above.
  - So on diamond_patch the candidate's smaller DIMACS errors (1.3e-8 against 1.3e-6) come with a less accurate
    objective than BRISK's: its ND → REDUCED counts as better by the accuracy contract (docs/ACCURACY.md), not by the
    objective. The contract's errors do not bound the objective's error on an instance whose dual slack is this large.
- **Against the PLATO page** (other machines and versions: indicative only; a result counts when its largest DIMACS
  error is at most 1e-6, recomputed on the original data where checked, else the log's: inc_1200 at 1e-8, 1.008e-6,
  does not count, tiger_texture at 1e-6 does). At 1e-8 cuSKY is faster than the page's fastest accurate code on 37 of
  71 instances, within 2× on 21 and more than 2× slower on 13; BRISK on this node: 31, 24 and 16 of 71. At 1e-6: 46,
  12 and 13 of 71 (BRISK 47, 7 and 17 of 71; taha1a, Bst_jcbpaf2 and Bex2_1_5, the short instances above, move from
  "faster" to "within 2×" against the page's BRISK times of 2-3 s, which the page rounds to whole seconds). The 13
  are cuLoRADS's low-rank instances (G60_mb, G60mc, NH4+, G48_mb, NH3, G40_mb: 1-2 s on the page), COPTPUB's
  (theta123, theta102, theta12 2 s; diamond_patch 8 s; biomedP 19 s; chs_5000 1 s) and hamming_9_5_6 (the page's
  BRISK 1 s, 2.0 s here for both).

## Where cuSKY stands (2026-11-14)

- **Stage 5's criterion is met.** The final campaign gives accuracy-qualified timings at 1e-8 and 1e-6 on all 73
  instances. Against BRISK on the same node: 4.18× in sum and 1.65× in shifted geometric mean at 1e-8, 3.66× and 1.60×
  at 1e-6, with BRISK's policies unchanged. Statuses are BRISK's on 69 of 73 at 1e-8 and 73 of 73 at 1e-6, the errors
  are recomputed independently on the original data (71 instances), and repeats are identical.
- **Where the gain comes from.** The dense Schur complement's factorization and solves on the device (theta123 1,487
  → 69 s, theta102 166 → 36 s, fap09 24 → 5.5 s), the GPU assembly (AlH's assembly 193 → 11 s, NH4+, biomedP),
  BRISK's dense block algebra and Lanczos step lengths on the device (G60_mb and G60mc: dense 138 → 16 s, step lengths
  15 → 5 s; AlH's dense 108 → 21 s), presolve (G60: 24 → 11 s; not split by part), and the sparse-Z products
  (diamond_patch, biomedP). Of the 43 instances under 10 s, 31 run within 10 % of BRISK's time, 9 faster and 3 slower: the cold start
  keeps CUDA unstarted where it cannot pay.
- **Known limits.**
  - inc_1200 at 1e-8 ends with numerical difficulties at 1.008e-6 (BRISK: REDUCED, 6.7e-8). It is rounding-sensitive
    under the GPU paths; b33 kept REDUCED on the A100.
  - diamond_patch's objective is 2.2e-4 below BRISK's dual bound although its DIMACS errors are smaller than BRISK's
    (above). The accuracy contract cannot see this.
  - Short instances with a Schur complement of order 3,000-3,400 lose up to 0.7 s to CUDA's start, which on a shared
    H200 node takes 0.45 s when the node is quiet and up to 1.3 s when it is loaded.
  - With BRISK's policies, the matrix-free first attempts on the theta family and neosfbr30e8 cost 8-45 s each on the
    CPU while the GPU would factor in seconds. The policy option removes them (4.62× and 1.77× at 1e-8) but changes
    BRISK's policy, so it is reported apart.
  - The low-rank and specially structured instances stay 2-30× slower than the page's fastest codes (cuLoRADS on G60,
    NH4+, NH3, G40_mb and G48_mb; COPTPUB on the theta family, diamond_patch and biomedP). An interior-point method
    with a dense Schur complement does not reach them; that is the portfolio question of stage 5.
- **Measured options not taken**, with their size: a backend threshold near order 3,500 or a backend cold start
  (removes the short instances' losses, under 3 s in total); order padding for the H200's DGEMM (3-5 s in total);
  Z⁻¹ on the device (diamond_patch 5 s, shmup5 1.6 s); a device-resident Lanczos factor; a parallel SDPA reader (about
  20 s in total, CPU only); the policy option (about 95 s at 1e-8).

## Correction (2026-11-15): the hamming_8_3_4 input of the 73-instance campaigns

Found while preparing the 75-instance comparison with cuLoRADS ([BENCHMARK_PLATO75.md](BENCHMARK_PLATO75.md), section 2). This note is appended; the numbers above are left as they were.

* **What was wrong.** The `.dat-s` conversions of the three DIMACS SeDuMi instances (hamming_8_3_4, hamming_9_5_6, torusg3-15) were made by `analysis/sedumi_to_sdpa.py`, which wrote F0 = c instead of F0 = −c. That turns min c'x into max c'x, a different problem.
* **Which campaign runs it affects.** Of the three, only hamming_8_3_4 was solved from its converted file in the 73-instance campaigns. Its optimum there is ≈ 0, not PLATO's −25.6.
* **What still holds.** BRISK and cuSKY solved the same file, so the comparison on that instance is still like for like. It is simply not PLATO's hamming_8_3_4. The instance takes about 1 s, so the totals and SGMs above are essentially unaffected.
* **The fix.** The 75-instance comparison reads the official DIMACS `.mat` files directly. BRISK 1.6.5's iteration table on the official hamming_8_3_4.mat equals PLATO's log, ending at −25.5999999984.
