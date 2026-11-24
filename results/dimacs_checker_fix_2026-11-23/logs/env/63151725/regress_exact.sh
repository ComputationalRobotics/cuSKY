#!/bin/bash
# The fixed checker (tools/dimacs_check.py, 2026-11-23) against the independent exact recheck of 2026-11-20
# (bench/plato75_reduced/exact_recheck.py): every PLATO75 Direct-IPM d8 cell (300: the problem as read, X, y, native Z)
# and the 80 reduced problems of the facial-reduction instances (X~, y~, native Z~). Writes
# <out>/plato75_d8/<cfg>/<inst>.json and <out>/plato75_reduced/<cfg>/<inst>.json; existing results are kept.
# usage: regress_exact.sh <out dir>     (PAR parallel checks, THREADS BLAS threads each)
set -u
OUT=$1; R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; CHK=$R/tools/dimacs_check.py
CF=$R/results/plato75_direct_ipm_psd_lifted/checks/final; RS=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_solutions
T=${THREADS:-2}; export OMP_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T MKL_NUM_THREADS=$T
one() {
  IFS='|' read -r kind cfg name <<< "$1"
  if [ $kind = orig ]; then
    o=$OUT/plato75_d8/$cfg; mkdir -p $o; [ -s $o/$name.json ] && return 0
    read -r prob sol <<< "$($PY -I -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['problem'], d['solution'])" $CF/$cfg/$name.json)"
    $PY -I $CHK $prob --brisk $sol --native-z $sol.Zn --out $o/$name.json > $o/$name.txt 2>&1
  else
    o=$OUT/plato75_reduced/$cfg; mkdir -p $o; [ -s $o/$name.json ] && return 0; s=$RS/$cfg/verify/$name
    $PY -I $CHK $s.red.dat-s --brisk $s.red --native-z $s.red.Zn --out $o/$name.json > $o/$name.txt 2>&1
  fi
  echo "$(date +%T) $kind $cfg $name: $(head -c 200 $o/$name.txt | tr '\n' ' ')"
}
export -f one; export OUT PY CHK CF RS
{ for cfg in Direct-S4 Direct-S6 Direct-S8 Direct-default; do for f in $CF/$cfg/*.json; do n=$(basename $f .json); echo "orig|$cfg|$n"; done; done
  cut -d'|' -f1,2 $R/bench/plato75_reduced/queue_fr80.txt | sed 's/^/red|/'
} | xargs -d '\n' -P ${PAR:-8} -I{} bash -c 'one "$@"' _ {}
echo "regress_exact: done $(date -Is)"
