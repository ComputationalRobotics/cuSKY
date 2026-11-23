# PLATO75 facial-reduction instances: DIMACS errors on the reduced problem with the IPM's own Z (2026-11-20)

For the 20 PLATO75 instances where BRISK's presolve applies facial reduction, the earlier native-Z check (`results/plato75_direct_ipm_psd_lifted/`) lifted the interior-point method's reduced dual slack Z̃ back to the problem as read. The lift is exact on the face, but off the face the dual residual C − A*(y) − Z is that of BRISK's rebuilt duals, not of the solve (err3 up to 1.2e11).

This check measures the six DIMACS errors (node3, max normalization) on the problem the method actually solved: after facial reduction, the last presolve stage. It uses the returned point X̃, ỹ there and the method's own Z̃, with no lift and no map. The analysis is [REPORT.md](REPORT.md).

## What was run

* **Build d9** = d8 (`Direct-IPM` branch, 28f7ec0d) + `tools/apply_zreduced_hooks.py`: the opt-in export `CUSKY_ZREDUCED=<prefix>` (the solve is unchanged; see the self-checks below).
* **One verification run per cell:** 20 instances × the four configurations of the Direct-IPM campaign (Direct-default, Direct-S4, -S6, -S8), unchanged (`bench/plato75_reduced/campaign.conf`), on a `gpu_h200` node, as the d8 final verification.
* **Each run writes, besides the earlier files (X, y, C − A*(y), the PSD-lifted Z):**
  * `<name>.red.dat-s`: the reduced problem, SDPA sparse. It is copied, unscaled, at the entry of `problem_prepare`, and BRISK's scaled data is recomputed from the copy and compared bit for bit.
  * `<name>.red.X`, `<name>.red.y`: the returned point on it.
  * `<name>.red.Zn` with `.meta.json`: the native Z̃ of the point whose y is returned.
  * `<name>.red.Xcap`: that point's own X (different from X̃ when the returned X is a polish).
  * `<name>.red.meta.json`: stages, self-checks, BRISK's norms, the solver's own errors on the reduced problem.
* **Checks:** `tools/dimacs_check.py`, unchanged, on the reduced problem with `--native-z`. The original problem was checked again as well.
* **Exact recheck (the primary values):** the checker adds ⟨C,X⟩, each A_i(X) and each entry of C − A*(y) as a running sum in input order (`np.bincount`). On a dense problem with cancellation that loses more than the quantity measured. On biomedP after facial reduction it reported ‖Ã(X̃) − b̃‖₂ = 1.39e-7; the exact value is 2.8e-11. `bench/plato75_reduced/exact_recheck.py` recomputes the sums exactly:
  * ⟨C,X⟩, A(X) − b and ⟨b,y⟩: exact products (TwoProduct) added with `math.fsum`;
  * C − A*(y) − Z and ⟨X,Z⟩: accumulated in extended precision, with a rounding bound.

  It takes λmin(X), λmin(Z) and the norms from the checker. It was run for all 80 cells (reduced problem with X̃; reduced problem with the captured X; problem as read with the lifted Z) and for the 55 instances without facial reduction (the d8 final verification's solutions, problem as read).

## Contents

| Path | What |
|---|---|
| `REPORT.md` | the results and their reading |
| `analysis/cells.csv`, `cells.md`, `summary.json` | per cell and per configuration (`bench/plato75_reduced/analyze_reduced.py`) |
| `runs/` | the verification runs: logs, metadata, `verify.tsv` (comparison with the d8 references: log, X, y, Z bitwise) |
| `checks/<config>/<instance>.red.json` | the check on the reduced problem: top level Z̃ := C̃ − Ã*(ỹ), key `native_z` the method's own Z̃ |
| `checks/<config>/<instance>.redcap.json` | the same with the captured point's own X |
| `checks/<config>/<instance>.redtb.json` | the trace-bound-row variant (3 instances; see REPORT.md) |
| `checks/<config>/<instance>.orig.json` | the problem as read, with the run's X, y and the PSD-lifted Z |
| `checks/<config>/<instance>.{red,cap,orig}.exact.json` | the exact recheck of the three pairs above (key `native_z`: own or lifted Z; key `recon`: Z := C − A*(y)) |
| `checks/Direct-default/biomedP.*.exact_v1.json`, `checks/Direct-S6/biomedP.*.exact_v1.json`, `checks/Direct-S8/neu1.*.exact_v1.json` | the first exact recheck (⟨C,X⟩, A(X) − b only), which found the summation problem |
| `checks_nonfr/<config>/<instance>.orig.exact.json` | the exact recheck of the 55 instances without facial reduction (d8 final solutions) |
| `analysis/nonfr_cells.csv` | those 220 cells: the checker's values (earlier) against the exact ones |
| `checks/{Direct-S8,Direct-default}/hand.orig.recon_eig.json`, `checks/Direct-S6/tiger_texture.orig.recon_eig.json` | λmin of Z := C − A*(y) formed in extended precision (`recon_eig_recheck.py`), where the checker's double Zr could have moved err4 across the threshold (it does not) |
| `functest/exact/` | smoke tests of the exact recheck on small cells (neu1, fap09): **not a result** |
| `functest/` | the functional test of the export on nine small cells (an A100 slice, 6 threads): **not a result** |
| `logs/` | Slurm logs |

Solutions: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions/<config>/verify/`.

## Reproduction

From `~/cuSKY` (scripts in `bench/plato75_reduced/`):

```
bash tools/prepare_sources.sh                                     # brisk/ = BRISK 1.6.5 + all hooks (apply_zreduced_hooks.py last)
BUILD_TAG=d9 srun -p test -c 16 --mem=16G -t 00:30:00 bash build.sh cusky
VR_QUEUE=$PWD/bench/plato75_reduced/queue_fr80.txt VR_RUNS=$PWD/results/plato75_reduced_z/runs \
  VR_CONF=$PWD/bench/plato75_reduced/campaign.conf VR_SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions \
  VR_REF_SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_final \
  VR_REF_RUNS=$PWD/results/plato75_direct_ipm_psd_lifted/verify_final sbatch bench/plato75_reduced/verify_runs.sbatch
sbatch bench/plato75_reduced/check_reduced.sbatch
sbatch bench/plato75_reduced/exact_all.sbatch; sbatch bench/plato75_reduced/exact_nonfr.sbatch
~/cusky-bench-env/bin/python3 -I bench/plato75_reduced/analyze_reduced.py --queue bench/plato75_reduced/queue_fr80.txt \
  --sol /n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions --checks results/plato75_reduced_z/checks \
  --verify-tsv results/plato75_reduced_z/runs/verify.tsv --out results/plato75_reduced_z/analysis
```
