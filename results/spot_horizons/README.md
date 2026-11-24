# The MIST paper's horizon experiments with cuSKY (2026-11-23)

**Goal.** Rerun the paper's experiments with cuSKY, using SPOT to generate the SDPs, and report the results in the layout of its tables:
* Table II: PushT, N = 5, 10, 20, 50, 80;
* Table III: PushBox, N = 20, 50, 100, 200, 300;
* Table IV: 3D pendulum, N = 20, targets 0°–180°.

The tables are in [analysis/tables.md](analysis/tables.md), with LaTeX in `analysis/tables.tex`.

## How the SDPs were made

* **SPOT:** github.com/ComputationalRobotics/SPOT at fa76c71 (main; the commit that made `~/SPOT_TrajOpt_SeDuMi`).
  * Cloned to `~/spot-src/SPOT`. The C++ converter `CSTSS_Python_pybind` was built with GCC 12 and CMake in the conda env `~/spot-env` (Python 3.10, numpy 2.2.6, scipy 1.15.2, pybind11 3.1.0, Eigen; the `mosek` 10.2 package only because SPOT imports it).
* **The paper does not state its PushT and PushBox settings.** This run uses SPOT's Python examples exactly as shipped and changes only N:
  * `pushT_Python.py`, `pushBox_Python.py`;
  * SOS relaxation, κ = 2, CS = MD (minimum-degree chordal extension), TS = NON, ts_mom = NON, ts_eq = NON;
  * the examples' initial states: PushT (π/3, 0.2, 0.1), PushBox (1.9775, 0.1473, 0.2967);
  * the objective unscaled (`clean_all(..., scale_obj=False)`).
* **Generation:** `bench/spot_horizons/generate.py` runs each example's `main()`.
  * It intercepts the solver call: SPOT's converter runs with the settings the example passes, and its MOSEK-form SOS data is converted to SeDuMi by the dataset tool's `to_sedumi`.
  * The examples' printed output is kept in `<out>/_work/<tag>/example_stdout.log`.
  * Files: `/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_sdp/{PushT,PushBox}/<tag>.mat`, with `manifest.json`.
* **Sizes:**
  * PushT: m from 18,765 (N = 5) to 377,311 (N = 80), largest PSD block 105.
  * PushBox: m from 27,481 (N = 20) to 415,281 (N = 300), largest block 45.
* **Reproducibility across platforms.** A dataset file rebuilt here with the same SPOT commit is not identical to the one on disk (PushBox inst01, CS = MF, TS = MF). Every order-independent statistic agrees exactly: the multisets of block sizes, right-hand sides, row nonzero counts, values and row signatures. But the optimum differs by 5e-6 relative: 0.15357808 here against 0.15357886. The likely cause is SPOT's chordal extension breaking ties in a platform-dependent order (libstdc++ here). The paper's own SDPs may differ from these in the same way.

## The 3D pendulum

Not run yet. Its formulation is Edonis Elshani's master's thesis (github.com/EdonisElshani/Certifiable-Trajectory-Optimization-for-Rigid-Body-Systems-on-Lie-Groups-via-Semidefinite-Relaxation, `Ridged_Body_SDP/pendulum_SO3_Python.py`, built on SPOT). The settings, from thesis § 6.2 and Table 6.2:
* κ = 2, CS = MD, TS = NON;
* N = 20, Δt = 0.1, R_init = R_x(5°), F_init = I;
* R_des = R_x(θ) with θ ∈ {0°, 45°, 90°, 135°, 180°}, F_des = I;
* u_max = 5, cos Δθ_max = 0.5.

The error is the terminal angular error (180/π)·arccos((tr(R_desᵀ R_N) − 1)/2), taken from SPOT's ordered extraction. Running that third-party script was blocked by the session's permission system and needs the user's go-ahead.

## Results so far (2026-11-23; tables in analysis/tables.md)

* **PushBox N = 20–200:** solved (SOLVED TO REDUCED ACCURACY), official ε_max 2.4–4.3e-7, sum-normalized 1.0–5.0e-8, in 10.5–121 s.
* **PushT:**
  * N = 5: OPTIMAL, 2.0e-10, in 27 s.
  * N = 10: 6.8e-6; N = 20: 1.3e-4. Both NUMERICAL DIFFICULTIES, in 132 s and 340 s.
* **Not solved:** PushT N = 50 and 80, and PushBox N = 300. cuSKY direct-only stops (exit 17), and plain BRISK switches to its first-order engine.
  * BRISK's `schur_pattern()` (solver.c) gives up once the Schur pattern's adjacency exceeds a hard-coded 2e8 entries. Without a sparse or envelope factorization, the dense Schur complement would need 439 GB, 1.1 TB and 1.4 TB, more than half the 400 GiB job.
  * More memory does not help. Raising that cap is a solver change.
* **The paper probably used a sparser setting than SPOT's shipped one.** The paper's BRISK solves PushT N = 5 in 1.5 s; here N = 5 (m = 18,765, blocks up to 91, TS = NON) takes 27 s, almost all in the sparse Cholesky. The RSS paper's MOSEK times at N = 30 (TS = MF about 4.6 s, MAX 22 s, NON 42 s) also fit a TS = MF or MAX setting better. The exact settings (CS and TS modes, initial state, ts_eq, objective scaling) are needed from the paper's authors.
* **The GPU was not used** (peak 0 MiB): every solved problem took BRISK's sparse Cholesky path on 12 CPU cores.

## Solve and check

* **Solver:** cuSKY build d9, Direct-default (`bench/spot_trajopt/campaign.conf`), one run per problem on an H200 node, run by `bench/spot_trajopt/run_queue.sh`, unchanged. t is the run's measured wall-clock time.
* **Checker:** `tools/dimacs_check.py`, revision 2026-11-23.
  * ε_max is the max |DIMACS| with Z := C − A*(y), in the official (node3) and the sum normalization.
  * The free variables' z_f counts in err4 and err6; the z_f := 0 variant is in the detail table.
