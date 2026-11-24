#!/bin/bash
# The reduced-problem check (2026-11-20): exact_recheck.py over a queue, per item three problem-point pairs:
#   red   the reduced problem, X~ and y~ as returned, native Z~ (.red.Zn), checker result <ck>/<cfg>/<name>.red.json
#   cap   the reduced problem, the captured point's own X (<ck>/<cfg>/cap/<name>.X, .y), native Z~, checker .redcap.json
#   orig  the problem as read, the run's X and y, the PSD-lifted native Z (.Zn), checker .orig.json
# (the trace-bound row's rhs from <sol>.red.meta.json for red and cap). Output <ck>/<cfg>/<name>.<pair>.exact.json;
# existing results are kept. Items largest first, EX_PAR in parallel (default 12), single-threaded.
# usage: exact_all.sh <queue> <solution root> <checks dir>
set -u
Q=$1; SOLROOT=$2; CK=$3
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; X=$R/bench/plato75_reduced/exact_recheck.py
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
one() {
  IFS='|' read -r pair cn name input <<< "$1"
  sol=$SOLROOT/$cn/verify/$name; o=$CK/$cn; out=$o/$name.$pair.exact.json
  [ -s $out ] && { echo "$(date +%T) $pair $cn $name: kept"; return 0; }
  tb=$($PY -I -c "import json,sys; print((json.load(open(sys.argv[1])).get('problem') or {}).get('trace_bound_rhs') or 0)" $sol.red.meta.json)
  case $pair in
    red)  $PY -I $X $sol.red.dat-s $sol.red --checker $o/$name.red.json --native-z $sol.red.Zn --trace-bound-rhs $tb --out $out > $o/$name.$pair.exact.txt 2>&1 ;;
    cap)  $PY -I $X $sol.red.dat-s $o/cap/$name --checker $o/$name.redcap.json --native-z $sol.red.Zn --trace-bound-rhs $tb --out $out > $o/$name.$pair.exact.txt 2>&1 ;;
    orig) $PY -I $X $input $sol --checker $o/$name.orig.json --native-z $sol.Zn --out $out > $o/$name.$pair.exact.txt 2>&1 ;;
  esac
  echo "$(date +%T) $pair $cn $name: exit $? $(tail -c 300 $o/$name.$pair.exact.txt | tail -1 | cut -c1-260)"
}
export -f one; export SOLROOT CK PY X
# work list: (size of the reduced problem) pair|cfg|name|input, largest first
grep -v '^\s*$' $Q | while IFS='|' read -r cn name input; do
  sz=$(stat -c %s $SOLROOT/$cn/verify/$name.red.dat-s 2>/dev/null || echo 0)
  for pair in red cap orig; do echo "$sz $pair|$cn|$name|$input"; done
done | sort -k1,1nr | cut -d' ' -f2- | xargs -d '\n' -P ${EX_PAR:-12} -I{} bash -c 'one "$@"' _ {}
echo "exact_all: done $(date -Is)"
