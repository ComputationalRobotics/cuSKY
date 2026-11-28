# cuSKY vs cuLoRADS on the 75 PLATO sparse-SDP instances: protocol

The current H200 measurements for the SDP default of `1e-4` and the two stricter tolerances are in the [current results](../results/plato75_refresh/README.md) and [paired BRISK comparison](../results/brisk75_paired/README.md). The experiments documented below give the historical measurements for their respective builds.


This is the protocol of the 75-instance comparison. The campaign ran on 2026-11-15/16, and its results are in [RESULTS_PLATO75.md](RESULTS_PLATO75.md).

It is separate from the historical 73-instance BRISK vs cuSKY campaign (2026-11-13/14) in [RESULTS.md](RESULTS.md), which keeps its numbers. Where this work found a problem in that campaign's inputs, it is recorded under [Corrections to the historical campaign](#corrections-to-the-historical-campaign).

Scripts are in `bench/plato75/`, data and logs in `results/plato75/`, and the checker is `tools/dimacs_check.py`.

## 1. The benchmark: PLATO's sparse-SDP page

The page is plato.asu.edu/ftp/sparse_sdp.html, dated 9 Nov 2026 and archived in `results/plato75/source/` (SHA-256 5199cb6e…). Its stated setup:

* 75 instances.
* CPU codes ran on an AMD Ryzen 9 5900X; cuLoRADS 1.1.0 ran on a B200 with a Xeon 8570.
* "maxtime = 10800s/3600s", that is, CPU / GPU codes.
* Errors are the 7th DIMACS Challenge measures (plato.asu.edu/dimacs/node3.html).
* Flags: "a" means a DIMACS error > 1e-4; "f" means a DIMACS error > 1e-2, counted as 10,800 s; "m" means memory exceeded, counted as 10,800 s.
* The ranking is by "scaled shifted geometric means", with CPU and GPU codes ranked separately.

### The rules, checked against the page's own table

`bench/plato75/plato_rules_check.py` and `test_scoring.py` recompute the published ratios from the page's own table. These rules reproduce the CPU group's published ratios (1, 1.89, 11.4, 6.55, 14.6, 11.0, 53.9) within 1.2%:

* shift 10 s;
* "f" and "m" counted as 10,800 s;
* "a" counted at its time, with no penalty;
* groups ranked separately.

The page leaves four things open:

* **"t" is undefined.** cuLoRADS's time-out on sensor_1000 ran 7,231 s with `--timeSecLimit 7200`. Counting "t" as 40,000, 10,800 or 3,600 s gives a GPU-group ratio of 1.45, 1.48 or 1.50 against the published 1.43. Because the table rounds times to whole seconds, the rule cannot be pinned down from the page.
* **The "solved of 75" row disagrees with the table** for four codes. A recount gives SDPT3 68, cuLoRADS 72 and COPTPUB 70 (page: 69, 73, 71), and CSDP 68 (page: 69).
* **"Given are total CPU seconds", but the listed times are each solver's own reported time.** For BRISK that is its `Time:` line: presolve and solve, without reading the file (prob_2_4_0: 6.95 s listed as 7, against 11.6 s elapsed). For cuLoRADS it is its "Problem Solved (t seconds)" line: the solve only, without reading (23.7 s), the GPU transfer (1.7 s) or the final evaluation (3.4 s). The scopes therefore differ between solvers.
* **cuLoRADS's "Problem Solved" is printed even after a time-out** (sensor_1000), so it is not a success signal.

## 2. The 75 instances

`bench/plato75/make_manifest.py` writes `results/plato75/manifest.{csv,json}`. For each instance it records:

* the source URL and the archive's SHA-256;
* the canonical input file, as a symlink in `plato75_inputs/canonical/`, with its SHA-256;
* the conversion applied;
* the structure as read back by the independent reader;
* the identity evidence: our BRISK 1.6.5 run on the canonical file against PLATO's BRISK, MOSEK and COPT logs.

Both solvers read the same canonical file.

* **70 instances:** the official `.dat-s` from plato.asu.edu/ftp/sdp/, unmodified (gunzip only).
* **hamming_8_3_4, hamming_9_5_6, torusg3-15:** the DIMACS SeDuMi `.mat`, read directly by both solvers. The earlier `.dat-s` conversions (`analysis/sedumi_to_sdpa.py`) wrote F0 = c instead of F0 = −c. That turns min c'x into max c'x, a different problem; for hamming_8_3_4 the optimum becomes ≈ 0 instead of −25.6.
* **biomedP:** the DIMACS graph converted to PLATO's min-bisection form. Its objective agrees with PLATO's BRISK, MOSEK and COPT logs.
* **prob_2_4_0, prob_2_4_1:** regenerated with PLATO's unmodified MATLAB scripts in MATLAB R2015b. BRISK 1.6.5's iteration table on the regenerated files is identical to PLATO's log in every printed digit. The details are in `results/plato75/generated/README.md`.

## 3. Solvers and configurations

### cuSKY

* Binary: `bin/cusky-b33`.
* Settings: the final 73-instance campaign's candidate, with BRISK's policies unchanged (`campaign.conf`, `CAND_ENV`, `-mixed 0`).
* Threads and limit: `-threads 12 -v -timelimit 3600`.
* Libraries: CUDA 12.9.1 toolkit (cuBLAS, cuSOLVER); host OpenBLAS 0.3.34.

### cuLoRADS 1.1.0

This is the version on the PLATO page: github.com/COPT-Public/cuLoRADS, release v1.1.0, Apache-2.0.

* **Distribution:** a binary-only Julia application bundling the CUDA 13.3 runtime.
* **Integrity:** archive SHA-256 6f055f88…7496c, equal to the published `.sha256` file and to GitHub's asset digest. The internal SHA256SUMS manifest also passes.
* **Container:** its executable needs glibc ≥ 2.34 and FASRC's Rocky 8 has 2.28. It therefore runs in a Singularity container of the Docker Official Image `ubuntu:22.04`, with `--nv` and a clean environment; cuLoRADS's integration notes provide for containers.
  * The image is pinned by digest: linux/amd64 manifest `sha256:45e9ddc6895604674618a409ca9f73d301da8fdb75fe330e8e9a27b3b219e4ad` (tag 22.04 on 2026-11-15), Ubuntu 22.04.5 LTS, glibc 2.35.
  * SIF SHA-256 `5a79dae308b9bb285d85547fff1dba320b0f03dcd89ca96776b86b2c16bfafe1`, pulled by `bench/plato75/culorads/pull_sif.sbatch`.
  * Starting the container takes 0.24–0.66 s (smoke test). The cuLoRADS process inside it is timed separately.
* **Settings:** defaults, as on the PLATO page, apart from `--phase2Tol` in views B–D and `--timeSecLimit 3600`.

### What the smoke tests established

`bench/plato75/culorads/smoke.sbatch` (job 60948200, one H200) and the re-check `recheck_smoke.sbatch` (job 60953707) found:

* **The GPU is reachable from the container**, the package's own checks pass (`verify_install.sh`, including SHA256SUMS), and the official example solves.
* **Objective convention.** With its defaults cuLoRADS reports the objectives of min ⟨C,X⟩ with C = −F0 for `.dat-s` and of min c'x for SeDuMi `.mat`, the same as BRISK. Its objectives on tiny, G48mc, theta102, hamming_9_5_6 and NH2- agree with our BRISK runs on the same files.
* **Fixed start-up cost.** A run on the 2×2 example takes about 10.3 s end to end, mostly start-up and the built-in warm start.
* **Saved solution.** `<stem>.out.mat` is a MATLAB 7.3 (HDF5) file:
  * `primal_sdp`: a cell of factors, one per PSD block, stored r×n by HDF5 (n×r in MATLAB);
  * `primal_lp`: the LP part, stored as an empty array when there is no LP block;
  * `dual`: the dual vector, sign +1 in our convention for both input formats.
* **The saved dual is scaled.** After k re-optimization rounds (the log shows k boxes "Re-optimization Phase I: ALM"), the saved `dual` is exactly 10^j times the dual of the original problem, for an integer j with 0 ≤ j ≤ k. The primal factors and the printed objectives are in the original scale.
  * Usually j = min(k,3): the factor grows tenfold per round and stops at 1,000. Through phase B this held for 352 of 354 runs (k from 0 to 12).
  * The two exceptions are neu3g (k = 3) and vibra4 (k = 6), both with `--phase2Tol 1e-4` and j = 2.
  * In every run, b'y of the saved dual divided by the log's own dual objective is an exact, positive power of ten.
* **How the checker unscales the dual.** It divides the saved dual by 10^j, where 10^j is that ratio, required to be a power of ten to within 1e-4 in log₁₀ and to have 0 ≤ j ≤ k.
  * This recovers exactly the dual whose objective cuLoRADS printed; the check then evaluates that vector independently.
  * When the ratio is undefined (a printed dual objective of 0) or not a power of ten, the checker falls back to 10^min(k,3) and flags the run.
  * Every check records k, j, the ratio and the rule used (`dual_scale`).
* **How the rule evolved during the campaign.**
  * The smoke tests had k ≤ 2, so the first rule was 10^k.
  * Phase A showed 23 runs with k > 3, where 10^k disagreed with the cross-check. They were recomputed with 10^min(k,3); the superseded results are kept as `*.superseded-kcap3`.
  * Phase B produced the two exceptions above. They were recomputed with the final rule; the superseded results are kept as `*.superseded-rule2`.
  * At the end, every solution is checked again by the final checker into a fresh directory, so that one checker version produced all results.
* **Printed errors use sums.** cuLoRADS's printed "primal infeasibility (DIMACS)" uses BRISK's normalization (1 + Σ|b_i|): on NH2- it equals our sum-normalized err1 to all printed digits. In the campaign's theta102 run (L5 r1), its printed primal infeasibility, dual infeasibility and primal dual gap equal the checker's sum-normalized err1, err4 and err5 to every printed digit. So its printed errors use the sum normalization, not node3's. Across all 552 runs, the audit in `results/plato75/dimacs_audit/` (2026-11-16) found differences:
  * its printed gap equals the checker's |err5| (507 to all 7 digits, the rest within 0.6%);
  * its printed primal infeasibility can leave out a structured constraint's residual;
  * on multi-block problems its printed dual infeasibility sums the blocks' eigenvalue violations.

  The protocol never uses the printed values.
* **cuLoRADS is not deterministic.** Two runs of theta102 took different paths (one re-optimization round against none; final dual objectives −38.38952 and −38.33881). Each cuLoRADS run is therefore checked on its own.

### Configurations

| view | threshold | cuSKY | cuLoRADS |
|---|---|---|---|
| A, PLATO-style | flags a/f | S8: default, tol 1e-8 | L5: default, phase2Tol 1e-5 (PLATO's setting) |
| B | 1e-4 | S4: `-tol 1e-4` | L4: `--phase2Tol 1e-4` |
| C | 1e-6 | S6: `-acc low` (1e-6) | L6: `--phase2Tol 1e-6` |
| D | 1e-8 | S8D: default (1e-8), S8 run again | L8: `--phase2Tol 1e-8` |

S8D repeats S8 so that view D's pair also runs back to back on one GPU. cuSKY is deterministic, so S8D's solution is S8's; the analysis checks that every S8D run ends at the same iterate as S8.

In every view, each solver's documented tolerance option is set to the view's threshold, and nothing else is changed.

One optional cuSKY configuration is reported separately: S8p (`CUSKY_MFTRY_GPU=1`) on theta12, theta102, theta123 and neosfbr30e8.

## 4. Execution

* **Hardware:** H200 nodes (4× H200 141 GB, 2× Xeon Platinum 8480CL, 1 TB, driver 610.57.04).
* **One job per GPU** (`campaign.sbatch`: one H200, 16 cores, 240 GB). Several jobs share the work.
* **Phases, one per view, in order:** A (S8 + L5), B (S4 + L4), C (S6 + L6), D (S8D + L8). In each phase a job claims the next unclaimed instance (longest first) and runs that phase's pair on its own GPU. Each comparison's two solvers therefore always run on the same physical GPU and node. Complete views come first.
* **Interleaving.** Run 1 of both solvers, cuSKY first on even queue positions and cuLoRADS first on odd ones; then the repeats in the same order.
* **One run at a time.** The two solvers never share the GPU.
* **CPU allocation.** Both solvers are pinned to the same 12 cores on the GPU's NUMA node.
* **Repeats.** A configuration whose first run took under 60 s runs three times, and the median run is reported. Otherwise it runs once. There are no two-run medians, because cuLoRADS is not deterministic: the median of two outcomes would be ill-defined.
* **Warm-ups.** CUDA, and the container's first start, are warmed up once per job and not recorded.
* **Limits.** Each solver's own limit is 3,600 s, PLATO's GPU maxtime. An outer limit of 4,500 s sends SIGINT, then SIGKILL 300 s later.
* **Budget.** You approved 40–70 H200 GPU-hours. No new (phase, instance) is claimed once the campaign's jobs have used 56 GPU-hours in all (`sacct`); runs in progress finish. If the campaign is not complete at that point, the remaining work is reported, not estimated, and waits for your decision.
* **Resume.** An instance whose job ended before finishing it can be taken over (`PLATO75_RESUME=1`). Finished runs are kept, and an interrupted run's files are renamed `*.partial-<job>`, never deleted.
* **Pilot.** Before the campaign, a pilot runs the whole pipeline on four instances with a 300 s limit, in its own directories (`results/plato75/pilot/`). Its runs are not part of the results.

What is recorded, per run:

* the command, wall time, exit status and load average;
* peak RSS (`/usr/bin/time -v`);
* peak GPU memory: `nvidia-smi` sampled every 100 ms, the whole device (the job owns it), minus the base before the run;
* for cuLoRADS, also the time inside the container.

Each job also records the GPU UUID, node, CPU and environment.

### Timing

* **Primary:** end-to-end wall time of the solver process, including reading the input and CUDA start-up. For cuLoRADS this is the process inside the container. The container's own start is reported separately; it is an artefact of the host's old glibc.
* **Secondary, PLATO-style:** each solver's own reported time, with the differing scopes noted in section 1.

### Solutions

* Timed cuSKY runs write no solution. Writing the dense X and Z as text costs up to 25 s on G60_mb, so it would distort the timings.
* Each cuSKY configuration then runs once more writing X and y. cuSKY is deterministic, and the verification log must equal the timed runs' logs.
* cuLoRADS writes its low-rank factors in every run, and each run is checked on its own.

## 5. The independent check (`tools/dimacs_check.py`)

The check uses the original input, numpy and scipy, and no solver code. It applies the same rules to both solvers:

* The problem: min ⟨C,X⟩ s.t. ⟨A_i,X⟩ = b_i, X ⪰ 0, with LP blocks.
  * SDPA: C = −F0.
  * SeDuMi: a PSD block is vectorized column-major and symmetrized.
* The primal X:
  * cuSKY: X as written by BRISK (`-x`).
  * cuLoRADS: X_k = U_k U_kᵀ from the saved factors, plus the LP part.
* The dual y:
  * cuSKY: y as written by BRISK (`-y`).
  * cuLoRADS: the saved `dual` with sign +1, divided by 10^j, the exact power of ten by which it exceeds the dual whose objective the run printed (0 ≤ j ≤ k after k re-optimization rounds; see "What the smoke tests established"). Every check records k, j, the factor, b'y of the saved dual, the log's own dual objective and whether the two agree (`dual_scale`).
* The dual slack: Z := C − A*(y) for both solvers (node3's rule for codes without Z).
* The errors are node3's six. Its ‖a‖₁ is defined as "the absolute value of the largest component":
  * err1 = ‖A(X)−b‖₂ / (1+‖b‖_max)
  * err2 = max(0, −λmin(X)) / (1+‖b‖_max)
  * err3 = 0
  * err4 = max(0, −λmin(Z)) / (1+‖C‖_max)
  * err5 = (⟨C,X⟩−b'y) / (1+|⟨C,X⟩|+|b'y|)
  * err6 = ⟨X,Z⟩ / (1+|⟨C,X⟩|+|b'y|)
* **Qualification uses max_j |err_j|.**
  * This includes |err6| always, as BRISK's own test does (`brisk_acc_err`), although node3 defines err6 only when err2 = err4 = 0.
  * The literal reading counts err6 only when X and Z are in the cone to rounding (`PLATO75_ERR6=in_cone`, a sensitivity check). It leaves views B–D unchanged and changes view A for cuLoRADS on one instance (RESULTS_PLATO75.md, section 13).
* **The checker itself was audited on 2026-11-16** against both solvers' printed errors (`results/plato75/dimacs_audit/`).

BRISK prints its "DIMACS errors" normalized by Σ|b_i| and Σ|C_ij| instead (`problem.c:1772`). That is more lenient by up to the number of constraints, or of entries of C: 1,200× for trto4, 33,280× for hamming_8_3_4. The checker reports both versions. Its BRISK-normalized values reproduce the earlier checker (`tools/check_dimacs.py`) and BRISK's logs to rounding (regression test in `results/plato75/checker_tests/`).

The checker also reports the rounding scale of each eigenvalue computation (eps·n·max|λ|) and of ⟨X,Z⟩ (Σ|X_ij Z_ij|). These identify errors at the level of floating-point noise.

A small DIMACS error does not bound the objective's error when Z has a huge norm; diamond_patch is the example (RESULTS.md, "diamond_patch's objective"). Objective agreement is therefore reported separately, and no objective bound is claimed as certified.

## 6. The views

These are the rules in `bench/plato75/scoring.py`, tested by `test_scoring.py`:

* **A, PLATO-style.** S8 against L5. Flags come from the recomputed errors (a > 1e-4; f > 1e-2 or a failed run; t a time-out). "f" and "t" count 10,800 s, and "a" counts its time. The SGM₁₀ uses the primary times, the solvers' reported times (PLATO's way) and the outer wall times. As a sensitivity, time-outs are also counted at 3,600 s.
* **B, C, D.** A run counts as solved only if it ended within the limit and its recomputed max |DIMACS| is at most 1e-4, 1e-6 or 1e-8. Otherwise it counts 10,800 s. Solver status messages are not used.
* **A cell** (one solver, one view, one instance) is the median run: the middle of three runs by counted time, or the single run. With three runs, an instance counts as solved when at least two runs qualify.
* **SGM₁₀** = exp(mean log(t + 10)) − 10 over all instances with results for both solvers. Ratios follow PLATO's "1 is fastest".

### Which normalization

node3 defines its normalizing "‖a‖₁" as "the absolute value of the largest component of a" (the archived page, verbatim). BRISK and cuLoRADS both print errors normalized by sums of absolute values instead.

PLATO's own flags follow neither rule exactly. On the page, cuLoRADS's "a" flags agree with its printed max error > 1e-4 on 62 of 70 instances. Eight more instances are flagged although cuLoRADS printed errors of 1e-5 to 6e-5. Objective accuracy does not explain the flags either: fap09's objective is 8% off BRISK's without a flag. How PLATO judges solutions cannot be fully reproduced from its published logs.

Therefore:

* Views B–D qualify with node3's normalization (the "official" errors).
* Every view is also computed with the sum normalization ("A_sum" … "D_sum"), labelled as the alternative.
* View A is reported under both, since PLATO's practice sits closer to the sum normalization.

## Corrections to the historical campaign

The final 73-instance campaign (RESULTS.md) solved hamming_8_3_4 from the converted `.dat-s`. That file is a different problem: its optimum is ≈ 0, not PLATO's −25.6, because of the sign error described in section 2. The BRISK vs cuSKY comparison on that instance is still a like-for-like comparison of the two solvers on the same file, but it is not PLATO's hamming_8_3_4. The instance takes about 1 s, so the historical totals are essentially unaffected. Its numbers are left as they were and the instance is marked.
