# The DIMACS checker fix (tools/dimacs_check.py, revision 2026-11-23)

**The defect.** Until this revision the checker summed ⟨C,X⟩, each A_i(X) and each entry of C − A*(y) as a running sum in input order (`np.bincount`); its docstring claimed compensated summation. On a dense problem with cancellation, that sum's rounding exceeds the quantity being measured. The case where it showed: biomedP after facial reduction, with 21M dense entries and about 3,000 terms per constraint, against b_i = 1.

| biomedP (Direct-default) | old checker | exact |
|---|---|---|
| ‖A(X) − b‖₂, the reduced problem | 1.39e-7 | 2.8e-11 |
| err1 (node3), the reduced problem | 6.9e-8 (fails 1e-8) | 1.4e-11 |
| ⟨C̃,X̃⟩ relative error | 1.5e-9 | – |

Found on 2026-11-20 (`results/plato75_reduced_z/REPORT.md`, "The exact recheck").

## What changed

* **Exact sums:** ⟨C,X⟩, every A_i(X) − b_i and b'y.
  * Each product v·x is split into its rounded value and its exact error (Dekker's TwoProduct). Each constraint's terms are then added with `math.fsum`.
  * Each result is the exact value of the data and the point, rounded once.
* **C − A*(y)** (the reconstructed Z, and the native check's residual C − A*(y) − Z) is accumulated entry by entry in x87 extended precision (eps 1.1e-19), products included, then rounded once. An a posteriori bound of that rounding is reported (`Zr_rounding_bound_fro`, native `Rd_rounding_bound_fro`). ⟨X,Z⟩ is summed in extended precision.
* **Free variables (SeDuMi K.f):** previously rejected; now read. The dual cone of ℝᶠ is {0}.
  * With the checker's rule Z := C − A*(y) (err3 = 0, applied to every solver), z_f = c_f − A_f'y must be 0. Its violation max|z_f| enters err4, as the λmin of the split pair (z_f, −z_f), which is how a solver that splits free variables (BRISK, cuSKY) measures it. ⟨X,Z⟩ in err6 includes x_f'z_f.
  * The alternative convention z_f := 0 is reported under `free.zero_slack`. That is the slack a solver with native free variables returns: the residual goes to err3 as a 2-norm, and err4 and err6 cover the cone blocks only.
  * The free variables' residual norms, ‖x_f‖ and x_f'z_f are reported too. The native-Z check refuses problems with free variables, because a split free variable's native Z is not mapped. The cuLoRADS reader refuses them too.
* **Many blocks:** the problem is held in one flat layout, and eigenvalues are computed in batches of equal-order blocks. Every per-block scan over all entries is gone, from validation, the readers and the sums. A problem with 18,875 PSD blocks (PushT MF) checks in seconds.
* **Unchanged:**
  * the error definitions, both normalizations (node3 and BRISK's sum), every JSON key and the command line;
  * the eigenvalues (LAPACK, double precision, with the scale eps·n·max|λ|);
  * the readers' fail-closed rules.
* **New keys:** `checker_revision`, `summation`, `rp_max_abs`, `Zr_rounding_bound_fro`, `free`; `problem_summary.free_size`.

## Validation

1. **Unit tests**, two files, both passing:
   * `tools/test_dimacs_check.py`, the existing file (native Z, fail-closed readers, basis check): 0 failures.
   * `tools/test_dimacs_check_exact.py`, new: 0 failures. It covers:
     * cancellation that a running sum gets wrong by 1, now exact;
     * a SeDuMi file with K.f, K.l and K.s against the definitions computed independently, in both free-variable conventions, plus a hand case where the free variable decides err4;
     * 3,001 blocks against a per-block brute force;
     * a shuffled block file.
2. **Against the independent exact recheck of 2026-11-20:** `bench/plato75_reduced/exact_recheck.py`, separate code. It covers all 300 PLATO75 Direct-IPM d8 cells (problem as read, native Z) and the 80 reduced problems; see `compare_exact.txt`.
3. **Old against new on the same solutions** (`compare_oldnew.txt`): 21 pairs, covering
   * PLATO75 d8 cuSKY: dense, many-block, LP + SDP and SeDuMi inputs, with native Z;
   * random-POP cuSKY (SeDuMi) and cuLoRADS;
   * PLATO75 cuLoRADS L5.

### Results (regression job 63151725, 38 min on a 16-core test node)

* **Unit tests:** 0 failures in both files.
* **Fixed checker against the exact recheck,** 380 cells (`compare_exact.txt`):
  * ⟨C,X⟩ and b'y are identical in all 380.
  * err1, err2, err4 and err5 (native and reconstructed) agree to 2.8e-15 relative or better. The exception is the three trace-row instances' reduced err1 and err2, which the recheck computed in its trace-row variant by design.
  * Native err3 agrees to 1.2e-9 relative. The largest difference (reduced biomedP) is 1.7e-19 against an extended-precision bound of 5.3e-16.
  * err6 differs by up to 4e-6 relative, only where ⟨X,Z⟩ cancels. The absolute differences are at most 1e-20 of Σ|X∘Z|: the order of extended-precision summation.
  * Reconstructed err4: the recheck had taken λmin of the old checker's double Zr; the fixed Zr is accurate to its bound. For example biomedP is 1.6e-11 against 3.6e-11, and hand 1.33e-9 against 1.61e-9 (bound 3.9e-10).
  * **0 verdict changes** at the cells' thresholds.
* **Old against new,** 21 pairs (`compare_oldnew.txt`):
  * **One verdict change:** biomedP S8 at 1e-8, from 6.93e-8 (the old rounding) to 2.39e-9.
  * Everywhere else, in both normalizations and for the native Z, max |DIMACS| is equal to three digits.
  * Residuals at the old rounding level move: G60_mb 1.27e-9 → 1.23e-9, trto4 4.0e-10 → 3.7e-10, theta123 1.4e-15 → 3.9e-16.
  * Running time is unchanged: G60_mb 418 → 417 s, biomedP 332 → 327 s.
* **Earlier results:**
  * The reduced-problem study of 2026-11-20 already used exact values, so it is unchanged. Its correction of the PLATO75 Direct-IPM count for C − A*(y) at 1e-8 (54 → 55, biomedP) stands.
  * The cuSKY vs cuLoRADS PLATO75 checks of 2026-11-16 (`results/plato75/checks_final`, 789 checks, old checker sha256 a95eb18c…) and the random-POP checks (162) were rechecked in full with the fixed checker (sha256 ec828e9d…); see the next section.

### The full recheck of the historical artifacts (job 63190159, 2026-11-23)

`bench/checker_fix/recheck_hist.sbatch` runs the campaigns' own check scripts unchanged, with only the output directories redirected to `recheck/`. The old results are untouched. `bench/checker_fix/compare_hist.py` then compares each old JSON with the new one for the same solution: `recheck/compare_hist.{txt,json,csv}`. The run took 1,107 s for PLATO75 and 79 s for random POP on 16 cores.

* **951 cells** (PLATO75: cuSKY S4/S6/S8 and cuLoRADS L4/L5/L6/L8, 789; random POP: 162). All are valid under both checkers.
* **One verdict change** across 1e-4, 1e-6 and 1e-8 in both normalizations: **cuSKY S8 biomedP, node3 at 1e-8**. The value goes from 6.93e-8 (the old rounding) to 2.39e-9, so the cell now passes. cuSKY's historical node3 count at 1e-8 on PLATO75 (view D, S8D) is therefore one higher with the fixed checker. The report of 2026-11-16 stands as written; this note corrects it.
* **max |DIMACS| (PLATO75):**
  * node3: identical in 369 cells; changed by more than 1e-6 (relative) in 31 and by more than 1e-3 in 5.
  * sum: changed by more than 1e-3 in 9 cells, all well away from a threshold. Examples: G48_mb S8 node3 2.99e-10 → 2.25e-11; 1et.2048 S8 sum 7.5e-13 → 2.1e-13; NH2- S8 3.40e-9 → 3.53e-9.
* **Random POP:** max |DIMACS| changed by at most 7.9e-5 (relative), with no verdict change.
* **⟨C,X⟩ and b'y:** the largest relative changes, 1.8e-3 and 2.4e-5, are on rose15 S8, whose objective is about 2e-10. The absolute change is 3.7e-13, the old running sum's rounding.

## Files

| Path | What |
|---|---|
| `old_checker/dimacs_check.py` | the committed checker (git HEAD 28f7ec0d, sha256 b8da1328…) |
| `oldnew/{old,new}/<tag>.json` | old and new results on the sample; `compare_oldnew.{txt,json}` |
| `plato75_d8/<cfg>/<inst>.json`, `plato75_reduced/<cfg>/<inst>.json` | the fixed checker on the 380 PLATO75 cells; `compare_exact.{txt,json}` |
| `smoke/` | first smoke tests (neu1 native + reduced/basis checks, a cuLoRADS random-POP point, PushBox with free variables) |
| `logs/` | Slurm logs, with the scripts as run in `logs/env/<job>/` |

Scripts: `bench/checker_fix/{regress_exact.sh, regress_oldnew.sh, regress.sbatch, compare_exact.py, compare_oldnew.py}`.
