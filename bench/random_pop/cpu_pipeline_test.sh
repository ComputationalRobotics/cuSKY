#!/bin/bash
# CPU-only pipeline test (not a result): cuSKY d8 without a device (BRISK's CPU path) on the n=10 files, then the checker
# and tightness.py on its solutions.
set -u
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
D=$HOME/cuadmm-data/random_pop/mat; S=/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_cputest; PY=$HOME/cusky-bench-env/bin/python3
for n in randpop_n10_s1_moment randpop_n10_s1_sos randpop_n10_s1_scaled_moment randpop_n10_s1_scaled_sos; do
  env CUSKY_GPU=0 CUSKY_DIRECT_ONLY=1 CUSKY_ZNATIVE=$S/$n.Zn OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 $HOME/cuSKY/bin/cusky-d8 $D/$n.mat -threads 4 -v -mixed 0 -tol 1e-8 -x $S/$n.X -y $S/$n.y -z $S/$n.Zr > $S/$n.log 2> $S/$n.err
  echo "$n: rc $? $(grep -m1 '^status:' $S/$n.log) | $(grep -m1 'Objective:' $S/$n.log)"
  $PY -I $HOME/cuSKY/tools/dimacs_check.py $D/$n.mat --brisk $S/$n --native-z $S/$n.Zn --out $S/$n.check.json | cut -c1-200
  $PY -I $HOME/cuSKY/bench/random_pop/tightness.py $D/$n.mat $D/${n%_*}_pop.mat --brisk $S/$n --check $S/$n.check.json --out $S/$n.tight.json
done
