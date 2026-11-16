# Validation of a fresh clone (2026-11-16)

`bench/validate_clone.sbatch` checks the repository the way a user would get it, on one H200 node. It:

1. clones the repository;
2. runs `tools/prepare_sources.sh` and `build.sh all`;
3. runs the GPU backend's unit tests;
4. solves four PLATO instances with the 75-instance campaign's S8 configuration;
5. compares each log with the campaign's own S8 log of that instance, using `bench/compare_logs.py` (times and host facts removed).

## Result: passed (job 61089806, commit 525ab0c, holygpu8a12203)

* **Build:** cuSKY, the reference BRISK and the unit tests built from the clone.
* **Unit tests:** 0 failures (`61089806/unit.txt`).
* **Solves:** every log is identical to the campaign's.

  | instance | status | iterations | lines compared |
  |---|---|---|---|
  | NH3 | OPTIMAL | 17 | 55 |
  | G48_mb | OPTIMAL | 10 | 60 |
  | theta12 | OPTIMAL | 8 | 72 |
  | hamming_9_5_6 | OPTIMAL | 7 | 54 |

So the repository's sources reproduce the solver used in the benchmark campaigns (bin/cusky-b33). cuSKY is deterministic.

## Earlier attempts, kept as they ran

| job | commit | outcome | cause | fix |
|---|---|---|---|---|
| 61085444 | 3067b07 | failed at the clone ("Stale file handle") | `git gc --auto` was packing the new repository's loose objects on the login node while the compute node copied them | waited for the gc, then `git fsck --full` (clean) |
| 61086558 | 3067b07 | built; failed at the unit tests ("libcusolver.so.11: cannot open shared object file") | bin/test_backend had no rpath to the CUDA libraries; it only ran with a CUDA module loaded | 974f0ca: build.sh links it with the rpath, as bin/cusky |
| 61088075 | 974f0ca | built, unit tests passed; stopped before the first solve | in the validation script, `ls a.dat-s a.mat \| head -1` failed under `set -o pipefail` | 525ab0c |

The four jobs used 0.37 H200 GPU-hours.
