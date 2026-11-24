# The Direct-IPM experiment: data and reproduction

The report is [docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md](../../docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md) and the brief is [experiments/Direct_IPM_experiment_prompt.txt](../../experiments/Direct_IPM_experiment_prompt.txt). The historical data in `results/plato75/` are not modified.

## Contents

| Path | What it is |
|---|---|
| `runs/<config>/r<k>/<instance>.{log,err,meta,time_v,gpumem}` | The timed runs (`config`: Direct-default, Direct-S4, Direct-S6, Direct-S8) |
| `runs/<config>/verify/` | The verification runs, which wrote the solution |
| `runs/runs.tsv` | One line per run |
| `runs/claims/` | The work claims of the jobs |
| `runs/env/<job>/` | Each job's environment (GPU, CPU, driver, libraries, configuration, the scripts it ran) |
| `logs/` | The campaign jobs' standard output |
| `checks/<config>/<instance>.json` | The independent check of each verification solution: reconstructed Z and native Z (`native_z`) |
| `checks/CHECKER_SHA256.txt` | The checker the checks used |
| `analysis/direct_cells.csv` | One row per (configuration, instance): time, status, engine audit, presolve, native-Z availability and source, errors under both conventions, qualification, the historical cuSKY and cuLoRADS cells, the reason a cell is not qualified |
| `analysis/direct_runs.csv` | Every run |
| `analysis/direct_tables.md` | The per-cell table |
| `analysis/direct_summary.json` | Counts, SGM₁₀, availability and failure reasons, deltas |
| `analysis/*.png` | The plots |
| `pilot/` | The H200 pilot on the seven historical S4 failures, laid out the same way |
| `tests/direct_only/<job>/` | The tests of the direct-only mode |
| `tests/znative/<job>/` | The tests of the native Z |
| `checker_tests/` | The checker's tests and its regression on historical solutions |

Solution matrices (`*.X`, `*.y`, `*.Zn`, `*.Zr`) are not in the repository (`.gitignore`). The campaign's solutions, with the native-Z metadata `*.Zn.meta.json`, are on scratch:

* `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions/<config>/verify/`;
* the pilot's: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions_pilot/`.

## Reproducing

1. **Build.** `bash tools/prepare_sources.sh`, then `BUILD_TAG=d4 srun -p test -c 16 --mem=24G -t 00:40:00 bash build.sh cusky`. The binary used is `bin/cusky-d4`, SHA-256 608f1fe5…cc5f.
2. **Tests.** Run on gpu_test:

   ```
   sbatch --export=ALL,TAG=d4 bench/plato75_direct/test_direct_only.sbatch
   sbatch --export=ALL,TAG=d4 bench/plato75_direct/test_znative.sbatch
   python3 tools/test_dimacs_check.py
   ```

3. **Pilot.** `bash bench/plato75_direct/pilot.sh 2`, then `bash bench/plato75_direct/pilot.sh check`.
4. **Campaign.** Submit `sbatch bench/plato75_direct/campaign.sbatch` once per H200 (four were used). The configurations are in `bench/plato75_direct/campaign.conf` and the queue in `bench/plato75_direct/queue.txt`.
5. **Checks.** `sbatch bench/plato75_direct/check_all.sbatch`.
6. **Analysis.** `~/cusky-bench-env/bin/python -I bench/plato75_direct/analyze_direct.py`. For the pilot, set `PLATO75D_RUNS`, `PLATO75D_CHECKS`, `PLATO75D_OUT` and `PLATO75D_QUEUE`.

The two modes are environment variables of the cuSKY binary; both are off by default:

* `CUSKY_DIRECT_ONLY=1`: the factored interior-point method only;
* `CUSKY_ZNATIVE=<file>`: write the native Z with `<file>.meta.json`.
