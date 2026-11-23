#!/bin/bash
# The committed checker (git HEAD 28f7ec0d, results/dimacs_checker_fix_2026-11-23/old_checker/dimacs_check.py) and the
# fixed one on the same sample of earlier solutions: PLATO75 d8 cuSKY (problem as read, native Z; dense, many-block,
# LP + SDP, SeDuMi .mat inputs), random-POP cuSKY (SeDuMi, native Z) and cuLoRADS (with its log), PLATO75 cuLoRADS L5.
# Writes <out>/{old,new}/<tag>.json.   usage: regress_oldnew.sh <out dir>
set -u
OUT=$1; R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3
OLD=$R/results/dimacs_checker_fix_2026-11-23/old_checker/dimacs_check.py; NEW=$R/tools/dimacs_check.py
CF=$R/results/plato75_direct_ipm_psd_lifted/checks/final/Direct-S8
T=${THREADS:-2}; export OMP_NUM_THREADS=$T OPENBLAS_NUM_THREADS=$T MKL_NUM_THREADS=$T
mkdir -p $OUT/old $OUT/new
args_of() {   # an earlier check json -> the checker's arguments
  $PY -I -c "
import json, sys
d = json.load(open(sys.argv[1]))
a = [d['problem']]
if d.get('solver_format') == 'brisk':
    a += ['--brisk', d['solution']]
    if 'native_z' in d and d['native_z'].get('file'): a += ['--native-z', d['native_z']['file']]
else:
    a += ['--culorads', d['solution'], '--dual-sign', str(d.get('dual_sign', 1.0))]
    lg = (d.get('dual_scale') or {}).get('log')
    if lg: a += ['--culorads-log', lg]
print(' '.join(a))" $1
}
one() {
  tag=$1; src=$2; a=$(args_of $src)
  for w in old new; do
    c=$OLD; [ $w = new ] && c=$NEW
    [ -s $OUT/$w/$tag.json ] || $PY -I $c $a --out $OUT/$w/$tag.json > $OUT/$w/$tag.txt 2>&1
  done
  echo "$(date +%T) $tag done"
}
export -f one args_of; export OUT PY OLD NEW
{ for n in biomedP G60_mb theta123 NH3_1-A1_STO-6GN10r16g1T2_5 vibra4 cancer_100 trto4 1tc.2048 hamming_8_3_4 torusg3-15 neu1 e_moment_stable_17_0.5_2_2 swissroll rendl1_2000_1e-6 Bst_jcbpaf2; do
    echo "plato75_d8_S8_$n $CF/$n.json"; done
  for f in randpop_n10_s1_moment randpop_n20_s1_scaled_sos; do [ -s $R/results/random_pop/checks/S8/verify/$f.json ] && echo "randpop_S8_$f $R/results/random_pop/checks/S8/verify/$f.json"; done
  for f in randpop_n10_s1_moment randpop_n10_s1_scaled_moment; do echo "randpop_L8_$f $R/results/random_pop/checks/L8/r1/$f.json"; done
  for n in theta102 G48mc; do echo "plato75_L5_$n $R/results/plato75/checks_final/L5/$n.r1.json"; done
} | xargs -P ${PAR:-6} -L 1 bash -c 'one "$@"' _
echo "regress_oldnew: done $(date -Is)"
