#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 04:00:00
#SBATCH -J plato75R-check
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/check-%j.out
# The reduced-problem check (2026-11-20): bench/plato75_reduced/check_reduced.sh over the 80 cells of the 20
# facial-reduction instances (the reduced problem with X~, y~ and the native Z~; the captured point's X; and, CR_ORIG=1,
# the problem as read with the run's X, y and PSD-lifted native Z, as the earlier campaign checked it). Eight at a time,
# two BLAS threads each; skips existing results. Python: ~/cusky-bench-env.
set -u
R=$HOME/cuSKY; CK=$R/results/plato75_reduced_z/checks
mkdir -p $CK
echo "checks (reduced): $(date -Is) $(hostname); checker sha256 $(sha256sum $R/tools/dimacs_check.py | cut -d' ' -f1)"
sha256sum $R/tools/dimacs_check.py > $CK/CHECKER_SHA256.txt
CR_ORIG=1 CR_PAR=8 CR_THREADS=2 bash $R/bench/plato75_reduced/check_reduced.sh $R/bench/plato75_reduced/queue_fr80.txt \
  /n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions $CK
echo ALLDONE
