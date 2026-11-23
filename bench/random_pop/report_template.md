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

{{T9}}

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

{{T1}}

By variant:

{{T1b}}

Every one of the 162 planned configurations, by target (✓ qualified; nq finished, not qualified; TO time-out; RI resource-infeasible, not attempted; in parentheses E of the representative run):

**Target 1e-4**

{{T2-4}}

**Target 1e-6**

{{T2-6}}

**Target 1e-8**

{{T2-8}}

Figures: `plots/runtime_vs_n.png`, `plots/success_by_precision.png`, `plots/max_error_vs_n.png`.

## 7. Analysis

### 7.1 A. cuSKY: moment SDP against SOS SDP

The two files are primal and dual forms of the same relaxation. cuSKY's Schur complement has the order of the file's equality count: the SOS form has 17% (n = 10) to 45% (n = 60) fewer rows; at n = 30, 46,375 against 76,881.

{{T4}}

* **Time.** On the instances where both forms were attempted (n ≤ 30), the SOS form is faster. Over n = 15–30 the geometric means of moment/SOS time are 1.54 (1e-4), 1.53 (1e-6) and 1.72 (1e-8); the range is 1.07–4.57. The gain grows with n: at n = 30 it is 2.6–4.6× (raw) and 2.7–3.0× (scaled). At n = 10 both run on the host and the times (0.2–7.5 s) mostly show host noise (§7.11).
* **Memory.** The SOS form needs 2.2× less GPU memory (geometric mean, n = 20–30: n = 30 18.1 against 46.5 GiB). The difference is (m_moment/m_SOS)² ≈ 2.75 on the Schur complement alone, less the fixed overhead.
* **Accuracy.** Both forms qualified every configuration. The SOS form's E is often closer to the target (it tends to stop just inside it), the moment form's further below.
* **Reach.** The SOS form solves one more size, n = 40 (147 GB), whose moment form (443 GB) is out of reach.
* **Iterations.** Both forms need similar iteration counts: raw 10–25, scaled 5–14.

### 7.2 B. cuSKY against cuLoRADS on the moment SDP

{{T5}}

* **Where both qualify, the same target and instance** (6 pairs, all scaled):
  * cuSKY is faster at n = 15–25 (6.9× to 23.5×);
  * cuLoRADS is faster at n = 30 (1.5× at 1e-6 and 1.8× at 1e-8: 27.0 s against 41.1 s, 25.8 s against 45.4 s).
  * The geometric means of the cuLoRADS/cuSKY time ratio are 5.5 (1e-6, 4 pairs) and 2.0 (1e-8, 2 pairs). There is no such pair at 1e-4, where cuLoRADS qualified only n = 60, which cuSKY cannot attempt.
* **On the common feasible subset** (moment SDP, n ≤ 30, raw + scaled, 10 instances), cuSKY qualified 10/10 at every target. cuLoRADS qualified 0, 4 and 2. The SGM₁₀ ratios (cuLoRADS/cuSKY) are 1,371, 114 and 333. They are dominated by the penalties: cuLoRADS never qualifies on raw files.

{{T3}}

* **Larger instances.** cuLoRADS solves more of them because cuSKY cannot attempt them. For scaled n = 35–60, cuLoRADS qualified 6 of 12 configurations: n = 35 at 1e-6 and 1e-8, n = 40 at 1e-8, n = 50 at 1e-6, n = 60 at 1e-4 and 1e-8. cuSKY's moment form attempted none of them. cuSKY's SOS form solved n = 35 and 40 at all targets, in 67–2,363 s.
* **Accuracy where cuLoRADS stops early.** Yes, cuSKY reaches the target where cuLoRADS stops early, but not because cuSKY polishes longer. cuLoRADS's 1e-4 runs on scaled files stop by their own sum-normalized measure, yet leave a dual PSD violation of 3.5e-4 to 1.8e-3 in node3's measure; cuSKY's 1e-4 runs are within 1e-4 with an E of 1.4e-6 to 8.6e-5.
* **Rank one.** cuLoRADS's factor has 50–1,519 columns (its rank parameter), but its qualified solutions are numerically rank one: λ₂/λ₁ ≤ 1.2e-8 at 1e-8, ≤ 8.6e-7 at 1e-6, and 3.5e-5 for its one 1e-4 success. The rank-one optimum is what lets it hold a 1891 × 1891 moment matrix at n = 60 in 1.9 GiB: §7.6, §7.7 and question 8.

Performance profiles: `plots/performance_profiles.png`. In the cuSKY–cuLoRADS profile at every target, cuSKY reaches 1.0 at τ ≤ 2, cuLoRADS stays at ≤ 0.4.

### 7.3 C. Raw against scaled

{{T6}}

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

{{T7}}

Where the extra time goes, cuSKY:

{{T7b}}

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

{{T8}}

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

{{T11}}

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

{{T12}}

**Sensitivity (not the primary result): the sum normalization.** Under the solvers' own normalization, cuLoRADS would qualify 7 instead of 1 at 1e-4, and 7 instead of 6 at 1e-6. cuSKY's counts do not change.

{{T13}}

### 7.9 cuSKY's native (PSD-lifted) Z: a separate diagnostic

{{T10}}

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

{{T14}}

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
