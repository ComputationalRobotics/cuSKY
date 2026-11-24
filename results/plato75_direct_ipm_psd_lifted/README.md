# The PSD-lifted native-Z experiment: data and reproduction

The report is [docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md](../../docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md). This experiment continues the Direct-IPM experiment, whose data in `results/plato75_direct_ipm_native_z/` and report [docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md](../../docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md) are not modified. The historical data in `results/plato75/` are not modified either.

## Contents

| Path | What it is |
|---|---|
| `tests/psd_lift/<job>/` and `test-<job>.out` | The tests of the PSD lift (`bench/plato75_direct/test_psd_lift.sbatch`). Job 61946264 is the final build d8, 29/29 passed. Job 61921094 is build d7, 26/26. Jobs 61919312 and 61920236 are the earlier d7 runs described in the report. |
| `tests/checker/test_dimacs_check.txt` | The checker's unit tests |
| `pilot/` | The H200 pilot: verification runs of G60mc, biomedP, fap09, swissroll, neu1 and taha1b in the four configurations, and diamond_patch at Direct-S6. `verify.tsv` compares each run with the Direct-IPM campaign (log, X, y, C − A'y). `checks/` holds the independent checks. |
| `regression55/` | Test 12 with build d7: the verification runs of the 219 cells whose native Z the previous build already exported (55 instances, 54 at Direct-S6). `verify.tsv` compares each run with the previous campaign's: log, X, y, C − A'y and the native Z, bitwise. |
| `runs/` | The rerun with build d7: the 20 facial-reduction instances in the four configurations and diamond_patch at Direct-S6, under the full protocol (timed runs, repeats, the verification run). Also `runs.tsv`, `claims/`, `env/<job>/`, and `compare_d4.tsv` (each rerun cell against the previous campaign). |
| `verify_final/` | The final verification runs of all 300 cells with build d8, the solutions the merged analysis uses. `verify.tsv` compares each with its reference: the previous campaign (d4) for the 219 reused cells, the d7 rerun for the 81 rerun cells. It was rebuilt from the files in one process (`bench/plato75_direct/rebuild_verify_tsv.sh`, job 61954916). The table the six jobs wrote concurrently over NFS lost 4 of 300 rows; it is kept as `verify.tsv.concurrent`. |
| `checks/final/` | The independent checks (`tools/dimacs_check.py`) of the 300 final solutions, the ones the analysis uses. `checks/rerun/`, `checks/regress55/` and `pilot/checks/` hold the checks of the d7 solutions. Each has `CHECKER_SHA256.txt`. |
| `analysis/lift_cells.csv` | The merged 300 cells, one row per (configuration, instance). Columns include provenance (`cell_source` reused or rerun, job IDs, builds, `regression_identical`), timing, the engine audit, and the six node3 and sum-normalized errors under both conventions. They also include PSD status, complementarity, the lift per cell, the residual split, and the historical cuSKY and cuLoRADS cells. |
| `analysis/lift_runs.csv` | Every timed run behind the cells |
| `analysis/lift_summary.json` | Counts, SGM₁₀ and error distributions |
| `analysis/lift_tables.md` | The per-cell tables |
| `analysis/*.png` | The plots |
| `logs/` | The jobs' standard output |

## Solution files

Solution matrices are not in the repository (`.gitignore`). These are `*.X`, `*.y`, `*.Zn` (Z_psd_lifted), `*.Zr` (Z_reconstructed), `*.Zn.reduced` (Z_native_reduced), `*.Zn.xcap.reduced` and `*.Zn.basis`. They are on scratch:

* the final verification (all 300 cells, build d8): `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_final/<config>/verify/`;
* the d7 rerun: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_solutions/<config>/verify/`;
* the regression: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_regress55/<config>/verify/`;
* the pilot: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_pilot/<config>/verify/`.

The metadata `*.Zn.meta.json` (format `cusky-native-z/3`) sits next to each solution and is embedded in every check JSON (`native_z.metadata`).

## Reproducing

1. **Build.** Run `bash tools/prepare_sources.sh`, then `BUILD_TAG=d8 srun -p test -c 16 --mem=24G -t 00:40:00 bash build.sh cusky`. Two binaries were used:
   * the final one, `bin/cusky-d8` (hooks v6), SHA-256 `148170d8587ce9937666eeabae615324c7aceb854ebfc4d6421bd99c5a58e22d`;
   * for the pilot, the first regression and the rerun, `bin/cusky-d7` (v5, commit d3b8c9a3), SHA-256 `bce319404b51d3f23bc46ee73f30012500f27943361d1f62e7428547d8d0301a`.

   Without `CUSKY_ZNATIVE` the solve is that of the previous build: the tests' L0, and the identical logs, X and y of every regression and final run.
2. **Tests.**
   * `sbatch --export=ALL,TAG=d8 bench/plato75_direct/test_psd_lift.sbatch` (gpu_test);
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
6. **Final verification.** Submit `verify_runs.sbatch` with `VR_CONF=bench/plato75_direct/campaign_final.conf`, `VR_RUNS=results/plato75_direct_ipm_psd_lifted/verify_final` and `VR_SOLROOT=<scratch>/plato75_direct_psd_lifted_final`:
   * on `queue_final_219.txt`, with the previous campaign as the reference (three jobs);
   * on `queue_final_81.txt`, with the d7 rerun as the reference (`VR_REF_SOL=<scratch>/plato75_direct_psd_lifted_solutions`, `VR_REF_RUNS=results/plato75_direct_ipm_psd_lifted/runs`; three jobs).
7. **Checks.** Run `check_all.sbatch` with `PLATO75D_SOLROOT=<scratch>/plato75_direct_psd_lifted_final`, `PLATO75D_CHECKS=results/plato75_direct_ipm_psd_lifted/checks/final` and `PLATO75D_RUNS=results/plato75_direct_ipm_psd_lifted/verify_final`.
8. **Analysis.** Run `~/cusky-bench-env/bin/python -I bench/plato75_direct/analyze_lift.py`, then `bench/plato75_direct/report_tables_lift.py` (which writes `analysis/report_tables.md`, the report's tables).

## The environment variables

Both are off by default.

| Variable | Effect |
|---|---|
| `CUSKY_DIRECT_ONLY=1` | Only the factored interior-point method runs |
| `CUSKY_ZNATIVE=<file>` | Writes Z_psd_lifted to `<file>`, its metadata, Z_native_reduced, the captured X and the basis |
