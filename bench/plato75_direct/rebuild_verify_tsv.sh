#!/bin/bash
# Rebuilds a verify_runs.sh table (<runs>/verify.tsv) from the files, in one process, in queue order: the comparisons
# verify_runs.sh makes (log by bench/compare_logs.py; X, y, C - A'y and the native Z bitwise; the native-Z availability
# and source of the reference and of the new run), recomputed for every (configuration, instance) of the queues.
# Why: the final verification's six jobs, on different nodes, appended their rows to one table on NFS, which does not
# make concurrent appends atomic: 4 of 300 rows were lost or garbled (2026-11-18; the runs themselves are complete).
# The table the jobs wrote is kept as verify.tsv.concurrent.
# usage: rebuild_verify_tsv.sh <runs dir> <solution root> <queue>:<reference solution root>:<reference runs root> ...
set -u
R=$HOME/cuSKY; O=$1; SOLROOT=$2; shift 2
PY=$HOME/cusky-bench-env/bin/python3
cmpf() { if [ ! -e "$1" ] || [ ! -e "$2" ]; then echo missing; elif cmp -s "$1" "$2"; then echo identical; else echo differ; fi; }
mj() { $PY -I -c "import json,sys
try: m=json.load(open(sys.argv[1])); print(str(m.get('native_z_available')) + '\t' + str((m.get('source') or {}).get('point')))
except Exception as e: print('none\tnone')" "$1"; }
out=$O/verify.tsv.rebuilt
printf "date\tjob\tnode\tconfig\tinstance\twall_s\texit\tlog\tX\ty\tZr\tZn\tref_native\tnew_native\tref_source\tnew_source\n" > $out
for spec in "$@"; do
  IFS=: read -r Q REFS REFR <<< "$spec"
  while IFS='|' read -r cn name input; do
    [ -z "$name" ] && continue
    m=$O/$cn/verify/$name.meta; sold=$SOLROOT/$cn/verify
    [ -s $m ] || { echo "rebuild: $cn $name: no run" >&2; continue; }
    w=$(grep -o 'wall [0-9.]*' $m | awk '{print $2}'); rc=$(grep -o 'exit [0-9-]*' $m | awk '{print $2}')
    jb=$(grep -o 'job [0-9]*' $m | awk '{print $2}'); nd=$(grep -o '^node [^ ]*' $m | awk '{print $2}' | cut -d. -f1)
    dt=$(grep -o 'end [0-9.]*' $m | awk '{print $2}'); dt=$(date -d @${dt%.*} +%T 2>/dev/null || echo -)
    rs=$REFS/$cn/verify/$name; rl=$REFR/$cn/verify/$name.log
    lg=$($PY -I $R/bench/compare_logs.py $rl $O/$cn/verify/$name.log 2>&1 | head -1 | cut -c1-60)
    cx=$(cmpf $rs.X $sold/$name.X); cy=$(cmpf $rs.y $sold/$name.y); cr=$(cmpf $rs.Zr $sold/$name.Zr)
    if [ -e $rs.Zn ]; then cz=$(cmpf $rs.Zn $sold/$name.Zn); else cz=new; fi
    rm_=$(mj $rs.Zn.meta.json); nm_=$(mj $sold/$name.Zn.meta.json)
    printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$dt" "$jb" "$nd" $cn $name $w $rc "$lg" $cx $cy $cr $cz \
      "$(echo "$rm_" | cut -f1)" "$(echo "$nm_" | cut -f1)" "$(echo "$rm_" | cut -f2)" "$(echo "$nm_" | cut -f2)" >> $out
  done < $Q
done
[ -e $O/verify.tsv.concurrent ] || mv $O/verify.tsv $O/verify.tsv.concurrent
mv $out $O/verify.tsv
awk -F'\t' 'NR > 1 {n++; if ($8 ~ /^identical/) l++; if ($9 == "identical") x++; if ($10 == "identical") y++; if ($11 == "identical") r++; if ($12 == "identical") z++; if ($12 == "new") nw++}
  END {printf "rebuild_verify_tsv: %d rows; log %d, X %d, y %d, C - A'"'"'y %d identical; native Z %d identical, %d new\n", n, l, x, y, r, z, nw}' $O/verify.tsv
