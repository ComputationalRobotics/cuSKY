# cuSKY and BRISK 1.6.5 on all 75 PLATO instances

Each of the 150 pairs runs CPU BRISK and GPU cuSKY sequentially on the same node and the same 12 AMD EPYC 9374F cores. cuSKY uses one NVIDIA H200 (141 GB). The driver checks the CPU model, GPU model and input SHA-256 before timing. The two tolerances are 1e-8 and 1e-6. Each solver goes first in 75 pairs.

BRISK was compiled from the unmodified 1.6.5 source with the repository's reference build on an AMD EPYC 9374F. It uses its release defaults for factorization. cuSKY uses the fixed build from commit 9b1c39a2 and the FP64 direct IPM settings used in the cuLoRADS comparison. Both receive the same input, tolerance, 12 solver threads, one OpenBLAS thread, 3,600 s solver limit and 4,500 s outer limit.

Each solver first warms up on an excluded example. A first end-to-end time under 60 seconds triggers two additional timed runs. All timed runs request the same primal and dual outputs. The default DIMACS checker recomputes the six errors of each returned point against the canonical input, outside the timed run. The displayed time, status and error come from the middle run ordered by process wall time. The separate reported-time field is the solver's timer for that same run. The total and 10-second-shifted geometric mean include elapsed times for all 75 instances without scoring penalties. The tables report solver status and independently verified accuracy separately.

[Per-instance CSV](../../website/public/data/brisk75_instances.csv) · [Summary](summary.json) · [Timing samples, hardware, binary checksums and solution checks](runs.json) · [Canonical inputs](../plato75/manifest.json)

The initial scheduler assigned 55 instance/tolerance pairs twice. Before retiming, we froze the [list of all affected pairs](retest-plan.json) using assignment counts alone. Both earlier assignments for each affected pair were excluded. Disjoint GPU jobs reran all 55 pairs with the same protocol. The summary records the excluded assignment IDs. The sample file contains the selected measurements for all 150 pairs.

For a fresh reproduction on FASRC, set `BRISK75_DIR` to an empty shared scratch directory. Run `bench/plato75_current/brisk_pair.sbatch run` as array indices 0–149, requesting an H200 and the Genoa host constraint. The driver builds the reference binary once on an EPYC 9374F and checks its hash on every node. Alternatively, use `pack` with a zero-based array and set `BRISK75_SHARDS` to the number of tasks to process disjoint groups sequentially. On CPU nodes, `check` verifies one index and `check-ready` checks completed pairs. If an interruption or duplicate assignment creates more than one initial attempt, use `seal` after all pairs have completed an initial run, then `retest` with disjoint shards before final verification. Collection checks that every affected pair used the designated rerun. To regenerate the summary and website data, run:

```sh
python bench/plato75_current/collect_brisk.py "$BRISK75_DIR" results/brisk75_paired
cd website
npm run data
npm run verify:data
```
