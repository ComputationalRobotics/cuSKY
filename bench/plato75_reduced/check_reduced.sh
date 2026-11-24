#!/bin/bash
# The reduced-problem check (2026-11-20): the independent DIMACS check (tools/dimacs_check.py, unchanged) of each
# verification run's export on the problem the interior-point method solved (CUSKY_ZREDUCED, build d9), per queue item:
#   <checks>/<config>/<instance>.red.json     problem <sol>.red.dat-s, X~ and y~ as returned (<sol>.red.X, .y),
#                                             native Z~ (--native-z <sol>.red.Zn): the primary measure (key native_z);
#                                             the top-level keys are the same point with Z := C~ - A~*(y~)
#   <checks>/<config>/<instance>.redcap.json  the same with the captured point's own X (<sol>.red.Xcap): the same-iterate
#                                             triple (differs from the above only when the returned X is a polish)
#   <checks>/<config>/<instance>.orig.json    (CR_ORIG=1 only) the problem as read with the run's X, y and the
#                                             PSD-lifted native Z, as bench/plato75_direct/check_all.sbatch checks it
# Existing results are kept (skipped). Items in parallel (CR_PAR, default 8), each check single-threaded BLAS.
# usage: check_reduced.sh <queue> <solution root> <checks dir>   (solutions: <root>/<config>/verify/<instance>.*)
set -u
Q=$1; SOLROOT=$2; CK=$3
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; CHK=$R/tools/dimacs_check.py
mkdir -p $CK
T=${CR_THREADS:-1}; export OMP_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T MKL_NUM_THREADS=$T
one() {
  IFS='|' read -r cn name input <<< "$1"
  [ -z "$name" ] && return 0
  sol=$SOLROOT/$cn/verify/$name; o=$CK/$cn; mkdir -p $o $o/cap
  if [ -e $sol.red.dat-s ] && [ ! -s $o/$name.red.json ]; then
    $PY -I $CHK $sol.red.dat-s --brisk $sol.red --native-z $sol.red.Zn --out $o/$name.red.json > $o/$name.red.txt 2>&1
  fi
  if [ -s $o/$name.red.json ] && [ ! -s $o/$name.redtb.json ]; then   # the trace-bound row's variant (applicable: false without one)
    $PY -I $R/bench/plato75_reduced/tb_variant.py $sol.red.dat-s $sol.red $sol.red.meta.json $o/$name.red.json --out $o/$name.redtb.json > $o/$name.redtb.txt 2>&1
  fi
  if [ -e $sol.red.Xcap ] && [ ! -s $o/$name.redcap.json ]; then
    ln -sf $sol.red.Xcap $o/cap/$name.X; ln -sf $sol.red.y $o/cap/$name.y
    $PY -I $CHK $sol.red.dat-s --brisk $o/cap/$name --native-z $sol.red.Zn --out $o/$name.redcap.json > $o/$name.redcap.txt 2>&1
  fi
  if [ "${CR_ORIG:-0}" = 1 ] && [ -e $sol.X ] && [ ! -s $o/$name.orig.json ]; then
    $PY -I $CHK $input --brisk $sol --native-z $sol.Zn --out $o/$name.orig.json > $o/$name.orig.txt 2>&1
  fi
  echo "$(date +%T) $cn $name: $(head -c 160 $o/$name.red.txt 2>/dev/null | head -1)"
}
export -f one; export SOLROOT CK PY CHK R
grep -v '^\s*$' $Q | xargs -d '\n' -P ${CR_PAR:-8} -I{} bash -c 'one "$@"' _ {}
echo "check_reduced: done $(date -Is)"
