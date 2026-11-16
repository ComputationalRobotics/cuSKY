#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 08:00:00
#SBATCH -J plato75-check
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/checks/slurm-%j.out
# The independent DIMACS check (tools/dimacs_check.py; the same rules for both solvers) of every saved solution:
#   cuSKY: <config>/verify/<name>.{X,y} (the verification run, whose log must equal the timed runs' logs)
#   cuLoRADS: <config>/r<k>/<name>/<stem>.out.mat of every timed run, with the run's log (--culorads-log: the saved dual
#   is divided by 10^k after k re-optimization rounds) and the dual sign established on the smoke tests (+1 for both
#   .dat-s and SeDuMi .mat inputs; DUAL_SIGN_DATS / DUAL_SIGN_MAT override)
# Results: <checks>/<config>/<name>.json (cuSKY) and <name>.r<k>.json (cuLoRADS). Eight checks at a time; skips existing
# results; only runs whose .meta exists (finished). PLATO75_SOLROOT / PLATO75_CHECKS / PLATO75_RUNS override the directories (the pilot). Python: ~/cusky-bench-env.
set -u
R=$HOME/cuSKY
SOL=${PLATO75_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions}
O=${PLATO75_CHECKS:-$R/results/plato75/checks}
RUNS=${PLATO75_RUNS:-$R/results/plato75/runs}
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
DUAL_SIGN_DATS=${DUAL_SIGN_DATS:-1}; DUAL_SIGN_MAT=${DUAL_SIGN_MAT:-1}     # smoke test 60948200, re-check 60953707
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p $O
echo "checks: solutions $SOL (logs $RUNS) -> $O; dual sign .dat-s $DUAL_SIGN_DATS, .mat $DUAL_SIGN_MAT; $(date -Is) $(hostname)"
in_of() { ls $CANON/$1.dat-s $CANON/$1.mat 2>/dev/null | head -1; }
{
  for d in $SOL/S*/verify; do
    [ -d $d ] || continue
    c=$(basename $(dirname $d)); mkdir -p $O/$c
    for x in $d/*.X; do [ -e "$x" ] || continue; n=$(basename $x .X)
      [ -s $RUNS/$c/verify/$n.meta ] || continue          # only finished runs (the campaign may still be writing)
      [ -s $O/$c/$n.json ] || echo "brisk $c $n $(in_of $n) $x"; done
  done
  for d in $SOL/L*/r*/*; do
    [ -d $d ] || continue
    n=$(basename $d); k=$(basename $(dirname $d)); c=$(basename $(dirname $(dirname $d))); mkdir -p $O/$c
    x=$(ls $d/*.out.mat 2>/dev/null | head -1); [ -n "$x" ] || continue
    [ -s $RUNS/$c/$k/$n.meta ] || continue                # only finished runs (the campaign may still be writing)
    in=$(in_of $n); case $in in *.mat) sg=$DUAL_SIGN_MAT;; *) sg=$DUAL_SIGN_DATS;; esac
    [ -s $O/$c/$n.$k.json ] || echo "culorads $c $n $in $x $k $sg $RUNS/$c/$k/$n.log"
  done
} | xargs -P 8 -L 1 bash -c '
  kind=$0; c=$1; n=$2; in=$3; sol=$4; k=${5:-}; sg=${6:-}; lg=${7:-}
  if [ $kind = brisk ]; then
    $HOME/cusky-bench-env/bin/python3 -I '$R'/tools/dimacs_check.py "$in" --brisk "${sol%.X}" --out '$O'/$c/$n.json > '$O'/$c/$n.txt 2>&1
  else
    $HOME/cusky-bench-env/bin/python3 -I '$R'/tools/dimacs_check.py "$in" --culorads "$sol" --dual-sign $sg --culorads-log "$lg" --out '$O'/$c/$n.$k.json > '$O'/$c/$n.$k.txt 2>&1
  fi
  echo "$c $n $k: $(tail -1 '$O'/$c/$n${k:+.$k}.txt | cut -c1-140)"'
echo ALLDONE
