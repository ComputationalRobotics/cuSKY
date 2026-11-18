# The PSD-lifted native-Z experiment: data and reproduction

The report is [docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md](../../docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md). This experiment continues the Direct-IPM experiment, whose data in `results/plato75_direct_ipm_native_z/` and report [docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md](../../docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md) are not modified. The historical data in `results/plato75/` are not modified either.

## Contents

| Path | What it is |
|---|---|
| `tests/psd_lift/<job>/` and `test-<job>.out` | The tests of the PSD lift (`bench/plato75_direct/test_psd_lift.sbatch`). Job 61921094 is the final run, 26/26 passed. Jobs 61919312 and 61920236 are the earlier runs described in the report. |
| `tests/checker/test_dimacs_check.txt` | The checker's unit tests |
| `pilot/` | The H200 pilot: verification runs of G60mc, biomedP, fap09, swissroll, neu1 and taha1b in the four configurations, and diamond_patch at Direct-S6. `verify.tsv` compares each run with the Direct-IPM campaign (log, X, y, C − A'y). `checks/` holds the independent checks. |
| `regression55/` | Test 12: the verification runs of the 219 cells whose native Z the previous build already exported (55 instances, 54 at Direct-S6), repeated with the new build. `verify.tsv` compares each run with the previous campaign's: log, X, y, C − A'y and the native Z, bitwise. |
| `runs/` | The rerun: the 20 facial-reduction instances in the four configurations and diamond_patch at Direct-S6, under the full protocol (timed runs, repeats, the verification run). Also `runs.tsv`, `claims/`, `env/<job>/`, and `compare_d4.tsv` (each rerun cell against the previous campaign). |
| `checks/rerun/`, `checks/regress55/` | The independent checks (`tools/dimacs_check.py`) of the rerun's and the regression's verification solutions, with `CHECKER_SHA256.txt` |
| `analysis/lift_cells.csv` | The merged 300 cells, one row per (configuration, instance). Columns include provenance (`cell_source` reused or rerun, job IDs, builds, `regression_identical`), timing, the engine audit, and the six node3 and sum-normalized errors under both conventions. They also include PSD status, complementarity, the lift per cell, the residual split, and the historical cuSKY and cuLoRADS cells. |
| `analysis/lift_runs.csv` | Every timed run behind the cells |
| `analysis/lift_summary.json` | Counts, SGM₁₀ and error distributions |
| `analysis/lift_tables.md` | The per-cell tables |
| `analysis/*.png` | The plots |
| `logs/` | The jobs' standard output |

## Solution files

Solution matrices are not in the repository (`.gitignore`). These are `*.X`, `*.y`, `*.Zn` (Z_psd_lifted), `*.Zr` (Z_reconstructed), `*.Zn.reduced` (Z_native_reduced), `*.Zn.xcap.reduced` and `*.Zn.basis`. They are on scratch:

* the rerun: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_solutions/<config>/verify/`;
* the regression: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_regress55/<config>/verify/`;
* the pilot: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_pilot/<config>/verify/`.

The metadata `*.Zn.meta.json` (format `cusky-native-z/3`) sits next to each solution and is embedded in every check JSON (`native_z.metadata`).

## Reproducing

1. **Build.** Run `bash tools/prepare_sources.sh`, then `BUILD_TAG=d7 srun -p test -c 16 --mem=24G -t 00:40:00 bash build.sh cusky`. The binary used is `bin/cusky-d7`, SHA-256 `bce319404b51d3f23bc46ee73f30012500f27943361d1f62e7428547d8d0301a`. Without `CUSKY_ZNATIVE` the solve is that of the previous build: the tests' L0, and the regression's identical logs, X and y.
2. **Tests.**
   * `sbatch --export=ALL,TAG=d7 bench/plato75_direct/test_psd_lift.sbatch` (gpu_test);
   * `python3 tools/test_dimacs_check.py`.
3. **Pilot.** Submit `bench/plato75_direct/verify_runs.sbatch` with these settings:
   * `VR_QUEUE=bench/plato75_direct/queue_lift_pilot.txt`;
   * `VR_RUNS=results/plato75_direct_ipm_psd_lifted/pilot`;
   * `VR_SOLROOT=<scratch>/plato75_direct_psd_lifted_pilot`;
   * `VR_CONF=bench/plato75_direct/campaign_lift.conf`;
   * `VR_REF_SOL=<scratch>/plato75_direct_solutions`;
   * `VR_REF_RUNS=results/plato75_direct_ipm_native_z/runs`.

   Then run `bench/plato75_direct/check_all.sbatch` with `PLATO75D_SOLROOT`, `PLATO75D_CHECKS` and `PLATO75D_RUNS` pointing there, and `-o` inside this directory.
4. **Regression.** Same as the pilot, with `queue_regress55.txt`, `regression55/` and `<scratch>/plato75_direct_psd_lifted_regress55`. Three jobs share the queue.
5. **Rerun.** Submit `sbatch bench/plato75_direct/campaign_lift.sbatch` once per H200. It runs `campaign.sh` with `campaign_lift.conf` and `queue_fr20.txt`, then `campaign_lift_dp.conf` and `queue_dp.txt`. Then run `bash bench/plato75_direct/compare_rerun_d4.sh` on a compute node.
6. **Checks.** Run `check_all.sbatch` for the rerun and for the regression.
7. **Analysis.** Run `~/cusky-bench-env/bin/python -I bench/plato75_direct/analyze_lift.py`.

## The environment variables

Both are off by default.

| Variable | Effect |
|---|---|
| `CUSKY_DIRECT_ONLY=1` | Only the factored interior-point method runs |
| `CUSKY_ZNATIVE=<file>` | Writes Z_psd_lifted to `<file>`, its metadata, Z_native_reduced, the captured X and the basis |
