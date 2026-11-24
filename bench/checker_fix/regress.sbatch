#!/bin/bash
#SBATCH -J chkfix-regress
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=200G
#SBATCH -t 0-04:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/dimacs_checker_fix_2026-11-23/logs/regress-%j.out
# Regression of the fixed checker: against the exact recheck (380 checks) and against the committed checker (sample).
set -u
R=$HOME/cuSKY; O=$R/results/dimacs_checker_fix_2026-11-23
echo "node $(hostname) start $(date -Is)"; sha256sum $R/tools/dimacs_check.py $O/old_checker/dimacs_check.py
mkdir -p $O/logs/env/$SLURM_JOB_ID; cp $R/tools/dimacs_check.py $R/bench/checker_fix/*.sh $O/logs/env/$SLURM_JOB_ID/
PAR=6 THREADS=2 bash $R/bench/checker_fix/regress_oldnew.sh $O/oldnew &
PAR=5 THREADS=2 bash $R/bench/checker_fix/regress_exact.sh $O
wait
echo ALLDONE $(date -Is)
