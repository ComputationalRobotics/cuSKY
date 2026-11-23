#!/bin/bash
#SBATCH -J plato75R-exact55
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 0-04:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/exact-nonfr-%j.out
# The reduced-problem check (2026-11-20): exact_recheck.py for the 55 instances without facial reduction x 4
# configurations (the d8 final verification's solutions). See exact_nonfr.sh.
set -u
R=$HOME/cuSKY
echo "node $(hostname) start $(date -Is)"; sha256sum $R/bench/plato75_reduced/exact_recheck.py $R/bench/plato75_reduced/exact_nonfr.sh $R/tools/dimacs_check.py
mkdir -p $R/results/plato75_reduced_z/logs/env/$SLURM_JOB_ID; cp $R/bench/plato75_reduced/exact_recheck.py $R/bench/plato75_reduced/exact_nonfr.sh $R/results/plato75_reduced_z/logs/env/$SLURM_JOB_ID/
EX_PAR=12 bash $R/bench/plato75_reduced/exact_nonfr.sh $R/results/plato75_reduced_z/checks_nonfr
