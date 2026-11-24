# cuSKY vs cuLoRADS 1.1.0 on the 75 PLATO sparse-SDP instances: the current results

These are the numbers the website shows (`website/scripts/export-data.mjs` reads `analysis/` and `err6_in_cone/`).

**DIMACS error.** max_j |err_j| of the six DIMACS errors, recomputed from the original data with Z = C − A*(y)
(`tools/dimacs_check.py`). err1 and err2 are divided by 1 + Σ|b_i|, and err3 and err4 by 1 + Σ|C_ij|.

## Results

| view | cuSKY | cuLoRADS | SGM₁₀ cuSKY | SGM₁₀ cuLoRADS | ratio |
|---|---|---|---|---|---|
| PLATO-style, default tolerances (S8 vs L5) | 75 accurate (≤ 1e-4) | 49 accurate, 21 a, 4 f, 1 t | 10.2 s | 101.1 s | 9.9× |
| 1e-4 (S4 vs L4) | **75** solved | 37 | 7.23 s | 756.2 s | 104.6× |
| 1e-6 (S6 vs L6) | **73** | 21 | 11.5 s | 2,367.8 s | 205.8× |
| 1e-8 (S8 vs L8) | **69** | 12 | 22.0 s | 4,660.6 s | 211.4× |

* **Timing:** end-to-end process wall times; the solvers' own reported times are in `analysis/`.
* **Counted time:** an unsolved result counts 10,800 s. In the PLATO-style view, a (error > 1e-4) counts its time, and f (> 1e-2 or failed) and t (time-out) count 10,800 s.

## The runs

* **cuSKY:** build d11 (`bin/cusky-d11`, sha256 2fd5060d…).
  * Settings: BRISK's primal–dual direct interior-point method (`CUSKY_DIRECT_ONLY=1`), `-mixed 0`, the GPU settings
    `CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000`.
  * Configurations: `-tol 1e-4`, `1e-6` and `1e-8` (S4, S6 and S8; S8 also for the 1e-8 view).
  * These are the runs of configuration A of `results/structured_direct_ipm` (2026-11-23; runs, logs and checks there).
* **cuLoRADS 1.1.0:** the released binary in an Ubuntu 22.04 container: L5 (its default), L4, L6 and L8 (`--phase2Tol`).
  * These are the runs of `results/plato75` (2026-11-15/16).
  * Each timed run's saved solution was checked with the exact-sum checker (`results/dimacs_checker_fix_2026-11-23/recheck/plato75`).
* **Common to both:**
  * the same 75 canonical inputs (`results/plato75/manifest.json`);
  * NVIDIA H200 nodes (driver 610.57.04, CUDA 12.9.1, 2 × Xeon Platinum 8480CL), one run per GPU, 12 cores pinned on the GPU's NUMA node;
  * solver limit 3600 s, wall limit 4500 s;
  * three runs when the first took under 60 s (the median counts).
* **Determinism:** every repeated cuSKY run reached the same iterations, status and objective (`audits` in the analysis).
* **GPU time:** cuSKY 1.83 H200-hours, cuLoRADS 33.5.

## Files and rebuilding

* `runs_parsed.json`, `runs_parsed.csv`: every timed run of both solvers. cuSKY's runs were parsed by
  `bench/plato75/parse_runs.py` (configurations S4, S6, S8); cuLoRADS's records are those of `results/plato75`.
* `checks/<config>`: relative links to the checks.
* `analysis/`: `bench/plato75/analyze.py` (unchanged rules; `PLATO75_CUSKY_D=S8`) and `plato_page_compare.py`.
  The site uses the views A_sum to D_sum, the DIMACS error. The analysis also lists the max-abs (node3) views A to D.
* `err6_in_cone/`: the same analysis with err6 counted only for X and Z in the cone.

To rebuild, run `bash bench/plato75_current/build.sh` on a compute node, then `npm run data && npm run verify:data` in `website/`.
