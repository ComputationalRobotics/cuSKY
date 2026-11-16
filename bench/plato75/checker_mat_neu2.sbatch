#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 00:40:00
#SBATCH -J dimacs-mat-neu2
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/checker_tests/mat_neu2-%j.out
# The checker's SeDuMi path on the historical cuSKY/BRISK solutions of hamming_9_5_6 and torusg3-15 (the .mat was used
# there), and neu2 (official vs BRISK normalization).
PY=$HOME/cusky-bench-env/bin/python3; R=$HOME/cuSKY; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_final
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa; O=$R/results/plato75/checker_tests
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
for n in hamming_9_5_6 torusg3-15; do for v in ref8 cand8; do
  $PY -I $R/tools/dimacs_check.py $D/$n.mat --brisk $SOL/$v/$n --out $O/${v}_$n.json --no-hash 2>&1 | sed "s/^/$v $n: /"
  grep -m1 "DIMACS errors" $R/results/plato_h200_final/$v/r1/$n.log | sed "s/^/   log: /"
done; done
for v in ref8 cand8; do
  $PY -I $R/tools/dimacs_check.py $D/neu2.dat-s --brisk $SOL/$v/neu2 --out $O/${v}_neu2.json --no-hash 2>&1 | sed "s/^/$v neu2: /"
  grep -m1 "DIMACS errors" $R/results/plato_h200_final/$v/r1/neu2.log | sed "s/^/   log: /"
done
