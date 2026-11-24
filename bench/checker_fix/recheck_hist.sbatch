#!/bin/bash
#SBATCH -J checker-recheck
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 0-12:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/dimacs_checker_fix_2026-11-23/logs/recheck-%j.out
# The fixed checker (tools/dimacs_check.py, revision 2026-11-23) over the historical artifacts that the old checker
# checked: PLATO75 cuSKY S4/S6/S8 and cuLoRADS L4/L5/L6/L8 (results/plato75/checks_final, 789 checks of 2026-11-16) and
# the random-POP benchmark (results/random_pop/checks). The campaigns' own check scripts, unchanged, with the output
# directories redirected into results/dimacs_checker_fix_2026-11-23/recheck/ (the old results are not touched).
# The PLATO75 Direct-IPM d8 cells were rechecked by regress.sbatch (plato75_d8/, compare_exact.txt).
set -u
R=$HOME/cuSKY; O=$R/results/dimacs_checker_fix_2026-11-23/recheck
mkdir -p $O/plato75 $O/random_pop
cp $R/tools/dimacs_check.py $O/dimacs_check.py.as_run
{ sha256sum $R/tools/dimacs_check.py; date -Is; hostname; echo "job ${SLURM_JOB_ID:-?}"; } > $O/CHECKER_SHA256.txt
T0=$(date +%s)
PLATO75_CHECKS=$O/plato75 bash $R/bench/plato75/check_all.sbatch
T1=$(date +%s)
RP_CHECKS=$O/random_pop/checks RP_TIGHT=$O/random_pop/tightness bash $R/bench/random_pop/check_all.sbatch
T2=$(date +%s)
echo "recheck: plato75 $((T1-T0)) s, random_pop $((T2-T1)) s; done $(date -Is)"
