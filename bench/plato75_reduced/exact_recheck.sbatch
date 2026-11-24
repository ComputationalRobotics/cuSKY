#!/bin/bash
#SBATCH -J plato75R-exact
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=160G
#SBATCH -t 0-01:30:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/exact-%j.out
# The reduced-problem check (2026-11-20): exact-summation recheck (exact_recheck.py) of <C,X>, <b,y> and A(X) - b
# for biomedP (Direct-default, Direct-S6) on the reduced problem and on the problem as read, plus a small sanity
# cell (neu1 Direct-S8). One process per pair, single-threaded BLAS.
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; X=$R/bench/plato75_reduced/exact_recheck.py
S=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions
CK=$R/results/plato75_reduced_z/checks
IN=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "node $(hostname) start $(date -Is)"; sha256sum $X
run() { cfg=$1; name=$2; which=$3
  if [ $which = red ]; then dat=$S/$cfg/verify/$name.red.dat-s; pre=$S/$cfg/verify/$name.red
  else dat=$(grep "^$cfg|$name|" $R/bench/plato75_reduced/queue_fr80.txt | cut -d'|' -f3); pre=$S/$cfg/verify/$name; fi
  $PY -I $X $dat $pre --out $CK/$cfg/$name.$which.exact.json > $CK/$cfg/$name.$which.exact.txt 2>&1
  echo "$(date +%T) $cfg $name $which: exit $? $(grep -E '"(CX_exact|CX_bincount|rp_norm2_exact|rp_norm2_bincount|err1_node3_exact)"' $CK/$cfg/$name.$which.exact.json | tr -d '\n ')"
}
run Direct-S8 neu1 red; run Direct-S8 neu1 orig
for cfg in Direct-default Direct-S6; do for w in red orig; do run $cfg biomedP $w & done; done; wait
echo "exact_recheck: done $(date -Is)"
