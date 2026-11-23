# SPOT contact-rich trajectory-optimization SDPs with cuSKY (2026-11-23)

The PushBox and PushT SDPs of `~/SPOT_TrajOpt_SeDuMi`: 60 SeDuMi files with free variables, from *Global Contact-Rich Planning with Sparsity-Rich Semidefinite Relaxations*, RSS 2025. Each was solved once by cuSKY (build d9, Direct-default configuration) and checked by the fixed DIMACS checker (`tools/dimacs_check.py`, revision 2026-11-23) in the official (node3) and the sum normalization.

The results and their reading are in [REPORT.md](REPORT.md). The checker fix is in [../dimacs_checker_fix_2026-11-23/README.md](../dimacs_checker_fix_2026-11-23/README.md).

The dataset has no 3D pendulum: its families are PushBot, PushBox, PushT, PushBoxTunnel2 and PlanarHand.

Scripts: `bench/spot_trajopt/`:
* `campaign.conf`: the configuration;
* `run_one.sh`: the PLATO and random-POP runner, without the native-Z export;
* `run_queue.sh`, `run_queue.sbatch`: jobs sharing `queue_main.txt` through claims;
* `check_all.sbatch`: the checks;
* `analyze.py`: the tables.
