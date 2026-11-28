# cuSKY on the 75 PLATO sparse SDPs

All timings use an NVIDIA H200 and 12 pinned AMD EPYC 9374F cores. The SDP default is `1e-4`. All reported pass counts use the maximum absolute error of the six independently recomputed sum-normalized DIMACS errors. SGM₁₀ is the geometric mean of (time + 10 seconds), minus 10 seconds.

| Requested tolerance | Ordinary settings, at target | Ordinary end-to-end SGM₁₀ | Direct-IPM GPU preset, at target | Preset end-to-end SGM₁₀ before penalties | Preset score with penalties |
|---|---:|---:|---:|---:|---:|
| 1e-4 (default) | 75/75 | 8.94 s | 75/75 | 6.21 s | 6.21 s |
| 1e-6 | 72/75 | 10.52 s | 73/75 | 6.90 s | 9.84 s |
| 1e-8 | 66/75 | 12.74 s | 68/75 | 8.80 s | 22.73 s |

**Ordinary settings.** Each revision ran twice at each precision on the same hardware with reversed solver order, twelve threads, and primal/dual solution output. The solver received the requested tolerance and no internal time limit. The external wall limit was 3,600 s. Every saved solution was checked. Times use the two-run median per cell, then aggregate all 75 measured times. The [900 raw runs](PLATO-H200-default-runs.csv) retain the binary hashes and the six residuals. The [225 case comparisons](PLATO-H200-by-instance.csv) and [audit summary](audit_summary.json) also report variation, old and current results and compiler controls. Both revisions reached the same targets on the same instances. The ordinary build and the website preset build have different native compiler targets.

**GPU preset.** The current cuSKY binary was compiled on an Intel Xeon Platinum 8480CL, matching the earlier website build target. Each run used the FP64 direct-IPM preset, a 3,600 s solver deadline and 4,500 s wall limit. A first measured process time below 60 s triggered two further repetitions. The first repetition wrote the solution, and all repetitions reached the same status, iteration and objective signatures. Input digests match the [canonical manifest](../plato75/manifest.json). The [protocol](protocol.json) identifies the binary. [Parsed runs](runs_parsed.json) and [checker files](checks) contain 671 times and 225 independent solution checks. The analysis selects the median by counted time. Unqualified cells in equal-tolerance views receive 10,800 s.

**Reference solvers.** cuLoRADS 1.1.0 uses the [existing measured runs and saved-solution checks](../plato75_paired). It ran on the same GPU and CPU models in a separate allocation from the current cuSKY build. The [BRISK comparison](../brisk75_paired/README.md) timed each reference and cuSKY on the very same physical cores, with every repetition writing solution files.

**Reproduction.** From the repository root, run `bash bench/plato75_current/analyze_pairs.sh`. From `website/`, run `npm run data` and `npm run verify:data`. The [per-instance analysis](analysis/plato75_per_instance.csv) includes both normalization conventions, and the [run table](analysis/plato75_runs.csv) includes counted and measured inputs for the scoring calculations. The [numerical audit archive](audit-measurements.zip) includes the two compiler campaigns, timing and deadline controls, and their checks. The [Chinese report](cuSKY-H200-comparison.pdf) describes the paired revision comparison.

**Structured Direct-IPM comparison.** The [structured experiment](structured) uses the same current cuSKY binary for both arms and varies only `CUSKY_STRUCT`. It covers all 225 instance/tolerance combinations. Each pair runs on a single H200 and the same 12 physical cores with alternating arms. Its run table, per-arm six-error checks, summaries and hardware records are included. The aligned CPU BRISK and structured comparisons use independent timings.
