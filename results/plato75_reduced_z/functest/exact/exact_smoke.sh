#!/bin/bash
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; X=$R/bench/plato75_reduced/exact_recheck.py
S=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions; CK=$R/results/plato75_reduced_z/checks; O=$R/results/plato75_reduced_z/functest/exact
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for cn in "Direct-S8|neu1" "Direct-S6|fap09_dummy"; do :; done
for item in "Direct-S8|neu1" "Direct-S6|fap09"; do
  IFS='|' read -r cfg name <<< "$item"
  inp=$(grep "^$cfg|$name|" $R/bench/plato75_reduced/queue_fr80.txt | cut -d'|' -f3)
  tb=$($PY -I -c "import json,sys; print((json.load(open(sys.argv[1])).get('problem') or {}).get('trace_bound_rhs') or 0)" $S/$cfg/verify/$name.red.meta.json)
  $PY -I $X $S/$cfg/verify/$name.red.dat-s $S/$cfg/verify/$name.red --checker $CK/$cfg/$name.red.json --native-z $S/$cfg/verify/$name.red.Zn --trace-bound-rhs $tb --out $O/$cfg.$name.red.json
  $PY -I $X $inp $S/$cfg/verify/$name --checker $CK/$cfg/$name.orig.json --native-z $S/$cfg/verify/$name.Zn --out $O/$cfg.$name.orig.json
done
