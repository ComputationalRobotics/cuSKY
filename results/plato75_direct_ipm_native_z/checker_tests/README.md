# Tests of the extended checker (`tools/dimacs_check.py`, 2026-11-18)

The Direct-IPM experiment extends the independent checker in two ways:

* **Native Z.** With `--native-z ZFILE`, the six DIMACS errors are also computed with the solver's own dual slack Z (result key `native_z`). Then err3 = ‖C − A*(y) − Z‖_F / (1 + ‖C‖_max) is evaluated from the data, and err4 and err6 use that Z.
* **Fail-closed readers.** A malformed solution file is rejected instead of being read as zeros. A native Z is used only when its metadata file vouches for it.

The existing result keys (`dimacs`, `max_abs_dimacs`, …) keep their meaning: the reconstructed convention Z := C − A*(y).

## Unit tests: `tools/test_dimacs_check.py`

```
~/cusky-bench-env/bin/python -I tools/test_dimacs_check.py
```

The test builds a small SDPA problem (PSD blocks of order 4 and 3, an LP block of 2) and a point. Its Z equals C − A*(y) − Rd, with a chosen nonzero dual residual Rd. The checks:

* the reconstructed errors equal the formulas, with err3 = 0;
* the native errors equal the formulas, with err3 = ‖Rd‖_F / (1 + ‖C‖_max), and ‖Rd‖_F is recovered from the data;
* the sum-normalized err3 is correct;
* a native Z equal to C − A*(y) gives the reconstructed errors;
* every fail-closed case:
  * metadata missing, not vouching, or vouching for fewer blocks;
  * a block not native;
  * no recorded line count, or a truncated file;
  * 5 columns, a block or index out of range, a non-integer index;
  * an off-diagonal LP entry, a duplicated entry, a NaN;
  * no matrix file;
* the command line:
  * missing metadata leaves native invalid while the reconstructed check stands;
  * a malformed X makes everything invalid.

Result on 2026-11-18: 29 checks, 0 failures.

## Regression on historical solutions: `bench/plato75_direct/checker_regression_hist.sbatch`

The extended checker was run on historical solutions and its results compared with `results/plato75/checks_final/` field by field, timings excepted (`bench/plato75_direct/compare_check_json.py`). Job 61868201 used checker SHA-256 7ccc0beb… and covered:

* cuSKY S8 verification solutions of theta102, 1dc.1024, swissroll, hamming_9_5_6 (SeDuMi `.mat`), G48mc, torusg3-15 (`.mat`) and biomedP (a large dense block);
* cuLoRADS L5 r1 runs of theta102, hamming_9_5_6, 1dc.1024 and G48mc, with the dual rescaling.

All 11 checks are **identical**. The sample list also named "NH2-", which is not an instance's file name (the file is `NH2-.1A1.STO6G.r14`), so those two lines of the output are errors of the list, not of the checker.

Outputs: `hist_regression/` and `hist_regression-61868201.out`.
