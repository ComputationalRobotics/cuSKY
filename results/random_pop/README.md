# Random POP benchmark: cuSKY vs cuLoRADS 1.1.0

Degree-4 moment-SOS relaxations of Parrilo–Sturmfels random quartics, f(x) = Σ x_i⁴ + (all monomials of degree ≤ 3 with N(0,1) coefficients), n = 10, 15, 20, 25, 30, 35, 40, 50, 60 (seed 1), raw and rescaled (f_s(z) = α⁻⁴ f(αz)), each as a moment SDP and as an SOS (Gram) SDP. The analysis is [REPORT_RANDOM_POP.md](REPORT_RANDOM_POP.md).

## Contents

| Path | What |
|---|---|
| `REPORT_RANDOM_POP.md` | the report: protocol, results, answers to the ten questions |
| `manifest.csv`, `manifest.json` | every SDP file: SHA-256, m, block order, nnz, α, f0, f_local, memory estimate and class |
| `feasibility.tsv` | the memory class used by the campaign script (per file: cuSKY class, cuLoRADS class) |
| `runs.csv` | every executed run (timed runs r1–r3, cuSKY verification runs), parsed, with its own check where one exists |
| `metrics.csv` | one row per planned configuration (162 = 3 solver/formulations × 18 instances × 3 targets), attempted or not |
| `summary.csv` | aggregates per solver, formulation, variant and target; also on the common feasible subsets |
| `analysis.json` | everything above plus the performance-profile data (input of the plots and the report) |
| `plots/` | the figures (PNG and PDF) |
| `logs/` | Slurm job logs; the per-run solver logs are in `runs/` (index below) |
| `runs/<config>/<rep>/<file>.{log,err,meta,time_v,gpumem,inner}` | each run's solver log, stderr, metadata (command, node, GPU, wall time, exit code, GPU memory base/peak), `/usr/bin/time -v`, nvidia-smi samples, cuLoRADS's in-container time |
| `runs/env/<job>/` | each job's environment (GPU, driver, CPU, libraries, scripts used, unit tests) |
| `runs/nearlimit_pilot/` | the pilot that decided the n = 40 SOS files (DECISION.txt) |
| `checks/<config>/<rep>/<file>.json` | the independent DIMACS check of each saved solution |
| `tightness/<config>/<rep>/<file>.json` | moment-matrix eigenvalues, rank, x̂, f(x̂), objectives in the polynomial's convention |
| `sensitivity_rerun/` | timing sensitivity: every cuSKY timed configuration run once more on another H200 (logs must equal the primary ones; only the wall time is compared): **not the primary result** |
| `diag_n10/` | diagnostic: the n = 10 cuSKY runs repeated on a CPU node with 12 and 1 threads: **not a result** |
| `report_tables.md`, `report_facts.json` | the generated tables and numbers of the report |
| `harness_test/` | the harness test on gpu_test (an A100 slice, 600 s limit): **not a result** |

The solutions themselves (cuSKY X, y, reconstructed and native Z; cuLoRADS `.out.mat`) are on scratch: `/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions/<config>/<rep>/`.

Configurations: `S4`, `S6`, `S8` = cuSKY with `-tol 1e-4/1e-6/1e-8`; `L4`, `L6`, `L8` = cuLoRADS with `--phase2Tol 1e-4/1e-6/1e-8`. The file name says the formulation (`_moment`, `_sos`).

## Reproduction

All commands from `~/cuSKY` (branch `Direct-IPM`, commit 28f7ec0d; build `bin/cusky-d8`, SHA-256 148170d8…e22d). Scripts are in `bench/random_pop/`.

1. **Manifest and queues** (any CPU node):
   ```
   ~/cusky-bench-env/bin/python3 -I bench/random_pop/make_manifest.py ~/cuadmm-data/random_pop/mat results/random_pop
   ```
2. **Pilot and campaign** (one H200 per job on `seas_gpu` (`--gres=gpu:nvidia_h200:1`; the partition also has A100s); each job claims groups (target, n, variant) from the queues):
   ```
   RP_QUEUES="$PWD/bench/random_pop/queue_pilot.txt $PWD/bench/random_pop/queue_main.txt" sbatch bench/random_pop/campaign.sbatch
   ```
   Groups of `queue_main.txt` are taken only after `results/random_pop/runs/GO_queue_main` exists (created by hand once the pilot was validated).
3. **The near-limit files** (n = 40 SOS; one H200 and 320 GB of host memory):
   ```
   RP_BIGMEM_PILOT_ONLY=1 sbatch -t 01:30:00 bench/random_pop/bigmem.sbatch   # the pilot: GPU_FITS or RESOURCE_INFEASIBLE
   sbatch bench/random_pop/bigmem.sbatch                                      # the runs, if GPU_FITS
   ```
4. **Checks** (CPU; skips existing results):
   ```
   sbatch bench/random_pop/check_all.sbatch
   ```
5. **Timing sensitivity** (optional, separate):
   ```
   RR_QUEUE=$PWD/bench/random_pop/queue_rerun.txt sbatch bench/random_pop/rerun.sbatch
   RR_QUEUE=$PWD/bench/random_pop/queue_rerun_big.txt sbatch --mem=320G bench/random_pop/rerun.sbatch
   ```
6. **Analysis, tables, figures, report**:
   ```
   ~/cusky-bench-env/bin/python3 -I bench/random_pop/analyze.py
   ~/cusky-bench-env/bin/python3 -I bench/random_pop/report_tables.py
   ~/cusky-bench-env/bin/python3 -I bench/random_pop/plots.py
   ~/cusky-bench-env/bin/python3 -I bench/random_pop/assemble_report.py   # report_template.md + report_tables.md
   ```

Jobs of the campaign (all on `seas_gpu` H200 nodes, AMD EPYC 9374F hosts): campaign 62202006, 62202021, 62202024, 62202026; n = 40 SOS 62202029 (pilot), 62206402, 62223499, 62223502; sensitivity reruns 62229840, 62229872; checks 62203414, 62210794, 62223551, 62229359, 62230814; harness test 62194607 (gpu_test). Five jobs first submitted to `gpu_h200` were cancelled before they started (queue ~290 deep).

Environment: modules `cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01`; cuLoRADS 1.1.0 at `/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads/cuLoRADS-1.1.0-linux-x86_64` in the Ubuntu 22.04 Singularity image `ubuntu-22.04.sif` (SHA-256 5a79dae3…) next to it; Python `~/cusky-bench-env` (numpy 2.4.6, scipy 1.17.1, h5py 3.16.0, matplotlib 3.11.2).
