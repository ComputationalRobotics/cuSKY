# cuSKY and cuLoRADS on random polynomial optimization problems

**Status: complete** (2026-11-19). Every number below comes from measured runs and from the independent checker; the tables are generated from `analysis.json` (`bench/random_pop/report_tables.py`, `assemble_report.py`). Reproduction: [README.md](README.md).

| | |
|---|---|
| Problems | Degree-4 moment-SOS relaxations of Parrilo–Sturmfels random quartics, n = 10, 15, 20, 25, 30, 35, 40, 50, 60; raw and rescaled; moment SDP and SOS SDP (36 SeDuMi files, `~/cuadmm-data/random_pop/mat`, SHA-256 in `manifest.csv`) |
| Solvers | cuSKY build d8 (branch `Direct-IPM`, 28f7ec0d), direct-IPM-only mode, on both formulations; cuLoRADS 1.1.0 on the moment formulation |
| Targets | S4/L4 = 1e-4, S6/L6 = 1e-6, S8/L8 = 1e-8 |
| Hardware | NVIDIA H200 (143,771 MiB), driver 610.57.04, 2 × AMD EPYC 9374F hosts (FASRC `seas_gpu`) |
| Accuracy | node3's six DIMACS errors, Z := C − A*(y) for both solvers, computed from the original data by `tools/dimacs_check.py`; a configuration qualifies only if max_i \|err_i\| ≤ target |
| Planned | 162 configurations: 3 solver/formulations × 18 instances (9 n × raw/scaled) × 3 targets |
| Executed | 126 attempted, in 348 runs: timed runs with repeats, and cuSKY verification runs. Also the near-limit pilot and 67 timing-sensitivity reruns. 36 configurations not attempted because the dense Schur complement does not fit on an H200 (RESOURCE_INFEASIBLE: no time, no penalty) |
| Compute | about 9.3 H200-hours, all jobs together (`sacct`) |

## Summary

* **cuSKY qualified every configuration it attempted, at every target: 72 of 72.** That is 30 moment-SDP configurations (n ≤ 30) and 42 SOS-SDP configurations (n ≤ 40), raw and scaled. Its solver status (OPTIMAL) agreed with the independent check in all 72.
* **cuSKY's reach is set by memory, not by convergence.** The dense Schur complement of order m needs 8m² bytes on the device. The moment SDP fits up to n = 30 (m = 76,881, 47 GB) and the SOS SDP up to n = 40 (m = 135,750, 147.5 GB of 150.1 GB). Beyond that nothing was attempted: n ≥ 35 moment and n ≥ 50 SOS.
* **cuLoRADS qualified 12 of 54 configurations, all on the scaled polynomial.** By target: 1 at 1e-4, 6 at 1e-6, 5 at 1e-8. It never produced a qualified point on a raw polynomial: its returned moment matrix collapses to zero for n ≤ 30 and is huge and infeasible for n ≥ 35. On the scaled polynomial it is the only solver that reached n = 50 and n = 60, qualifying at 1e-4 and 1e-8 for n = 60 and at 1e-6 for n = 50.
* **cuLoRADS's own convergence claims are unreliable in node3's measure.** It prints "Problem Solved" in every run, including the failures. Even when its own printed errors meet the tolerance, the 1e-4 runs miss node3's 1e-4 in 6 of 7 cases. Its stopping test divides the dual PSD violation by 1 + Σ\|C_ij\|. For the scaled instances that is 14× (n = 10) to 69× (n = 40) larger than node3's 1 + max\|C_ij\|. This was checked to all printed digits.
* **Speed where both solvers qualify on the same moment SDP** (6 pairs, all scaled): cuSKY is 6.9–23× faster at n = 15–25. cuLoRADS is 1.5–1.8× faster at n = 30 (26–27 s against 41–45 s).
* **On the same relaxation, cuSKY's SOS SDP beats its moment SDP:** 1.5–1.7× faster (geometric mean over n = 15–30), 2.2× less GPU memory, and one more size step (n = 40).
* **The degree-4 relaxation is numerically tight on every instance with a qualified 1e-8 solution** (n ≤ 40, and scaled n = 60):
  * the moment matrix is rank one (λ₂/λ₁ ≤ 3.9e-6);
  * the extracted point x̂ reproduces the best local value to ≤ 3.9e-9 relative;
  * the SDP value agrees with it to ≤ 1.5e-7 relative for the most accurate solution of each instance, ≤ 6.1e-7 over all qualified 1e-8 solutions, and ≤ 1.4e-6 for the dual objective. That is the accuracy to which tightness is established; no value is a certified bound.
* **Rescaling helps both solvers.**
  * For cuLoRADS it is the difference between always failing and sometimes qualifying.
  * For cuSKY it halves the iterations and cuts the time 1.6–2.1× (geometric means).
  * The price: a qualified scaled solution carries a larger relative error of the objective in the original scale, because the scaled objective is O(10⁻²).

## 1. Problems and formulations

f(x) = Σᵢ xᵢ⁴ + g(x), where g has all monomials of degree ≤ 3 with N(0,1) coefficients (seed 1). The order-2 relaxation uses the basis v = monomials of degree ≤ 2, s = C(n+2,2). The dataset's README and the generator's checks (SPOT's own program on every instance; an independent rebuild; MOSEK tight for all n ≤ 25) are in `~/cuadmm-data/random_pop/`.

* **Moment SDP** (`_moment.mat`): min ⟨C,X⟩ over moment matrices, X(1,1) = 1 and one equality per repeated entry; m = 1 + s(s+1)/2 − C(n+4,4). The relaxation's value is the objective, f_SDP = ⟨C,X⟩.
* **SOS SDP** (`_sos.mat`): min Q(1,1) subject to coefficient matching, with m = C(n+4,4) − 1. The value is f_SDP = f₀ − ⟨C,X⟩ (f₀ = the constant coefficient). The dual slack Z = C − A*(y) is the moment matrix.
* **Scaled variant:** f_s(z) = α⁻⁴ f(αz), with α = ‖x_local‖ rounded to three digits (α = 10.2 at n = 10 … 181 at n = 60). Values are converted to the original scale by f = α⁴ f_s.

**Conventions verified in the pilot.** Both solvers minimize c′x for SeDuMi input. At n = 10 the converted objectives of all four files agree with f_local to 1.8e-9 (raw moment), 1.7e-8 (raw SOS) and 3.7e-8 (scaled moment, with α⁴). At n = 30 the SDP optimum of the raw moment matrix has trace 6.7·10⁶ against 2.5 for the scaled one; this is the conditioning difference the results keep coming back to.

Sizes, memory estimates and classes (block order s, m, 8m²) are in §5.

## 2. Solvers, settings and what their tolerances mean

### cuSKY

* **Binary:** `bin/cusky-d8` (SHA-256 148170d8…e22d), the latest build of the `Direct-IPM` branch (commit 28f7ec0d). It is BRISK 1.6.5 with cuSKY's GPU Schur complement (assembly, FP64 factorization, solves) and the native-Z export.
* **Settings:** the Direct-IPM experiment's configurations, unchanged (`bench/random_pop/campaign.conf`):
  ```
  CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024
  CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 CUSKY_DIRECT_ONLY=1
  cusky-d8 file.mat -threads 12 -v -timelimit 3600 -mixed 0 -tol {1e-4 | 1e-6 | 1e-8}
  ```
* **Why the direct-only mode.** With BRISK's default dispatch, the earlier smoke test spent 457.6 s of 472.7 s in a matrix-free first attempt on n = 30 SOS; the factored IPM then finished in 14 s. The direct-only mode keeps BRISK's presolve and its factored primal-dual IPM as the only engine. No other engine ran in any of the 258 cuSKY timed and verification logs (route audit in `runs.csv`).

**Effective parameters.** `-tol t` sets BRISK's stopping tolerance. Since BRISK's ISSUES 758 (main.c), a looser tolerance also moves the thresholds derived from it:

| config | stopping tolerance | retry with the embedding if worse than | "reduced accuracy" class up to | embedding-first re-solve above | slow-progress stop above | equals |
|---|---|---|---|---|---|---|
| S4 | 1e-4 | 1e-3 | 1e-2 | 1e-2 | 1e-1 | – |
| S6 | 1e-6 | 1e-5 | 1e-4 | 1e-4 | 1e-3 | the thresholds of `-acc low` |
| S8 | 1e-8 | 1e-7 | 1e-6 | 1e-6 | 1e-5 | BRISK's defaults |

* **What BRISK measures.** Its tolerance applies to its own DIMACS-style measures, which are normalized by 1 + Σ\|b_i\| and 1 + Σ\|C_ij\|, not node3's maxima.
* **Statuses.**
  * "OPTIMAL" means BRISK's measure is within `tol`.
  * Up to the reduced-accuracy threshold the status is "SOLVED TO REDUCED ACCURACY".
  * Beyond it, the status is "NUMERICAL DIFFICULTIES".
* `-mixed 0` keeps every factorization in FP64.
* In no run did the retry, the reduced-accuracy class or the slow-progress stop trigger. All 258 cuSKY logs show a single solve (self-dual embedding, HKM direction), and all 72 cells ended OPTIMAL.

### cuLoRADS 1.1.0

* **Installation.** The same verified installation as the PLATO75 campaign (archive SHA-256 6f055f88…; Ubuntu 22.04 Singularity image, SHA-256 5a79dae3…, because the host's glibc is too old).
* **Settings.** Defaults (as on the PLATO page), except `--phase2Tol {1e-4 | 1e-6 | 1e-8}` and `--timeSecLimit 3600`. The run writes its low-rank factors and dual.
* **Its convergence definition.**
  * cuLoRADS runs an ALM phase, then an ADMM phase. Phase II stops when its own primal infeasibility, dual infeasibility and gap are below `phase2Tol`.
  * If the final evaluation is not satisfied, it starts "re-optimization" rounds (up to 12 seen here).
  * It prints "Problem Solved" whenever it stops: after a time-out, and after giving up with its own errors far above the tolerance (n = 10 raw: printed primal infeasibility 0.5, gap 1.0).
* **How it normalizes.** Its printed errors use 1 + Σ\|b_i\| and the dual infeasibility the sum normalization of C. Here its printed dual infeasibility equals the checker's sum-normalized err4 to all seven printed digits (n = 10, 20, 40 checked).
* **"Solver-reported success" in this report** therefore means: "Problem Solved", no time limit, and its final printed primal infeasibility, dual infeasibility and gap all ≤ `phase2Tol`.
* **The saved dual is scaled by 10^j** after re-optimization. The checker divides it by the exact power of ten identified from the log; this was consistent in every check.

**The two convergence definitions differ in the same direction.** Both solvers stop on sum-normalized measures, which are more lenient than node3's max-normalized ones. For the dual PSD violation, the leniency factor is (1 + Σ\|C_ij\|)/(1 + max\|C_ij\|): 13.8 at n = 10, 28.9 at n = 20, 69.5 at n = 40 (scaled files). In practice it matters for cuLoRADS (§7.10), not for cuSKY, whose dual slack stays inside the cone.

## 3. Protocol and execution

* **Hardware.** All runs of the benchmark ran on H200 nodes of the `seas_gpu` partition: H200 143,771 MiB, driver 610.57.04, 2 × AMD EPYC 9374F (32 cores each), 1.5 TB.
  * The PLATO campaigns used `gpu_h200` (the same GPU with Xeon 8480CL hosts). On 2026-11-19 that partition had about 290 of our jobs' priority ahead, so the work moved before any timed run.
  * No run of this benchmark was on another node type. The harness test ran on a `gpu_test` A100 slice and is not a result.
* **Job resources.** One job is one H200, 16 cores and 240 GB (320 GB for the n = 40 SOS files, see §5). Both solvers are pinned to the same 12 cores on the GPU's NUMA node.
* **Work unit: a group (target, n, variant).** cuSKY moment, cuSKY SOS and cuLoRADS moment run one after another on the same GPU, in an order rotated by the queue position. So every same-instance comparison is on the same physical GPU and node; the n = 40 SOS files are the exception (§5).
* **Repeats.** A configuration whose first run took under 60 s runs three times, and the median run (by counted time) is reported. With three runs, a cell qualifies only if at least two runs qualify; this matters for cuLoRADS, which is not deterministic. These are the PLATO campaigns' rules (`bench/plato75/scoring.py`).
* **Limits.** Each solver's own limit is 3,600 s; an outer limit of 4,500 s sends SIGINT, then SIGKILL. A run that hits its solver's time limit is a time-out.
* **Timing.**
  * **Primary:** end-to-end wall time, including reading the file and CUDA start-up. For cuLoRADS it is the process inside the container; the container's start, 0.28–0.98 s, is excluded and recorded.
  * **Secondary:** each solver's own reported time (cuSKY's `Time:`; cuLoRADS's "Problem Solved (t seconds)").
* **Memory.**
  * Peak GPU memory: nvidia-smi sampled every 100 ms on the whole device (the job owns it), minus the base before the run.
  * Peak CPU RSS: `/usr/bin/time -v`.
* **Solutions.**
  * cuSKY's timed runs write nothing. A verification run of each cuSKY configuration writes X, y, the reconstructed Z and the native Z, and its log must equal the timed runs' logs (`bench/compare_logs.py`): it did in all 72 cells.
  * cuLoRADS writes its factors in every run, and every run is checked on its own.
* **Pilot first.** n = 10, 20, 30, raw and scaled, all three solver/formulations and targets, with the full protocol. The validation is recorded in `runs/GO_queue_main`:
  * loading and conventions;
  * the objective conversions;
  * the checker on both solvers' outputs;
  * logs and memory recording;
  * the binary and hardware.

  The remaining groups were released only then. The pilot's runs are part of the results because nothing changed after it.
* **Budget guard.** 60 GPU-hours; about 9.3 were used.

## 4. The independent check

`tools/dimacs_check.py` (SHA-256 in `checks/CHECKER_SHA256.txt`) is the same checker as the PLATO75 and Direct-IPM reports, unchanged. It reads the original SeDuMi file (a PSD block vectorized column-major and symmetrized) and the solution files, and computes node3's six errors with Z := C − A*(y) for both solvers:

* err1 = ‖A(X) − b‖₂ / (1 + ‖b‖_max)
* err2 = max(0, −λmin(X)) / (1 + ‖b‖_max)
* err3 = 0
* err4 = max(0, −λmin(Z)) / (1 + ‖C‖_max)
* err5 = (⟨C,X⟩ − b′y) / (1 + \|⟨C,X⟩\| + \|b′y\|)
* err6 = ⟨X,Z⟩ / (1 + \|⟨C,X⟩\| + \|b′y\|)

E = max_i \|err_i\|; err6 is always counted, as in the PLATO campaigns.

Further checks reported alongside:

* **cuSKY's native (PSD-lifted) Z** is checked as well (key `native_z`). It is reported only as a separate diagnostic (§7.9), never in the primary comparison.
* **`bench/random_pop/tightness.py`** adds, from the data alone:
  * the moment matrix (moment SDP: X; SOS SDP: Z = C − A*(y));
  * its eigenvalues, λ₂/λ₁ and numerical rank;
  * x̂ = M(1, 2:n+1)/M(1,1);
  * f(x̂), evaluated exactly from the polynomial's coefficients, which is a true upper bound;
  * the objectives in the polynomial's convention.

**Categories, kept apart:**

| Category | Meaning |
|---|---|
| Solver-reported success | cuSKY OPTIMAL; cuLoRADS converged by its own printed errors |
| Qualified | Independent node3 success: ended within the limit, valid finite solution, E ≤ target |
| Time-out, numerical failure, OOM | Solver failures |
| Invalid / missing output | |
| RESOURCE_INFEASIBLE | Not attempted |

**SGM₁₀.** It counts attempted-but-unqualified cells at 10,800 s and leaves non-attempted cells out. It is reported on all attempted cells and, for comparisons, on the common feasible subset.

## 5. Memory: what was attempted

**cuSKY's direct IPM.**

* **Device memory.** It holds one dense FP64 Schur complement of order m on the device: 8m² bytes. The overhead measured on the same H200s in the Direct-IPM PLATO campaign was 0.9–3.0 GiB.
* **Host memory.** It keeps a host copy of M (peak RSS ≈ 8m² + 1 GiB).
* **BRISK's memory rule.** BRISK refuses a dense Schur complement larger than half the job's memory limit. In direct-only mode that is a stop (exit 17).

Before any run, `make_manifest.py` classified every file:

* **FEASIBLE:** 8m² + 3 GiB ≤ 95% of the device.
* **NEAR_LIMIT:** 8m² alone fits.
* **RESOURCE_INFEASIBLE:** 8m² alone exceeds the device.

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

**The near-limit case, n = 40 SOS** (m = 135,750; 8m² = 147.4 GB, 97.8% of the device):

* **Pilot.** An initial pilot (S8 settings, `-maxit 3`, a job with 320 GB of host memory) decided it (`runs/nearlimit_pilot/`):
  * the device took the 147.52 GB Schur complement, leaving 1.6 GB free;
  * three FP64 factorizations ran on the GPU, about 19.7 s each, none failed;
  * the peak device memory was 141,861 MiB of 143,771.
* **What did not fit.** The GPU assembly's buffers had no room left. cuSKY then assembles M with BRISK's CPU code and uploads it each iteration, its designed fallback.
* **Decision: GPU_FITS.** The six n = 40 SOS configurations ran under the full protocol, in 320 GB jobs on other GPUs than their groups' cuLoRADS runs.
* **A correction is recorded.** The first version of the decision rule treated the assembly's "CUDA error out of memory" line as a fatal device error and printed RESOURCE_INFEASIBLE. The rule was corrected (`nearlimit_decide.sh`) and re-applied to the same pilot output before any decision was used. The first output is kept as `DECISION.first-rule.txt`.

**Not attempted, by the estimate alone.**

* moment n = 35, m = 139,861: 8m² = 156.5 GB, more than the whole device;
* moment n ≥ 40: 443 GB to 10.6 TB;
* SOS n ≥ 50: 800 GB and 3.2 TB.

No enormous allocation was made to confirm these. BRISK's CPU factorization of such a matrix would also need host memory of that size, and m³/3 ≥ 9·10¹⁴ flops per iteration; it was not attempted.

**cuLoRADS** stores the sparse data and low-rank factors. Its peak GPU memory was 0.8–1.9 GiB at every n, so all 54 configurations were attempted.

## 6. Results: every configuration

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

By variant:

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

Every one of the 162 planned configurations, by target (✓ qualified; nq finished, not qualified; TO time-out; RI resource-infeasible, not attempted; in parentheses E of the representative run):

**Target 1e-4**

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

**Target 1e-6**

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

**Target 1e-8**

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

Figures: `plots/runtime_vs_n.png`, `plots/success_by_precision.png`, `plots/max_error_vs_n.png`.

## 7. Analysis

### 7.1 A. cuSKY: moment SDP against SOS SDP

The two files are primal and dual forms of the same relaxation. cuSKY's Schur complement has the order of the file's equality count: the SOS form has 17% (n = 10) to 45% (n = 60) fewer rows; at n = 30, 46,375 against 76,881.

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

* **Time.** On the instances where both forms were attempted (n ≤ 30), the SOS form is faster. Over n = 15–30 the geometric means of moment/SOS time are 1.54 (1e-4), 1.53 (1e-6) and 1.72 (1e-8); the range is 1.07–4.57. The gain grows with n: at n = 30 it is 2.6–4.6× (raw) and 2.7–3.0× (scaled). At n = 10 both run on the host and the times (0.2–7.5 s) mostly show host noise (§7.11).
* **Memory.** The SOS form needs 2.2× less GPU memory (geometric mean, n = 20–30: n = 30 18.1 against 46.5 GiB). The difference is (m_moment/m_SOS)² ≈ 2.75 on the Schur complement alone, less the fixed overhead.
* **Accuracy.** Both forms qualified every configuration. The SOS form's E is often closer to the target (it tends to stop just inside it), the moment form's further below.
* **Reach.** The SOS form solves one more size, n = 40 (147 GB), whose moment form (443 GB) is out of reach.
* **Iterations.** Both forms need similar iteration counts: raw 10–25, scaled 5–14.

### 7.2 B. cuSKY against cuLoRADS on the moment SDP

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

* **Where both qualify, the same target and instance** (6 pairs, all scaled):
  * cuSKY is faster at n = 15–25 (6.9× to 23.5×);
  * cuLoRADS is faster at n = 30 (1.5× at 1e-6 and 1.8× at 1e-8: 27.0 s against 41.1 s, 25.8 s against 45.4 s).
  * The geometric means of the cuLoRADS/cuSKY time ratio are 5.5 (1e-6, 4 pairs) and 2.0 (1e-8, 2 pairs). There is no such pair at 1e-4, where cuLoRADS qualified only n = 60, which cuSKY cannot attempt.
* **On the common feasible subset** (moment SDP, n ≤ 30, raw + scaled, 10 instances), cuSKY qualified 10/10 at every target. cuLoRADS qualified 0, 4 and 2. The SGM₁₀ ratios (cuLoRADS/cuSKY) are 1,371, 114 and 333. They are dominated by the penalties: cuLoRADS never qualifies on raw files.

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

* **Larger instances.** cuLoRADS solves more of them because cuSKY cannot attempt them. For scaled n = 35–60, cuLoRADS qualified 6 of 12 configurations: n = 35 at 1e-6 and 1e-8, n = 40 at 1e-8, n = 50 at 1e-6, n = 60 at 1e-4 and 1e-8. cuSKY's moment form attempted none of them. cuSKY's SOS form solved n = 35 and 40 at all targets, in 67–2,363 s.
* **Accuracy where cuLoRADS stops early.** Yes, cuSKY reaches the target where cuLoRADS stops early, but not because cuSKY polishes longer. cuLoRADS's 1e-4 runs on scaled files stop by their own sum-normalized measure, yet leave a dual PSD violation of 3.5e-4 to 1.8e-3 in node3's measure; cuSKY's 1e-4 runs are within 1e-4 with an E of 1.4e-6 to 8.6e-5.
* **Rank one.** cuLoRADS's factor has 50–1,519 columns (its rank parameter), but its qualified solutions are numerically rank one: λ₂/λ₁ ≤ 1.2e-8 at 1e-8, ≤ 8.6e-7 at 1e-6, and 3.5e-5 for its one 1e-4 success. The rank-one optimum is what lets it hold a 1891 × 1891 moment matrix at n = 60 in 1.9 GiB: §7.6, §7.7 and question 8.

Performance profiles: `plots/performance_profiles.png`. In the cuSKY–cuLoRADS profile at every target, cuSKY reaches 1.0 at τ ≤ 2, cuLoRADS stays at ≤ 0.4.

### 7.3 C. Raw against scaled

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

**cuLoRADS.**

* **Raw: 0 of 27 qualified at any n or target.** Its failure modes:
  * **n ≤ 30:** the returned moment matrix collapses (M₁₁ between 1e-19 and 2e-5 instead of 1; trace from about 1e-8 to 4) and the dual objective diverges (b′y from −3·10⁴ to −6·10⁶). So err1 = 0.5 and err5 = 1.0.
  * **n ≥ 35:** it returns a huge infeasible matrix (trace 4·10⁸ to 10¹⁰, err1 = 1.5·10² to 1.8·10⁴).
  * In every case it went through 12 re-optimization rounds and printed "Problem Solved". One run (n = 60, 1e-8) hit the time limit first, then cycled through its rounds at the limit.
  * The cause is the scale of the solution: the raw optimal moment matrix has trace 6.2·10³ (n = 10) to 4.0·10⁷ (n = 40) and about 10⁹ at n = 60, against a constraint X(1,1) = 1.
* **Scaled: 12 of 27 qualified, up to n = 60.**

**cuSKY.**

* Qualified raw and scaled alike. Scaling cuts the iterations about in half (raw 10–25, scaled 5–14) and the time by geometric means 1.6–1.9× (moment) and 1.6–2.1× (SOS), n ≥ 15.
* The extreme case is n = 40 SOS at 1e-4: 2,363 s raw against 339 s scaled. Most of that is host-side variation in the CPU assembly (§7.11): the same run took 645 s in the sensitivity rerun, with an identical log. At 1e-6 and 1e-8 the raw/scaled ratio is 1.8–1.9.
* Scaling did not change cuSKY's largest solvable n, which memory sets.

**What scaling costs.** The scaled objective is O(10⁻²): for example, f_s = −0.0134 at n = 30. node3's errors divide by 1 + \|objective\|, so a qualified E of 1e-8 on a scaled file allows a relative objective error about 1/\|f_s\| ≈ 20 (n = 10) to 160 (n = 60) times larger, once converted to the original scale. In the data, the qualified 1e-8 solutions agree with f_local to 5.2·10⁻⁹ – 6.1·10⁻⁷ relative (scaled) and 5.5·10⁻¹² – 5.7·10⁻⁷ (raw) (§7.6); scaling widened the range at the accurate end.

### 7.4 D. Precision against performance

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

Where the extra time goes, cuSKY:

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

**cuSKY.** Tightening the target is cheap:

* 1e-4 → 1e-6 adds 0–3 iterations; 1e-6 → 1e-8 adds 0–5.
* Wall-time ratios for n ≥ 15 are 0.96–1.15 and 0.92–1.40 respectively. There are two exceptions:
  * raw n = 40 SOS, 1e-4 → 1e-6: 0.30, the host-side variation of §7.11;
  * raw n = 30 moment at 1e-8: 146 s against 81 s at 1e-6, for only 2 more iterations.
* There the cost is numerical, not iterations: 30 FP64 factorizations instead of 17, 5 of which failed and were retried with a larger shift (BRISK's regularization ladder on a nearly singular Schur complement), plus a 34.6 s square-root-metric polish that took the error from 6.9e-9 to 1.6e-10.
* The time ratios at n = 10 (0.05–22) are host noise in sub-second runs, not solver behaviour (§7.11).

**cuLoRADS.**

* The cost of precision is not monotone, and neither is success. On scaled files a looser target is not a cheaper success: 1e-4 qualifies only n = 60, while 1e-6 and 1e-8 qualify more instances.
* Its last printed iteration number rises from 1e-6 to 1e-8 by 30–95% on scaled files (n ≥ 25). Time ratios where both targets qualified are 0.96–1.24 (3 pairs).
* Its failures are its stopping rule's normalization and its re-optimization rounds, not running out of time.

### 7.5 Performance metrics (SGM₁₀, totals, medians)

T1 gives, per solver/formulation and target:

* qualified, solver-reported, time-out and failure counts;
* total wall time of the attempted cells;
* the median of qualified cells;
* SGM₁₀ with the 10,800 s penalty.

T3 (§7.2) gives SGM₁₀ on the common feasible subsets. Raw wall times are never mixed with penalties in the totals.

Headline SGM₁₀ over all attempted cells (s):

| solver/formulation | 1e-4 | 1e-6 | 1e-8 |
|---|---|---|---|
| cuSKY-M | 7.9 | 10.0 | 10.9 |
| cuSKY-S | 24.9 | 23.0 | 24.5 |
| cuLoRADS-M | 8,669 | 1,850 | 2,902 |

cuSKY-S's are larger than cuSKY-M's only because it also contains n = 35 and 40. On the common subset, cuSKY-S is 1.7–2.0× below cuSKY-M (T3).

### 7.6 Tightness and rank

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

**Bounds.** f_SDP is the relaxation's value, a lower bound on the global minimum, up to its accuracy. Two upper bounds come from actual points:

* f_local, the best of 300 local searches;
* f(x̂), the polynomial at the point read off the moment matrix, evaluated exactly.

**For every instance with a qualified 1e-8 solution**, 15 of the 18 (instance, variant) pairs, the outcome is the same. It holds for all 29 qualified 1e-8 solutions (24 cuSKY, 5 cuLoRADS), not only the best of each instance shown in the table:

* **Rank one.** The moment matrix is rank one: λ₂/λ₁ = 4.3·10⁻¹³ … 3.9·10⁻⁶, rank 1 at the threshold 10⁻⁶ λ₁.
* **f(x̂).** The extracted point gives f(x̂) equal to f_local to within 3.9·10⁻⁹ relative: the SDP recovers the local search's best point.
* **Agreement.** f_SDP agrees with both upper bounds to within 1.5·10⁻⁷ relative for the most accurate solution of each instance (5.5·10⁻¹² for raw n = 20), and within 6.1·10⁻⁷ over all of them.

So the degree-4 relaxation is **numerically tight** for n = 10–40 (both variants) and scaled n = 60, and the best local points found by the generator are, to this precision, global minimizers. The three instance/variant pairs without a qualified 1e-8 solution (raw n = 50 and 60, scaled n = 50) are not claimed.

**Caveats.**

* These are numerical, not certified statements.
* **The computed objectives are not valid bounds at this precision.** In 28 of the 29 solutions, the primal value f_SDP lies above the exact upper bound f(x̂), by up to 6.1·10⁻⁷ relative. The dual value (b′y for the moment SDP, f₀ − b′y for the SOS SDP), the side that would give a lower bound, lies above it in 25 of 29, by up to 1.4·10⁻⁶ (largest for scaled SOS files).
  * A lower bound above an exact upper bound is impossible. So this is the objectives' own numerical error, larger than E: node3's errors do not bound the objective when the moment matrices have norms up to 4·10⁷ (raw), or when the conversion multiplies by α⁴ (scaled).
  * The tightness statement therefore holds at about 10⁻⁶ relative, the accuracy of the computed objectives.
* A rigorous certificate would need a rigorous dual bound, for example BRISK's `-bound d`; none was computed here.

Figures: `plots/bound_vs_local.png` (gap and λ₂/λ₁) and `plots/bound_vs_local_values.png` (values).

### 7.7 GPU memory and reach

T9 (§5) has the measurements.

* **cuSKY's peak GPU memory follows 8m²:** 46.5 GiB at moment n = 30 and 54.0 GiB at SOS n = 35. SOS n = 40 used 139 GiB, the device's limit, with the GPU assembly falling back to the CPU.
* **cuSKY's host RSS is about the same as its GPU memory** (it keeps a host copy of M).
* **cuLoRADS's peak GPU memory is 0.8–1.9 GiB and its RSS 2.1–3.0 GiB** at every n, including n = 60 (m = 1,153,511).

Figure: `plots/gpu_memory_vs_n.png`.

### 7.8 Numerical failures in detail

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

**What the failures are.**

* **cuSKY:** none. No time-out, numerical difficulty, CPU fallback of the factorization, direct-only stop or invalid output.
* **cuLoRADS: 42 not qualified.**
  * 27 on raw files (one is a time-out, n = 60 at 1e-8).
  * 15 on scaled files, each with its cause in the table:
    * 7 converged by its own measure but fail node3, all on err4 (the dual PSD violation, 3.5·10⁻⁴ – 1.8·10⁻³ at 1e-4);
    * 8 stopped with their own errors above the tolerance after 1–4 re-optimization rounds;
    * of all 15, 7 had one of three runs qualify, and the two-of-three rule rejects those cells.
  * cuLoRADS's run-to-run variation is real. At scaled n = 10 and 1e-8 the three runs gave E = 4.2·10⁻⁸, 3.0·10⁻⁸ and 8.3·10⁻⁹.

**Solver-reported success against the independent check:**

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

**Sensitivity (not the primary result): the sum normalization.** Under the solvers' own normalization, cuLoRADS would qualify 7 instead of 1 at 1e-4, and 7 instead of 6 at 1e-6. cuSKY's counts do not change.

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

### 7.9 cuSKY's native (PSD-lifted) Z: a separate diagnostic

| formulation | target | cells with a check | native Z valid | verified with Z := C − A*(y) | verified with the native Z | median native E / reconstructed E |
|---|---|---|---|---|---|---|
| moment | 1e-04 | 10 | 10 | 10 | 8 | 9.37 |
| moment | 1e-06 | 10 | 10 | 10 | 9 | 1.54 |
| moment | 1e-08 | 10 | 10 | 10 | 8 | 1.32 |
| sos | 1e-04 | 14 | 14 | 14 | 7 | 2.51 |
| sos | 1e-06 | 14 | 14 | 14 | 10 | 1.33 |
| sos | 1e-08 | 14 | 14 | 14 | 9 | 1.68 |

* **Availability.** The native Z, cuSKY's own dual slack of the returned iterate, mapped to the problem as read, was valid in every checked cell. No presolve reduction was applied to these files ("Preprocessing: none applied").
* **Accuracy.** With it, fewer cells qualify: the iterate's own dual residual (err3) counts, which Z := C − A*(y) sets to zero by construction. The median ratio of the native to the reconstructed E is 1.3–9.4.
* **Use.** This diagnostic is not used in any comparison with cuLoRADS, which has no Z of its own.
* **No timing effect.** The native-Z export is a verification step; it changes neither the solve nor its time.

### 7.10 Why cuLoRADS's 1e-4 runs fail on scaled files

The independent err4 is exactly (1 + Σ\|C_ij\|)/(1 + max\|C_ij\|) times cuLoRADS's printed dual infeasibility:

| Instance | Factor | node3 err4 | printed dual infeasibility |
|---|---|---|---|
| n = 10 | 13.76 | 3.481e-4 | 2.529e-5 |
| n = 20 | 28.90 | 5.455e-4 | 1.887e-5 |
| n = 40 | 69.48 | 1.873e-3 | 2.696e-5 |

The factor grows with the number of monomials in C. A stopping test that reaches 1e-4 in its own measure is therefore 14–70× short of 1e-4 in node3's. At 1e-6 and 1e-8 the same leniency applies, but the dual PSD violation is then usually below the target anyway: more of those runs qualify.

### 7.11 Timing variability on shared nodes, and the sensitivity rerun

**Why it matters.** The `seas_gpu` nodes are shared with other users' jobs, and parts of cuSKY run on the host. The direct IPM's Schur complement stays on the host below order 3,000 (n = 10), and the SOS n = 40 assembly runs on the CPU after the fallback.

**Two effects were seen in the primary runs:**

* **n = 10 moment.** Some sub-second runs took 4.7–7.5 s on two hosts: S6 raw, S6 and S8 scaled. The 12 OpenMP threads were busy-waiting (69 s of CPU time in a 7.5 s run), with the same iterations as the fast runs.
  * On a CPU node the same runs took 0.37–0.6 s with 12 threads and with 1 (`diag_n10/`).
  * Rerun later on one of the same hosts, they took 0.38–0.50 s.
* **n = 40 SOS at 1e-4, raw.** The CPU Schur assembly took 1,842 s, 80 s per iteration. At 1e-6 and 1e-8 the same assembly of the same matrix took 5.5–7 s per iteration, partly on the same host. The GPU factorizations were identical (19.6 s each), and the timed and verification logs were identical.

**The rerun.** Every cuSKY timed configuration was run once more on another H200 at another time (`sensitivity_rerun/`). It is a separate measurement, never mixed with the primary results:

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

**How to read it.**

* All 67 rerun logs equal the primary logs. The median wall-time ratio is 1.00. The only deviations beyond 1.5× are the cases above: the n = 10 runs on the host path (rerun 0.05–0.6×) and raw n = 40 SOS at 1e-4 (645 s against 2,363 s).
* All primary cells keep their measured times.
* Statements about cuSKY that depend on n = 10 timings, or on the n = 40 SOS 1e-4 raw time, are made with this variability stated.
* The comparisons with cuLoRADS at n ≥ 15 are unaffected in direction. At n = 30, cuSKY's reruns took 38.9 s and 42.9 s against cuLoRADS's 27.0 s and 25.8 s.

## 8. Limitations

* **One seed, one coefficient law.** Nine sizes; no statistics over random instances.
* **Common feasible subset.** The cuSKY–cuLoRADS comparison on the same formulation covers n ≤ 30 only. Beyond that, cuSKY's moment form is resource-infeasible, so the comparison at n ≥ 35 is between formulations (cuSKY SOS against cuLoRADS moment) or between attempted and not attempted.
* **Host CPUs.** The hosts are AMD EPYC 9374F, not the PLATO campaigns' Xeon 8480CL. cuSKY's host-side parts (presolve, the n = 10 Schur complements, the n = 40 CPU assembly) and cuLoRADS's start-up (about 10 s on a 2×2 problem in the PLATO smoke test; the smallest cuLoRADS time here is 13.2 s) may differ between them.
* **Shared nodes.** Host-side interference was measured (§7.11) and not removed. Medians of three runs do not remove interference that lasts through a group.
* **cuLoRADS settings.** cuLoRADS ran with its defaults apart from `phase2Tol`; no tuning (`--constRank 1`, `rhoMax`, `reoptLevel`) was tried. Its non-determinism is handled by the two-of-three rule only where a configuration ran three times; runs over 60 s ran once.
* **cuSKY settings.** cuSKY ran in its direct-only mode, which prevents BRISK's other engines. BRISK's default dispatch would have tried its matrix-free method first, which costs time on these files; that was not measured here.
* **Tightness is numerical.** No rigorous lower bound (`-bound d`) was computed.
* **The n = 40 SOS runs** used 320 GB jobs and were not paired on the same GPU with their groups' cuLoRADS runs.

## 9. Answers to the questions

**1. Largest n cuSKY solves (qualified, node3).**

* Moment SDP: n = 30 at 1e-4, 1e-6 and 1e-8.
* SOS SDP: n = 40 at 1e-4, 1e-6 and 1e-8.
* Raw and scaled alike.
* Larger sizes were not attempted: their dense Schur complement does not fit on a 141 GB H200 (moment n = 35: 156.5 GB).

**2. Largest n cuLoRADS solves.**

* Scaled moment SDP: n = 60 at 1e-4, n = 50 at 1e-6, n = 60 at 1e-8.
* Raw polynomial: none, at any n or target.
* Its successes are not monotone in n: it fails at 1e-4 for every scaled n < 60.

**3. Is cuSKY faster than cuLoRADS on the same moment SDP and accuracy?**

* Mostly yes, but not always. On the six (instance, target) pairs where both qualified, cuSKY is 6.9–23.5× faster at n = 15–25 and 1.5–1.8× slower at n = 30.
* On the common subset (n ≤ 30, raw + scaled) cuSKY qualifies 10/10 at every target against cuLoRADS's 0/4/2, so its SGM₁₀ is 114–1,371× lower.

**4. How much faster is cuSKY's SOS form than its moment form?**

* 1.5–1.7× (geometric means of moment/SOS time over n = 15–30 at the three targets), growing with n: 2.6–4.6× at n = 30.
* It also needs 2.2× less GPU memory, which extends cuSKY's reach from n = 30 to n = 40.

**5. Does rescaling help, especially at n ≥ 30?**

* **cuLoRADS:** decisively. Raw 0 of 27, scaled 12 of 27, and all its n ≥ 30 successes are scaled.
* **cuSKY:** it converges on both, but scaling halves the iterations. The time drops 1.6–2.1× (geometric means, n ≥ 15). The primary n = 40 SOS 1e-4 pair shows 7×, but its raw time was inflated by host conditions (rerun: 645 s, i.e. 1.9×).
* **Reach:** scaling does not change cuSKY's maximum n, which memory sets.
* **Cost:** a looser objective in the original scale, about 1/\|f_s\| times the DIMACS error.

**6. Is the relaxation still numerically tight for the larger solved instances?**

* Yes, to about 10⁻⁶ relative. For n = 10–40 (both variants) and scaled n = 60, the qualified 1e-8 solutions are rank one (λ₂/λ₁ ≤ 3.9e-6).
* Their x̂ reproduces the best local value (≤ 3.9e-9 relative), and the SDP value agrees with it to ≤ 6.1e-7 (primal) and ≤ 1.4e-6 (dual) relative.
* This is numerical evidence, not a certificate: the computed objectives themselves are accurate only to that level.

**7. What stops cuSKY at n = 40, 50, 60?**

* **Memory of the dense Schur complement.** One FP64 copy needs 8m² bytes on the device:
  * moment n = 40: 443 GB;
  * moment n = 50 and 60: 2.5 TB and 10.6 TB;
  * SOS n = 50 and 60: 800 GB and 3.2 TB.
* **Factorization work, m³/3 per iteration:** 4.3·10¹⁵ flops for moment n = 40 and 5.1·10¹⁷ for moment n = 60. These are minutes to hours per iteration even at the H200's ~47 TF/s.
* **SOS n = 40 runs, but at the edge.** It fits with 1.6 GB to spare. The GPU assembly then has no room and falls back to the CPU, which made each iteration 30–110 s.
* **Host memory and BRISK's own rule.** BRISK's rule, M ≤ half the job's memory limit, also needs 2 × 8m² of host memory.

**8. Does cuLoRADS gain from the rank-one optimum?**

* **Yes, in memory and reach.** Its qualified solutions are numerically rank one, so it stores the n = 60 moment matrix (order 1,891, 1.15M constraints) as factors in 1.9 GiB and solves it in 3–10 minutes. No dense IPM can attempt that.
* **But it does not translate into reliable accuracy or speed.** It fails on every raw instance, where the rank-one optimum has a huge norm. On scaled instances it qualifies only 12 of 27 configurations. Where both qualify it is faster than cuSKY only at n = 30.
* **The factor is not small.** It keeps 50–1,519 columns (its rank heuristic) rather than exploiting rank one explicitly.

**9. Recommendation for large-scale random POP benchmarks.**

* **Up to n = 40:** use the SOS formulation with cuSKY's direct IPM, which qualified every configuration at every target, at the lowest time and memory per instance.
* **Beyond n = 40:** a low-rank moment method such as cuLoRADS is the only GPU option measured that runs, but only on scaled polynomials.
* **Results must be checked independently with node3's max normalization.** The solvers' sum-normalized tests are up to 70× more lenient here.
* **Benchmarks should publish the scaled variant** (α = ‖x_local‖), and report objective accuracy in the original scale separately from E.

**10. Most valuable improvements to cuSKY, from these results.**

1. **A memory path beyond 8m².** In order of expected payoff:
   * a packed (triangular) Schur complement, which halves memory: moment n = 35 (78 GB), and SOS n = 40 with room;
   * a multi-GPU or out-of-core Cholesky: the four H200s of a node (564 GB) would hold moment n = 40 (443 GB), and with packed storage also SOS n = 50 (400 GB);
   * the chordal/clique structure of the moment form where it exists.
2. **GPU assembly that fits next to a near-full M.** Chunked buffers, so that n = 40 SOS keeps the GPU assembly instead of 30–110 s CPU iterations.
3. **Formulation choice.** Pick the SOS (dual) form automatically when it has fewer rows: BRISK's presolve already detects moment structure.
4. **A node3-aware stopping option**, so that OPTIMAL means node3 ≤ tol. cuSKY was not caught by the difference here, but the PLATO campaigns showed it can be.
5. **Host-side robustness for small problems.** Fewer OpenMP threads for the host Schur path below order 3,000, where 12 threads busy-waiting cost up to 20× on shared nodes.

## 10. Assessment

**Strengths of cuSKY on this family.**

* **Reliability.** Every attempted configuration qualified in node3's measure at every target, raw or scaled, with status OPTIMAL agreeing with the independent check (72/72).
* **Determinism.** Verified by identical logs.
* **Cheap precision.** Going from 1e-4 to 1e-8 costs 0–40% more time in most cells.
* **The SOS formulation** halves its time and memory relative to the moment SDP.

**Weaknesses.**

* **Reach is capped by the dense Schur complement:** moment n ≤ 30 and SOS n ≤ 40 on a 141 GB H200, while the family goes to n = 60.
* **Near the cap it degrades.** CPU assembly at n = 40 SOS.
* **Small problems are exposed to host interference** on shared nodes.
* **cuLoRADS can be faster on mid-size scaled instances** (1.5–1.8× at n = 30), and it reaches sizes cuSKY cannot attempt.
