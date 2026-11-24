# Logs of the random-POP benchmark: where everything is

* `logs/campaign-<job>.out`, `bigmem-<job>.out`, `rerun-<job>.out`, `check-<job>.out`, `harness-<job>.out`: the Slurm jobs'
  own logs (group claims and timings, the near-limit decision, the checks' one-line results).
* `runs/<config>/<rep>/<file>.log` and `.err`: each solver run's complete output (cuSKY: BRISK's log with cuSKY's GPU
  lines on stderr; cuLoRADS: its log); `.meta` (command, node, GPU UUID, cores, wall time, exit code, load, GPU memory base
  and peak), `.time_v` (`/usr/bin/time -v`: peak RSS, CPU time), `.gpumem` (nvidia-smi samples every 100 ms), `.inner`
  (cuLoRADS: start, end and exit code inside the container). `<config>` = S4, S6, S8 (cuSKY), L4, L6, L8 (cuLoRADS);
  `<rep>` = r1, r2, r3 (timed runs) or verify (cuSKY's run writing the solution).
* `runs/env/<job>/`: each job's environment (`env.txt`: GPU, driver, CPU, memory, libraries, configuration, queue),
  the GPU unit tests (`unit.txt`), the warm-up runs and the exact copies of the scripts the job ran (`scripts/`).
* `runs/nearlimit_pilot/`: the n = 40 SOS memory pilot (log, stderr, `DECISION.txt`, `DECISION.first-rule.txt`).
* `runs/GO_queue_main`: the pilot's validation record (written before the main groups were released).
* `runs/claims/`, `runs/rows/`, `runs/runs.tsv`: the work claims and per-run summary rows.
* `checks/<config>/<rep>/<file>.json` (and `.txt`): the independent DIMACS checks; `tightness/...`: the rank and
  tightness analysis; `checks/CHECKER_SHA256.txt`: the checker versions used.
* `sensitivity_rerun/runs/...`: the timing reruns, the same layout; `diag_n10/`: the host-thread diagnostic.
* Solutions (not in the repository): `/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions/<config>/<rep>/`
  (cuSKY: `<file>.X`, `.y`, `.Zr`, `.Zn`, `.Zn.meta.json`; cuLoRADS: `<file>/<file>.out.mat`).
