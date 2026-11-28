# Benchmark and experiment scripts

These scripts produced every number in [docs/RESULTS.md](../docs/RESULTS.md) and [docs/RESULTS_PLATO75.md](../docs/RESULTS_PLATO75.md). They are kept as they ran.

## Layout

| path | what it runs | results | documented in |
|---|---|---|---|
| `plato75_current/`, `structured_direct_ipm/refresh.py` | Current H200 comparisons, ordinary settings and structured A/B | `results/plato75_refresh/`, `results/brisk75_paired/` | [Current results and protocol](../results/plato75_refresh/README.md) |
| `plato75/` | **the 75-instance comparison, cuSKY vs cuLoRADS 1.1.0** (archived first campaign) | `results/plato75/` | [BENCHMARK_PLATO75.md](../docs/BENCHMARK_PLATO75.md), [RESULTS_PLATO75.md](../docs/RESULTS_PLATO75.md) |
| `plato75/culorads/` | cuLoRADS: extraction, the container pull by digest, smoke tests, the `.out.mat` inspector | `results/plato75/culorads_install/` | the protocol, section 3 |
| `plato75/gen/` | regenerating prob_2_4_0 and prob_2_4_1 with PLATO's MATLAB scripts (MATLAB R2015b) | `results/plato75/generated/` | its README |
| `plato_h200_final.{sh,conf,sbatch}`, `summarize_final.py` | **the final 73-instance campaign, cuSKY vs BRISK 1.6.5** (historical) | `results/plato_h200_final/` | RESULTS.md, "The final H200 PLATO campaign" |
| `plato_h200*.{sh,conf,sbatch}`, `summarize_plato.py` | rounds 1 and 2 of that campaign | `results/plato_h200/`, `results/plato_h200_r2/` | RESULTS.md |
| `stage*.sbatch`, `cand_*.sbatch`, `b*_test.sbatch`, `equiv_*.sbatch`, `sample_*.sbatch`, … | the development stages' measurements (equivalence, profiles, offloads, failure injection) | `results/<name>/` | RESULTS.md, by stage |
| `run_one.sh`, `run_one_sol.sh`, `pick_cores.py`, `cpuset.sh` | shared helpers: one timed run; the cores on the GPU's NUMA node | | |
| `compare_logs.py`, `compare_result.py`, `summarize_*.py` | log equivalence checks and summaries | | |

## The 75-instance comparison, step by step

The full procedure is in [results/plato75/README.md](../results/plato75/README.md). In short:

| step | what | how |
|---|---|---|
| 1 | inputs | `plato75/make_manifest.py` (`.sbatch`): download, verify and describe the 75 instances |
| 2 | cuLoRADS | `plato75/culorads/*.sbatch`: install it and its container, then the smoke tests |
| 3 | the campaign | `plato75/campaign.sbatch`, several jobs in parallel, one H200 each. They share `plato75/queue.txt` and claim instances atomically. Configurations, limits and the GPU-hour budget are in `plato75/campaign.conf`. Each job copies the scripts it runs into `results/plato75/runs/env/<job>/scripts/` |
| 4 | checks | `plato75/parse_runs.py`, then `plato75/check_all.sbatch`: the independent DIMACS check of every saved solution (`tools/dimacs_check.py`). `plato75/crosscheck_printed.py` and `plato75/diag_printed_vs_saved.py` compare the checker with the solvers' printed errors (`results/plato75/dimacs_audit/`) |
| 5 | analysis | `plato75/analyze.py`, `plots.py`, `make_tables.py`, `report_facts.py`, `plato_page_compare.py`. Scoring rules: `plato75/scoring.py`, tested by `test_scoring.py` |

## Site-specific paths

The scripts were written for FASRC's Cannon cluster at Harvard. They expect:

| path | holds | change it by |
|---|---|---|
| `~/cuSKY` (also written `/n/home00/yukuanwei/cuSKY`) | this repository | cloning to `~/cuSKY`, or replacing the path |
| `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical/` | the 75 canonical inputs (symlinks; `results/plato75/manifest.csv`) | regenerating `plato75/queue.txt` (`plato75/make_queue.py`), and editing `CANON` in `plato75/check_all.sbatch` |
| `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions/` | saved solutions (up to 100 MB each) | `PLATO75_SOLROOT` |
| `/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads/` | cuLoRADS 1.1.0 and its container | `CULORADS_PKG`, `CULORADS_SIF` in `plato75/campaign.conf` |
| `/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/` | inputs of the historical campaigns | the `.conf` files |
| `~/cusky-bench-env` | Python for the checker and analysis (`plato75/requirements-bench.txt`) | `python3 -m venv` plus `pip install -r` |
| `~/cuadmm-env/lib` | OpenBLAS 0.3.34 | `OPENBLAS_LIB` (`build.sh`) |

The Slurm partitions are `gpu_h200` (H200 nodes, the campaigns), `test` (builds and checks) and `gpu_test` (A100 slices, development). Other sites need their own partition names and module names (`CUSKY_MODULES` in `build.sh`).
