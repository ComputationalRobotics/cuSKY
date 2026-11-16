# cuSKY vs cuLoRADS on the 75 PLATO sparse-SDP instances: data and reproduction

The protocol is [docs/BENCHMARK_PLATO75.md](../../docs/BENCHMARK_PLATO75.md) and the results are in [docs/RESULTS_PLATO75.md](../../docs/RESULTS_PLATO75.md). This directory holds everything they are computed from. The scripts are in `bench/plato75/` and the checker is `tools/dimacs_check.py`.

## Contents

| path | what it is |
|---|---|
| `source/` | The archived PLATO page (9 Nov 2026), its error definitions (node3), the PLATO solver logs, the MATLAB generators of prob_2_4_*, cuLoRADS's release metadata |
| `manifest.csv`, `manifest.json` | The 75 instances: source, canonical input and its SHA-256, conversion, structure, identity evidence (`make_manifest.py`) |
| `generated/` | The reproduction of prob_2_4_0 and prob_2_4_1 in MATLAB R2015b |
| `checker_tests/` | Regression tests of the checker against the earlier checker and BRISK's logs |
| `culorads_install/` | cuLoRADS 1.1.0: extraction, the container pull, the smoke test and its re-check |
| `pilot/` | The pilot (4 instances, 300 s limit) that validated the pipeline; not part of the results |
| `runs/` | The campaign: `<config>/r<k>/<instance>.{log,err,meta,time_v,gpumem,inner}`, cuSKY's verification runs `<config>/verify/`, `runs.tsv`, the job environments `env/<job>/` (GPU, CPU, driver, libraries, configuration, the scripts the job ran), the claims |
| `checks_final/` | The independent DIMACS check of every saved solution, all by the final checker (`CHECKER_SHA256.txt`; job 61065688): `<config>/<instance>.json` (cuSKY) and `<config>/<instance>.r<k>.json` (cuLoRADS). The analysis reads this directory |
| `checks/` | The same checks written incrementally during the campaign, partly by earlier checker versions; identical to `checks_final/` to a relative 1e-9 (`compare_checks.py`). Superseded dual-scale results are kept as `*.superseded-kcap3` and `*.superseded-rule2` |
| `runs_parsed.json`, `runs_parsed.csv` | One record per run (`parse_runs.py`) |
| `analysis/` | `plato75_analysis.json` (all views, audits; `checks_from` names the checks directory), `plato75_per_instance.csv` (75 rows), `plato75_runs.csv` (every run with its check), `tables.md`, `report_facts.md` (the other numbers the report quotes), `plato_page_compare.{md,csv}` (our cuLoRADS times against PLATO's), `plots/` |
| `dimacs_audit/` | The audit of the DIMACS computation (2026-11-16): the checker against both solvers' printed errors (`crosscheck_printed.txt`), diagnoses of the runs where cuLoRADS's printout differs from its saved solution, and the err6 sensitivity analysis (`err6_in_cone/`); its README gives the verdict |
| `logs/` | The campaign jobs' standard output |

Large files stay outside the repository, on the lab's scratch space:

* the canonical inputs: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical/`;
* cuLoRADS and its container: `/n/netscratch/hankyang_lab/Lab/yukuanwei/culorads/`;
* the saved solutions: `/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions/`.

## Reproducing

All solver and checking work runs in Slurm jobs. The Python steps that only read JSON and logs run anywhere with `~/cusky-bench-env` (`bench/plato75/requirements-bench.txt`).

1. **Inputs.** Download the PLATO archives and DIMACS files listed in the manifest, regenerate prob_2_4_* as in `generated/README.md`, then:

   ```
   sbatch bench/plato75/make_manifest.sbatch
   ```

   This checks every file against the SHA-256 in the manifest.
2. **cuLoRADS.** Download release v1.1.0 from github.com/COPT-Public/cuLoRADS and check its SHA-256. Then:

   ```
   sbatch bench/plato75/culorads/extract.sbatch
   sbatch bench/plato75/culorads/pull_sif.sbatch
   sbatch bench/plato75/culorads/smoke.sbatch
   ```

   `pull_sif.sbatch` pulls `ubuntu:22.04` by digest.
3. **The campaign.** `bench/plato75/campaign.sbatch`, one H200 per job, several jobs in parallel; they share `bench/plato75/queue.txt`.
4. **The checks.**

   ```
   python3 bench/plato75/parse_runs.py
   sbatch --export=ALL,PLATO75_CHECKS=$HOME/cuSKY/results/plato75/checks_final bench/plato75/check_all.sbatch
   python3 bench/plato75/compare_checks.py results/plato75/checks results/plato75/checks_final
   ```
5. **The analysis.**

   ```
   export PLATO75_CHECKS=$HOME/cuSKY/results/plato75/checks_final
   python3 bench/plato75/analyze.py
   python3 bench/plato75/plots.py
   python3 bench/plato75/make_tables.py      # also refreshes the 75-row appendix of docs/RESULTS_PLATO75.md
   python3 bench/plato75/report_facts.py
   python3 bench/plato75/plato_page_compare.py
   ```

   The scoring rules are in `bench/plato75/scoring.py`, with tests in `test_scoring.py`.
