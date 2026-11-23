#!/bin/bash
# The reduced-problem check (2026-11-20): exact_recheck.py for the 55 PLATO75 instances without facial reduction
# (4 configurations), on the problem as read with the d8 final verification's X, y and native Z, against the earlier
# checks (results/plato75_direct_ipm_psd_lifted/checks/final/<cfg>/<inst>.json, which give the problem and solution
# paths). Output <out>/<cfg>/<inst>.orig.exact.json; existing results kept. Largest problems first, EX_PAR parallel.
# usage: exact_nonfr.sh <out dir>
set -u
OUT=$1
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; X=$R/bench/plato75_reduced/exact_recheck.py
CF=$R/results/plato75_direct_ipm_psd_lifted/checks/final; LC=$R/results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
one() {
  IFS='|' read -r cn name <<< "$1"
  o=$OUT/$cn; mkdir -p $o; out=$o/$name.orig.exact.json; chk=$CF/$cn/$name.json
  [ -s $out ] && { echo "$(date +%T) $cn $name: kept"; return 0; }
  read -r prob sol nv <<< "$($PY -I -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['problem'], d['solution'], bool((d.get('native_z') or {}).get('valid')))" $chk)"
  if [ "$nv" = True ]; then $PY -I $X $prob $sol --checker $chk --native-z $sol.Zn --out $out > $o/$name.orig.exact.txt 2>&1
  else $PY -I $X $prob $sol --checker $chk --out $out > $o/$name.orig.exact.txt 2>&1; fi
  echo "$(date +%T) $cn $name (native $nv): exit $? $(tail -1 $o/$name.orig.exact.txt | cut -c1-260)"
}
export -f one; export OUT PY X CF
$PY -I -c "
import csv, json, os, sys
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r['fr_instance'] not in ('True', 'true', '1')]
items = []
for r in rows:
    d = json.load(open(os.path.join(sys.argv[2], r['config'], r['instance'] + '.json')))
    items.append((os.path.getsize(d['problem']), r['config'] + '|' + r['instance']))
for s, it in sorted(items, reverse=True): print(it)
" $LC $CF | xargs -d '\n' -P ${EX_PAR:-12} -I{} bash -c 'one "$@"' _ {}
echo "exact_nonfr: done $(date -Is)"
