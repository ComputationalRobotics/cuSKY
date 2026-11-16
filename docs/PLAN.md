# cuSKY plan, revised after Astra's review (2026-11-11)

cuSKY solves the 75 problems of Mittelmann's sparse-SDP benchmark (plato.asu.edu/ftp/sparse_sdp.html, 73 runnable;
prob_2_4_0/1 exist only as MATLAB generators) with BRISK 1.6.5's presolve, interior-point method and policies, and
moves to the GPU the numerical work that measurements show it accelerates. The CPU keeps everything else.

The plan of 2026-11-10 (`~/cuadmm-reviews/2026-11-10_brisk_gpu_plan/report/plan.pdf`) proposed a full port. Astra's
review asked for a gated project instead: a small backend change inside BRISK's control flow first, then only the
ports that real measurements justify. This file is that gated plan.

## 1. Decisions taken from the review

| Review finding | Decision | Where |
|---|---|---|
| Indefinite preconditioner with ordinary PCG (critical) | No CG in cuSKY uses an indefinite preconditioner. Stage 2's only PCG is BRISK's refinement, preconditioned by a Cholesky factor of D M D + ρI, which is SPD. If the matrix-free method is ever ported, its preconditioner must be SPD by construction: negative spectral corrections dropped or shifted. Its iteration counts must then be measured again. | ACCURACY.md, section 2 |
| A 65 GB M fitting does not show the whole path fits (critical) | One FP64 m×m array holds M in the strict upper triangle plus a diagonal vector, and the factor in the lower triangle. That is BRISK's own host layout. The shift ladder re-loads from the upper copy, and products with M read it. The FP32 factor, used only when BRISK's rule picks single precision, adds 4m² bytes. A dry run at m = 90,020 executes every step and reports peak device memory. | gpu/cusky_dense.cu, tools/test_backend.cu |
| "More tangent pairs give the exact M" is false | Withdrawn. With the bulk Gram matrix diagonalized, P_all = M + diag(H0) − H0. Adding pairs is not monotone, and a switch to the direct solve must assemble M. | this file, section 4 |
| Assembly 3× and "other" 10× are unearned | Stage 1 breaks "other" down. Assembly speedups are not forecast until stage 3 measures them on real iterates. | results/stage1_profile/ |
| New policies break the unchanged-iteration assumption | Stage 2 is the unchanged-policy baseline: BRISK's rules, only the backend differs. Warm HSD, polishing changes, skipping the matrix-free attempt and new step rules are later, separate experiments. | section 3 |
| Two weeks for a matrix-free backend no instance selects | Deferred until a measured case needs it. | section 3 |
| Start with GPU factor and solves inside BRISK | Done in stage 2. The hooks are three primitives: factor, solve, product with M. | tools/apply_gpu_hooks.py |
| Equilibration shorthand | Implemented as BRISK does: H = D M D + ρI, H u = D h, Δy = D u. Refinement runs against the unshifted M. "Exact Newton solve" is not claimed; the achieved residuals are reported. | ACCURACY.md |
| Lanczos certificates overstated | BRISK's Cholesky-checked trial steps (try_step) stay the acceptance test. Ritz values only propose steps. | stage 4 |
| Warm HSD and polishing are new algorithms | Deferred. Each will be an option with its own correctness and timing evidence. | section 3 |
| Replay criteria too rigid | CPU builds are compared line by line, because they must agree exactly. GPU runs are compared by status, iterations, objectives and original-data DIMACS errors. Raw factors are not compared. | bench/compare_logs.py, bench/compare_result.py |
| "Other" priced as one fused operation | It is not one operation. From the logs it is earlier solves plus end-phase work after the last iteration. Stage 1 times those routines directly. | section 2 |
| CPU-retained remainder (presolve, postsolve, setup) | Timed by routine in stage 1, for example facial reduction, postsolve measurement and minimum eigenvalues. GPU candidates are chosen from those measurements. | gpu/cusky_prof.h |
| Synchronization savings need a device-side dependency graph | Stage 2 keeps the PCG scalars on the host and costs two m-vector copies per call; the timeline is measured. A device-resident PCG comes only if the measurement asks for it. | stage 4 |
| Mixed precision not established | Both are measured: BRISK's rule (FP32 factor when m ≥ 1000) and `-mixed 0` (FP64 only). | stage 2 runs |
| Determinism | cuBLAS atomics are disallowed and cuSOLVER runs in deterministic mode. Repeat runs check it. | gpu/cusky_dense.cu |
| Benchmark protocol | Isolated runs: one instance at a time on 12 cores pinned to the GPU's socket, with the CPU reference on the same cores of the same node. Repeated runs are reported by median. | bench/ |
| Portfolio beyond BRISK's selector | Stage 5 benchmarks available engines on BRISK-presolved data with one original-data checker: BRISK's own -fom, -lralm, -dual and Burer–Monteiro, cuADMM, and low-rank methods. Nothing new is written for it. | stage 5 |

## 2. What stage 1 found about "other"

From the 66 CPU-campaign logs that print BRISK's timer split (tools/other_breakdown.py,
results/stage1_profile/other_breakdown_cpu_campaign.csv):

- **Earlier solves: 250 of 697 s.** BRISK's timers belong to the returned solve, so the time of every earlier solve
  lands in "other". These are the matrix-free first attempts (theta12, theta102, theta123, neosfbr30e8: 9.5 to 44 s
  each) and the infeasible-start solves that were re-solved with the self-dual embedding (diamond_patch 68 s,
  shmup5 38 s, vibra5 15 s, buck5 14 s, trto5 8 s).
- **End phase after the last iteration: most of the rest.** biomedP spends about 290 s after its 26th iteration in
  polishing and the augmented-system end phase, for no change of status. diamond_patch spends about 80 s there.
- Consequence: "other" speeds up the way the earlier solves' own components do (their factorizations and block
  algebra), not at a single fused rate. The matrix-free attempts stay on the CPU in stage 2: an unchanged policy
  keeps them. Skipping them is a policy experiment.

The scope timers (gpu/cusky_prof.h) split the end phase by routine: polish_solution, polish_xmetric, aug_endgame,
dd_endgame, measure_candidate, and the postsolve and presolve routines.

## 3. Stages

| Stage | Content | Continuation criterion | State |
|---|---|---|---|
| 1. Reference and feasibility | Reproducible build of BRISK 1.6.5 and cuSKY; accuracy contract; independent original-data checker; "other" and CPU-retained profile; largest-memory dry run | cuSKY with CUSKY_GPU=0 identical to BRISK; dry run passes at m = 90,020 | done; the dry run passed at m = 90,020 on an H200 (97.8 GB with the FP32 array) |
| 2. GPU Schur factor/solve inside BRISK | Dense Schur Cholesky (FP64, and FP32 when BRISK's rule picks it), triangular solves, products with M on the device; everything else unchanged | Same status class as the reference on every instance; measured end-to-end gain on the Schur-dominated instances | done: 72 of 73 instances on the A100 and theta123 on the H200 keep their status, except rose15 with BRISK's FP32 rule on the H200 (OPTIMAL 9.2e-9 → REDUCED 5.7e-8; FP64 keeps OPTIMAL); H200 5.1× in sum over 14 Schur-heavy instances, theta123 16× |
| 3. Assembly prototypes on real iterates | Iterate dumps (X, Z⁻¹, y at early, middle and late iterations) of AlH, NH4, theta, Kočvara and neosfbr; complete HKM assembly routes timed on the device | Promote a route only where it beats BRISK's CPU route on real data, transfers included | done for the final campaign (b33; routes for the instances where assembly matters): sparse SDP blocks, dense constraints, LP blocks, free-variable modes 2 and 3, large blocks (order > 2,048: light constraints by global reads, light-heavy pairs from the heavy side; round 2); cost rule (BRISK's estimate ≥ 5e10 flops an assembly, a fifth of it with a block of order ≥ 4,096) and the device-only M; not covered (deferred): entry-class and dictionary routes, cones |
| 4. Selected device-resident block algebra | Z⁻¹, direction recovery, trial Choleskys and Lanczos on the device where the transfers cost; same HKM/NT/HSD policy | Measured gain per instance class; Newton residuals and trial positivity checked | done for the final campaign (b33): BRISK's large dense kernels, prod_pat, the step-length eigenvalues and the Lanczos operator on the GPU from order 1,024 (round 1); round 2: the sparse-Z products (Z⁻¹ F R by an exact T kernel and one DGEMM with the device copy of Z⁻¹, CUSKY_ZSP), the end phase's and the postsolve's direct LAPACK calls; diamond_patch 340.9 → 154.5 s, biomedP 217.7 → 167.7 s (same A100 node); H200 round 2: diamond_patch 72.8 s, of which about 19 s are host-device transfers (Lanczos 6.3 s, sparse-Z products 5.3 s, potrf 3.2 s, the assembly's uploads 3.7 s) and 5.0 s the CPU's Z⁻¹ from the sparse factor; deferred: device-resident iterates and factor, Z⁻¹ on the device, polish_xmetric's assembly |
| 5. Dispatch, hardening, campaign | Size and route thresholds from medians; all 73 instances; memory, failures and fallback costs; portfolio comparison. Measured candidates so far: FP64 factors on the GPU (`-mixed 0`); BRISK's matrix-free-attempt rule priced with the device's factorization rate; the CUDA context created during presolve; no host copy of a device-assembled M where nothing on the host reads it | Accuracy-qualified timings at 1e-6 and 1e-8 | round 1 done 2026-11-12 (H200: 3.34× in sum, 73/73 same status); round 2 (2026-11-13): presolve's sort by counting passes (bit-identical, biomedP facial reduction 18.2 → 5.0 s), the matrix-free attempt's rule priced with the device as a policy option (CUSKY_MFTRY_GPU), the CUDA start-up measured (0.8 s per GPU-using instance on the H200; small Schur orders lose about 0.5 s). H200 round 2 done 2026-11-13: 4.21× in sum, shifted geometric mean 1.65× (round 1's reference for ten load-affected first runs), 70/73 same status (biomedP and diamond_patch better, inc_1200 REDUCED → ND at 1.0e-6), repeats identical, independent check passed (one disagreement explained: BRISK's sequential complementarity sum). b32/b33: the dense offload's cold start (CUSKY_DN_COLDFLOPS 6e10: small instances no longer start CUDA), lock-free scope timers, failure handling of the GPU assembly (a device failure gives BRISK's CPU assembly instead of an unchecked M) and of the Lanczos operator (CPU operator instead of abort), injection switches CUSKY_DN_INJECT and CUSKY_ASM_INJECT; H200 DGEMM padding measured and deferred (3-5 s in total). **Final campaign done 2026-11-14** (H200, b33, all 73 instances at 1e-8 and 1e-6; docs/RESULTS.md): 4.18× in sum and 1.65× in shifted geometric mean at 1e-8, 69/73 same status (biomedP and foot better; diamond_patch better by its DIMACS errors but not by its objective; inc_1200 worse, 1.008e-6); 3.66× and 1.60× at 1e-6, 73/73 same status; repeats identical; independent original-data check passed (disagreements explained: BRISK's sequential sums, 1e-12-level err1); the policy option, apart, 4.62× and 1.77×. Open: the portfolio comparison; the short instances of Schur order 3,000-3,400 (a backend cold start or threshold) |

### Stage 3 design (next)

After stage 2, the time left over 33 A100 runs is the Schur assembly (565 s, AlH alone 432 s) and the dense block
algebra (586 s, G60_mb and G60mc 338 s). chol/solve is down to 59 s. Stage 3 targets the assembly:

- **Measured in place.** At chosen iterations (an environment switch), after BRISK's CPU assembly, a GPU prototype
  of one route assembles the same M from the same presolved data and the same X and Z⁻¹. The hook compares the entries
  with BRISK's M (max relative difference) and times both. The GPU time includes the transfers: X and Z⁻¹ every
  iteration (2n² per block), the constraint data once. No serialization format is needed, and the iterates are the
  real early, middle and late ones.
- **Routes first.** The row-product route (route 1, which forms X[:, R_t] (A_t Z⁻¹)[R_t, :] and then gathers) and the
  sparse-sparse route (route 0) dominate the chemistry family: AlH has 63,466 row-product and 10,190 sparse-sparse
  pairs over 22 blocks up to n = 1,450, and NH4 has 41,835 and 6,432. The theta family's unit constraints need only
  gathers from X and Z⁻¹.
- **Promotion rule.** A route moves to the GPU only where its complete measured time beats BRISK's CPU route at all
  three iteration stages. An M assembled on the device also removes the 4m²-byte upload per iteration.
- **Not before measurement.** No forecast of the assembly speedup is made until these numbers exist.

Deferred from this scope: the matrix-free port and its two preconditioner representations, warm HSD and new
polishing, adaptive tangent rank, GPU Burer–Monteiro, broad mixed precision, and multi-GPU single instances.

## 4. Notes kept from the 2026-11-10 plan, corrected

- P = D_g + B Λ′ Bᵀ is not PSD unless every correction is positive. With all pairs added,
  P_all = M + diag(H0) − H0, which is not M unless H0 is diagonal.
- The HKM operator also has a matrix-free form, v ↦ A(sym[X A*(v) Z⁻¹]). A later comparison of direct and iterative
  solves should use the same direction.
- COPT and COPTPUB solve theta123 in about 5 s and 2 s, against BRISK's 1518 s. That is a reason to compare engines
  in stage 5 before investing in larger dense factorizations.
