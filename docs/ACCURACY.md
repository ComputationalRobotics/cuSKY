# cuSKY numerical and accuracy contract (stage 1)

## 1. What a run is judged by

- **Input and options.** These are BRISK 1.6.5's defaults as the CPU campaign ran them: `-threads 12 -v -timelimit 1800`,
  OMP_NUM_THREADS=12 and OPENBLAS_NUM_THREADS=1. The presolve, the method selection, the tolerances (tol 1e-8) and the
  re-solve rules are BRISK's.
- **Original data.** Every number below is measured on the problem as read. BRISK's postsolve undoes the presolve and
  prints the six DIMACS errors with Z = C − A'y. Its status classes follow its exit codes: OPTIMAL (0), SOLVED TO
  REDUCED ACCURACY (10, max error ≤ 1e-6), NUMERICAL DIFFICULTIES (14), TIME LIMIT (15), and the others.
- **Acceptance of a cuSKY run** against the reference CPU run of the same instance:
  1. The status class is the same, or better (OPTIMAL against REDUCED ACCURACY).
  2. The max |DIMACS error| is at most max(1e-8, 10 × the reference's).
  3. The two objectives agree to max(1e-7, 100 × the larger max |DIMACS error|), relative. Instances whose reference
     ends in NUMERICAL DIFFICULTIES (diamond_patch, swissroll, neu2) are compared by status only: their objective is
     not determined to that accuracy.
  4. On a fixed subset, tools/check_dimacs.py recomputes the six errors from the written X, y and Z with numpy alone.
     They must agree with the printed ones within a factor 3, or both be below 1e-13.
- **Reporting.** Each run reports the wall time to the returned point, the status, the max DIMACS error and its two
  pass counts (≤ 1e-6 and ≤ 1e-8). It also reports the iterations, any fallback to the CPU with its reason, and
  failures. The solver's internal tolerance is not reported as an achieved accuracy.

## 2. The linear system (stage 2)

- **The Schur system.** BRISK sets D = diag(M)^-1/2, factors H = D M D + ρI with ρ from its ladder, solves H u = D h
  and returns Δy = D u. The ladder starts at 0 or at the hint from the previous factorization. It moves to a floor of
  max(1e-15, m u) and multiplies by 100 per failure, for ten attempts. A factor whose smallest squared pivot is below
  pivtol is retried, unless ρ is at the floor already.
- **Refinement.** Every solve is refined by PCG against the unshifted, unscaled M, with the factor as preconditioner.
  That preconditioner is SPD: it is a Cholesky factor of an SPD matrix. The target is
  max(tol_rel, 1e-13) × |h|, or 1e-10 with an FP32 factor. The stall rules and best-iterate rule are BRISK's, and the
  true residual is recomputed at the end. An FP32 factor whose refinement fails these returns the next factorization
  to FP64 (`want_double`).
- **Where the arithmetic runs.** On the device: the Cholesky (cusolverDnXpotrf, FP64, or FP32 when BRISK's rule
  picks single precision), the triangular solves (cusolverDnXpotrs, cublasDtrsv) and the products with M
  (cublasDsymv on the upper copy, with M's diagonal swapped in). On the host: the assembly, D, the ladder, every
  decision, and the PCG scalars and vector updates.
- **No indefinite preconditioner** is used by any CG in cuSKY. BRISK's matrix-free method (mfipm.c) still runs on the
  CPU, unchanged, as BRISK's automatic first attempt on four instances. It is not ported. A port would need an SPD
  preconditioner by construction (PLAN.md).
- **Determinism.** cuBLAS atomics are disallowed (CUBLAS_ATOMICS_NOT_ALLOWED) and cuSOLVER runs in deterministic
  mode. With a fixed GPU model, driver and library, repeated runs must give identical logs apart from times. Runs on
  different GPUs or against the CPU agree only to rounding: iteration counts may differ by a few, and the acceptance
  rules of section 1 apply.
- **Failures.** With no device, or no room on it, a Schur complement takes BRISK's CPU path and the log says so. If
  there is no room for the FP32 factor, the solve stays in FP64. A device error during a solve stops the run with exit
  code 3 and a message, rather than falling back silently mid-solve. A NaN pivot counts as a failed factorization,
  and the ladder continues.

## 3. Checks that exist

| Check | Tool | Result |
|---|---|---|
| cuSKY with CUSKY_GPU=0 and BRISK built from the pristine source reproduce the campaign binary line for line (times removed) | bench/equiv_cpu.sbatch, bench/compare_logs.py | results/stage1_equiv/ |
| Backend entry points against LAPACK/BLAS (factor, pivots, solves, products, triangular solves, shift ladder, FP32, indefinite and NaN input) | tools/test_backend.cu unit | results/stage1_backend/ |
| The largest-memory path at m = 90,020 | tools/test_backend.cu dry | results/stage1_backend/ |
| Original-data DIMACS errors recomputed independently | tools/check_dimacs.py | results/stage2_*/ |
