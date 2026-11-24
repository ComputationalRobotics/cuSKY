#!/bin/bash
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; S=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions; CK=$R/results/plato75_reduced_z/checks
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
for item in "Direct-S8|hand" "Direct-default|hand" "Direct-S6|tiger_texture"; do
  IFS='|' read -r cfg name <<< "$item"; inp=$(grep "^$cfg|$name|" $R/bench/plato75_reduced/queue_fr80.txt | cut -d'|' -f3)
  $PY -I $R/bench/plato75_reduced/recon_eig_recheck.py $inp $S/$cfg/verify/$name $CK/$cfg/$name.orig.json --out $CK/$cfg/$name.orig.recon_eig.json | cut -c1-300
done
