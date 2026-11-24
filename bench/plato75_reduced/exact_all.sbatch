#!/bin/bash
#SBATCH -J plato75R-exact
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 0-04:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/exact-all-%j.out
# The reduced-problem check (2026-11-20): exact_recheck.py (exact sums, extended-precision dual residual) for all
# 80 cells x {red, cap, orig}. See exact_all.sh.
set -u
R=$HOME/cuSKY
echo "node $(hostname) start $(date -Is)"; sha256sum $R/bench/plato75_reduced/exact_recheck.py $R/bench/plato75_reduced/exact_all.sh $R/tools/dimacs_check.py
mkdir -p $R/results/plato75_reduced_z/logs/env/$SLURM_JOB_ID; cp $R/bench/plato75_reduced/exact_recheck.py $R/bench/plato75_reduced/exact_all.sh $R/results/plato75_reduced_z/logs/env/$SLURM_JOB_ID/
EX_PAR=12 bash $R/bench/plato75_reduced/exact_all.sh $R/bench/plato75_reduced/queue_fr80.txt /n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions $R/results/plato75_reduced_z/checks
