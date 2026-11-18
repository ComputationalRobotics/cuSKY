#!/bin/bash
# The 81 rerun cells of the PSD-lifted native-Z experiment against the Direct-IPM campaign (build d4): did the new build
# change the solve? For each cell of the rerun (results/plato75_direct_ipm_psd_lifted/runs/claims), the timed r1 logs and
# the verification logs are compared (bench/compare_logs.py: everything but times and host facts) and the verification
# runs' X, y and C - A'y files bitwise (cmp). Writes <runs>/compare_d4.tsv. Read-only on both campaigns' files.
# usage: bash compare_rerun_d4.sh   (on a compute node: the solution files are large)
set -u
R=$HOME/cuSKY; N=$R/results/plato75_direct_ipm_psd_lifted/runs; D=$R/results/plato75_direct_ipm_native_z/runs
NS=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_solutions; DS=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions
PY=$HOME/cusky-bench-env/bin/python3
cmpf() { if [ ! -e "$1" ] || [ ! -e "$2" ]; then echo missing; elif cmp -s "$1" "$2"; then echo identical; else echo differ; fi; }
out=$N/compare_d4.tsv
printf "config\tinstance\tr1_log\tverify_log\tX\ty\tZr\n" > $out
for c in Direct-default Direct-S4 Direct-S6 Direct-S8; do
  for f in $N/$c/verify/*.meta; do
    [ -e "$f" ] || continue; n=$(basename $f .meta)
    l1=$($PY -I $R/bench/compare_logs.py $D/$c/r1/$n.log $N/$c/r1/$n.log 2>&1 | head -1 | cut -c1-60)
    lv=$($PY -I $R/bench/compare_logs.py $D/$c/verify/$n.log $N/$c/verify/$n.log 2>&1 | head -1 | cut -c1-60)
    printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n" $c $n "$l1" "$lv" $(cmpf $DS/$c/verify/$n.X $NS/$c/verify/$n.X) $(cmpf $DS/$c/verify/$n.y $NS/$c/verify/$n.y) $(cmpf $DS/$c/verify/$n.Zr $NS/$c/verify/$n.Zr) >> $out
  done
done
awk -F'\t' 'NR > 1 {n++; if ($3 ~ /^identical/) a++; if ($4 ~ /^identical/) b++; if ($5 == "identical") x++; if ($6 == "identical") y++; if ($7 == "identical") z++}
  END {printf "compare_rerun_d4: %d cells; r1 logs identical %d, verification logs %d, X %d, y %d, C - A'"'"'y %d\n", n, a, b, x, y, z}' $out
