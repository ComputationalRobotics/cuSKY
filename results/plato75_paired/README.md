# Paired H200 results on all 75 PLATO sparse-SDP instances

This archived campaign supplies the measured cuLoRADS reference for the [current H200 comparison](../plato75_refresh/README.md). The cuSKY settings and timing below describe the earlier binary.


Every comparison runs cuSKY and cuLoRADS 1.1.0 consecutively on the same physical H200 and the same 12 pinned host cores. One Slurm allocation owns the GPU for the entire pair. Both solver processes use the same canonical input, CPU affinity and thread environment. The cuSKY executable was built from the changes in commit 9b1c39a2. Its SHA-256 and the host comparison are in [protocol.json](protocol.json). [pairs.json](pairs.json) records the node, GPU UUID, CPU cores and job for all 300 pairs.

The host selection trial ran both solvers on G48mc, prob_2_4_1 and theta12 at a requested tolerance of 1e-4. Across the six process wall times, the geometric mean was 12.25 seconds for the AMD EPYC 9374F and 14.96 seconds for the Intel Xeon Platinum 8480CL. The full benchmark used the EPYC 9374F. Pilot runs are excluded from all benchmark views.

| View | cuSKY tolerance | cuLoRADS tolerance | Scoring |
|---|---|---|---|
| A | 1e-8 | release default, 1e-5 | PLATO accuracy flags |
| B | 1e-4 | 1e-4 | error ≤ 1e-4 |
| C | 1e-6 | 1e-6 | error ≤ 1e-6 |
| D | 1e-8 | 1e-8 | error ≤ 1e-8 |

cuSKY uses the FP64 direct IPM throughout. Solver time limits are 3,600 seconds with a 4,500-second outer limit. Each job warms up both solvers on a separate input. Run order alternates across pairs. A first process wall time below 60 seconds triggers two more timed runs of that solver. The first run exports solutions for verification. cuLoRADS writes a solution on each return, and the checker reads each one. cuSKY's first solution is checked independently for each view, including its second 1e-8 experiment in view D. Process wall times include file reading and solver startup. For cuLoRADS they are measured inside the container. Checker runtime is excluded.

The website uses the maximum absolute value of the six sum-normalized DIMACS errors, recomputed from the original inputs. The existing scoring rules assign 10,800 seconds for failures and timeouts, and for runs missing the target in the accuracy-qualified views. They use a 10-second shift for geometric means. The historical 73-instance study and structured-IPM experiment have their own data sources.

[Per-instance results](analysis/plato75_per_instance.csv) · [Individual timed runs](analysis/plato75_runs.csv) · [Summary and audits](analysis/plato75_analysis.json)

To regenerate the comparison from the archived run records and solution checks:

```sh
PLATO75_DIR=results/plato75_paired bash bench/plato75_current/analyze_pairs.sh
cd website
npm run data
npm run verify:data
```

The cluster drivers are in `bench/plato75_current/`. `paired.sbatch` takes a case and a pair from the queue in `PLATO75_PAIRED_DIR`. `check_pair.sbatch` verifies the saved solutions for the same array index. `collect_pairs.py SCRATCH OUTPUT` accepts one complete, verified attempt per pair and records its hardware and checks. The inputs are identified by SHA-256 in `results/plato75/manifest.json`.
