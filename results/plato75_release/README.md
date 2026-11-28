# Direct-IPM release on the 75 PLATO instances

The solver revision is `e2fb539e527f638c1655fb077444d3df2f3b2825`. The timed executable has SHA-256 `2c2de1e1d6fab7e7d75fd11f8e7acadfebcebe4c71de4aa87d300b869f01ed46`. The previous Direct-IPM measurements come from [the prior release data](../plato75_refresh/README.md) at repository revision `d6a31a33`.

A second clean build of the timed solver source reproduced all 30 allocated ELF sections, including the CPU instructions and embedded CUDA device code. Full-file SHA-256 values and section digests are in [the build verification](build-verification.json).

Each solve used one NVIDIA H200, 12 pinned AMD EPYC 9374F cores and 128 GiB of host memory. Both executables were built on Intel Xeon Platinum 8480CL hosts with GCC 12.2.0 and CUDA 12.9.1. All input hashes matched the [75-instance manifest](../plato75/manifest.json).

| Tolerance | Previous at target | Release at target | Previous raw SGM₁₀ | Release raw SGM₁₀ | Change | Previous scored SGM₁₀ | Release scored SGM₁₀ |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1e-4 | 75/75 | 75/75 | 6.21 s | 6.18 s | -0.5% | 6.21 s | 6.18 s |
| 1e-6 | 73/75 | 73/75 | 6.90 s | 6.90 s | -0.02% | 9.84 s | 9.83 s |
| 1e-8 | 68/75 | 68/75 | 8.80 s | 8.77 s | -0.4% | 22.73 s | 22.74 s |

Raw SGM₁₀ uses the median end-to-end time for every input and a 10-second shift. The scored column charges 10,800 seconds for each failure to meet that column’s requested tolerance. A negative time change means the release was faster. The first timed run wrote X and y. If it took less than 60 seconds, two more timed runs followed. Solver and outer limits were 3,600 and 4,500 seconds.

The sum of the 75 per-instance medians increased at all three tolerances. At 1e-4 it went from 581.8 to 610.1 seconds, at 1e-6 from 656.0 to 679.7 seconds, and at 1e-8 from 929.7 to 951.6 seconds.

The release produced 667 timed runs. The same independent checker evaluated the first solution for each of the 225 release cells and the corresponding saved solution from each of the 225 previous cells. Accuracy uses the maximum absolute value of the six sum-normalized DIMACS residuals on the original input. The default run omitted `-tol`. The stricter runs used `-tol 1e-6` or `-tol 1e-8`.

## Per-instance agreement

- **1e-4**. 75/75 target verdicts and 75/75 first-run solver statuses agree. The independently recomputed primal objectives agreed exactly for every input at this tolerance.
- **1e-6**. 75/75 target verdicts and 75/75 first-run solver statuses agree. The independently recomputed primal objectives agreed exactly for every input at this tolerance.
- **1e-8**. 75/75 target verdicts and 75/75 first-run solver statuses agree. The independently recomputed primal objectives agreed exactly for every input at this tolerance.

The primal X files were byte-identical across all 225 comparisons. Two dual y files differed, for biomedP and taha1b at 1e-6. Independently recomputed dual objectives agreed exactly in all 225 comparisons. The maximum DIMACS residual differed only for biomedP at 1e-6, from 9.565797334717458e-07 to 9.565797473285558e-07. [Solution-file SHA-256 digests](solution-hashes.csv)

[Per-instance statuses, timings, objectives and checked errors](release-comparison.csv) · [Statistics](comparison.json) · [All parsed release runs](runs_parsed.json) · [Release solution checks](checks) · [Previous solutions rechecked](previous_checks) · [PLATO scoring analysis](analysis/plato75_analysis.json)

## Reproduction

Prepare the solver with `bash tools/prepare_sources.sh && bash build.sh cusky`. The [benchmark runner](../../bench/plato75_current/run_release.py) supports 32 shards. On a node with the hardware and memory above, pin one shard to 12 cores and invoke the runner with `solve OUTPUT --index INDEX --binary PATH --warmup TINY`. Supply `tiny.dat-s` from cuLoRADS 1.1.0 and the original input files. The `--inputs` option accepts a directory containing the manifest basenames.

For each shard run `check OUTPUT --index INDEX --binary PATH --previous PREVIOUS_RAW`, with the previous first-run solutions in `PREVIOUS_RAW/INSTANCE/TOL/r1/solutions/`. Run `python bench/plato75_current/import_release.py OUTPUT SOLVER_COMMIT BINARY_SHA256`, then `bash bench/plato75_current/analyze_pairs.sh` and `cd website && npm run data && npm run verify:data && npm run build`. The CPU BRISK paired measurements and the structured A/B measurements are from their respective recorded builds.
