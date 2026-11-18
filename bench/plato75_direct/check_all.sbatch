#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 08:00:00
#SBATCH -J plato75d-check
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_native_z/checks/slurm-%j.out
# The independent DIMACS check (tools/dimacs_check.py) of every saved solution of the Direct-IPM experiment: per
# configuration, the verification run's X, y and native Z (<config>/verify/<name>.{X,y,Zn,Zn.meta.json}): the six node3 and
# sum-normalized errors with the reconstructed Z := C - A*(y) (keys dimacs, ...) and with the native Z (key native_z;
# fail closed: unavailable unless the metadata vouches for it). Results: <checks>/<config>/<name>.json. Eight at a time;
# skips existing results; only finished runs (their .meta exists). PLATO75D_SOLROOT / PLATO75D_CHECKS / PLATO75D_RUNS
# override the directories (the pilot). Python: ~/cusky-bench-env.
set -u
R=$HOME/cuSKY
SOL=${PLATO75D_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions}
O=${PLATO75D_CHECKS:-$R/results/plato75_direct_ipm_native_z/checks}
RUNS=${PLATO75D_RUNS:-$R/results/plato75_direct_ipm_native_z/runs}
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p $O
echo "checks (Direct-IPM): solutions $SOL (logs $RUNS) -> $O; checker sha256 $(sha256sum $R/tools/dimacs_check.py | cut -d' ' -f1); $(date -Is) $(hostname)"
sha256sum $R/tools/dimacs_check.py > $O/CHECKER_SHA256.txt
in_of() { ls $CANON/$1.dat-s $CANON/$1.mat 2>/dev/null | head -1; }
for d in $SOL/*/verify; do
  [ -d $d ] || continue
  c=$(basename $(dirname $d)); mkdir -p $O/$c
  for x in $d/*.X; do [ -e "$x" ] || continue; n=$(basename $x .X)
    [ -s $RUNS/$c/verify/$n.meta ] || continue          # only finished runs
    [ -s $O/$c/$n.json ] || echo "$c $n $(in_of $n) ${x%.X}"
  done
done | xargs -P 8 -L 1 bash -c '
  c=$0; n=$1; in=$2; pre=$3
  $HOME/cusky-bench-env/bin/python3 -I '$R'/tools/dimacs_check.py "$in" --brisk "$pre" --native-z "$pre.Zn" --out '$O'/$c/$n.json > '$O'/$c/$n.txt 2>&1
  echo "$c $n: $(grep -m1 "native Z" '$O'/$c/$n.txt | cut -c1-110) | $(grep -m1 "^dimacs_check: max" '$O'/$c/$n.txt | cut -c1-70)"'
echo ALLDONE
