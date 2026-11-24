#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -J plato75d-zntest
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_native_z/tests/znative/test-%j.out
# Tests of the native Z (tools/apply_znative_hooks.py, CUSKY_ZNATIVE=<file>) of the build $TAG, in the direct-only mode,
# checked by the independent checker (tools/dimacs_check.py --native-z):
#  Z1 the solve is the same with and without the export (bench/compare_logs.py);
#  Z2 problems whose presolve changes nothing: the native Z is available, it is not C - A'y (the solver's -z), and its
#     dual residual is the solver's own: ||C - A*(y) - Z||_F / (1 + ||C||_F) equals the "dinf" the solver prints for the
#     returned point (its normalization) within 2 % (3 printed digits);
#  Z3 points stopped early (-maxit 4 -nopolish -nodd): a clearly nonzero dual residual (err3 >= 1e-6), which a
#     reconstructed Z cannot have, and (untransformed problems) the solver's own dinf again;
#  Z4 a SeDuMi .mat input (torusg3-15), the embedding's native free pairs (NH2-), a symmetry reduction to LP pieces
#     (hamming_9_5_6): available, small residual;
#  Z5 stages the build does not map (the *-algebra reduction, facial reduction): unavailable, nothing written;
#  Z6 the symmetry and sign-symmetry maps: the native Z of the reduced solve against the native Z of the same problem
#     solved without the reduction (-nosym); a wrong weight shows as an O(1) difference; the difference of the
#     reconstructed slacks (C - A'y) is the baseline (the two solves end at different points);
#  Z7 the moment form of the chordal conversion and the dual form (their original Z is the solved problem's primal):
#     available when BRISK returned that primal unpolished, else unavailable with that reason.
set -u
R=$HOME/cuSKY; T=${TAG:-d4}
O=$R/results/plato75_direct_ipm_native_z/tests/znative/${SLURM_JOB_ID:-local}; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
EX=$R/third_party/brisk-1.6.5/examples; CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
PY=$HOME/cusky-bench-env/bin/python3
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8
echo "test_znative: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?} build $T ($(sha256sum $R/bin/cusky-$T | cut -c1-16)); checker $(sha256sum $R/tools/dimacs_check.py | cut -c1-16); $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
pass=0; fail=0
ok() { if [ "$1" = 1 ]; then pass=$((pass + 1)); echo "PASS $2"; else fail=$((fail + 1)); echo "FAIL $2"; fi; }
inp() { for f in $EX/$1.dat-s $CANON/$1.dat-s $CANON/$1.mat; do [ -e $f ] && { echo $f; return; }; done; }
solve() {   # $1 label, $2 instance, then extra solver arguments: direct-only, X, y, the native Z and the reconstructed Z (-z)
  local lb=$1 in=$(inp $2); shift 2
  env $CAND CUSKY_DIRECT_ONLY=1 CUSKY_VERBOSE=1 CUSKY_ZNATIVE=$O/$lb.Zn $R/bin/cusky-$T $in -threads 8 -v -mixed 0 -timelimit 900 \
      -x $O/$lb.X -y $O/$lb.y -z $O/$lb.Zr "$@" > $O/$lb.log 2> $O/$lb.err < /dev/null; echo $? > $O/$lb.rc
  $PY -I $R/tools/dimacs_check.py $in --brisk $O/$lb --native-z $O/$lb.Zn --out $O/$lb.json --no-hash > $O/$lb.chk 2>&1
}
nofile() { local lb=$1 in=$(inp $2); shift 2
  env $CAND CUSKY_DIRECT_ONLY=1 CUSKY_VERBOSE=1 $R/bin/cusky-$T $in -threads 8 -v -mixed 0 -timelimit 900 "$@" > $O/$lb.plain.log 2>&1 < /dev/null; }
J() { $PY -I -c "import json,sys; r=json.load(open('$O/$1.json')); n=r.get('native_z',{}); m=n.get('metadata') or {}; print(eval(sys.argv[1]))" "$2" 2>/dev/null; }
dinf() { grep -m1 'presolved problem:' $O/$1.log | grep -o 'dinf [0-9.e+-]*' | awk '{print $2}'; }
consistent() {  # the native residual in the solver's normalization against the solver's printed dinf (2 %)
  local a=$(J $1 "n.get('Rd_over_1_plus_Cfro')") b=$(dinf $1)
  awk -v a=$a -v b=$b 'BEGIN{ if (b == "" || a == "") exit 1; d = a - b; if (d < 0) d = -d; exit !(d <= 0.02 * b + 1e-15) }'
}
echo "== Z1, Z2 problems whose presolve changes nothing"
for nm in control1 theta1 arch0 mcp250-1 theta3 theta12; do
  solve $nm $nm; nofile $nm $nm
  s=$($PY -I $R/bench/compare_logs.py $O/$nm.plain.log $O/$nm.log | head -1)
  ok "$(case "$s" in identical*) echo 1;; esac)" "Z1 $nm: the solve with the export = without ($s)"
  differ=$(cmp -s $O/$nm.Zn $O/$nm.Zr && echo same || echo differ)
  ok "$([ "$(J $nm "n.get('valid')")" = True ] && [ $differ = differ ] && consistent $nm && echo 1)" \
     "Z2 $nm: native $(J $nm "n.get('valid')") ($(J $nm "m.get('source',{}).get('point')")), Zn vs -z $differ; ||Rd||_F/(1+||C||_F) $(J $nm "'%.3e' % n.get('Rd_over_1_plus_Cfro', -1)") vs the solver's dinf $(dinf $nm); err3 $(J $nm "'%.2e' % n.get('dimacs_node3', n['dimacs'])[2]"), max native $(J $nm "'%.2e' % n.get('max_abs_dimacs_node3', n['max_abs_dimacs'])") vs reconstructed $(J $nm "'%.2e' % r.get('max_abs_dimacs_node3', r['max_abs_dimacs'])")"
done
echo "== Z3 points stopped early: the iterate's own Z"
for nm in control1 theta3 G48mc; do
  solve early_$nm $nm -maxit 4 -nopolish -nodd
  e3=$(J early_$nm "n.get('dimacs',[0,0,-1])[2]")
  c=1; [ $nm != G48mc ] && { consistent early_$nm || c=0; }
  ok "$([ "$(J early_$nm "n.get('valid')")" = True ] && awk -v e=$e3 'BEGIN{exit !(e >= 1e-6)}' && [ $c = 1 ] && echo 1)" \
     "Z3 $nm -maxit 4: native $(J early_$nm "n.get('valid')"); err3 native $e3 vs reconstructed $(J early_$nm "r.get('dimacs_node3', r['dimacs'])[2]"); ||Rd||_F/(1+||C||_F) $(J early_$nm "'%.3e' % n.get('Rd_over_1_plus_Cfro', -1)") vs the solver's dinf $(dinf early_$nm)$([ $nm = G48mc ] && echo ' (symmetry-reduced: its dinf is of the reduced problem)')"
done
echo "== Z4 a SeDuMi .mat input; the embedding's native free pairs; a symmetry reduction to LP pieces"
for nm in torusg3-15 NH2-.1A1.STO6G.r14 hamming_9_5_6; do
  solve $nm $nm
  ok "$([ "$(J $nm "n.get('valid')")" = True ] && echo 1)" \
     "Z4 $nm: native $(J $nm "n.get('valid')") $(J $nm "n.get('reason','')"); err3 $(J $nm "'%.2e' % n.get('dimacs_node3', n['dimacs'])[2]"), max native $(J $nm "'%.2e' % n.get('max_abs_dimacs_node3', n['max_abs_dimacs'])") vs reconstructed $(J $nm "'%.2e' % r.get('max_abs_dimacs_node3', r['max_abs_dimacs'])"); maps: $(J $nm "m.get('maps','')" | cut -c1-90)"
done
echo "== Z5 stages this build does not map: unavailable, nothing written"
for nm in hidden_symmetry23 truss1 swissroll; do
  solve $nm $nm
  ok "$([ "$(J $nm "n.get('valid')")" = False ] && [ ! -e $O/$nm.Zn ] && [ -s $O/$nm.Zn.meta.json ] && echo 1)" "Z5 $nm: native $(J $nm "n.get('valid')"): $(J $nm "n.get('reason','')")"
done
echo "== Z6 the symmetry maps against the solve without the reduction (-nosym)"
for nm in G48mc 1dc.1024 cnhil10; do
  [ -s $O/$nm.json ] || solve $nm $nm
  solve nosym_$nm $nm -nosym
  dn=$($PY -I $R/bench/plato75_direct/compare_z.py $(inp $nm) $O/$nm.Zn $O/nosym_$nm.Zn 2>&1 | tail -1)
  dr=$($PY -I $R/bench/plato75_direct/compare_z.py $(inp $nm) $O/$nm.Zr $O/nosym_$nm.Zr 2>&1 | tail -1)
  ok "$(awk -v a=$dn -v b=$dr 'BEGIN{exit !(a <= 10 * b + 1e-6)}' && echo 1)" \
     "Z6 $nm: native Z, reduced vs -nosym: $dn (reconstructed baseline $dr); maps: $(J $nm "m.get('maps','')" | cut -c1-60)"
done
echo "== Z7 the moment form and the dual form (the original Z is the solved problem's primal)"
for nm in trto5 vibra4 fap09; do
  solve $nm $nm
  ok "$( { [ "$(J $nm "n.get('valid')")" = True ] || J $nm "n.get('reason','')" | grep -q 'polished'; } && echo 1)" \
     "Z7 $nm: native $(J $nm "n.get('valid')") $(J $nm "n.get('reason','')" | cut -c1-120); err3 $(J $nm "'%.2e' % n.get('dimacs_node3', n['dimacs'])[2]" 2>/dev/null), max native $(J $nm "'%.2e' % n.get('max_abs_dimacs_node3', n['max_abs_dimacs'])" 2>/dev/null) vs reconstructed $(J $nm "'%.2e' % r.get('max_abs_dimacs_node3', r['max_abs_dimacs'])"); maps: $(J $nm "m.get('maps','')" | cut -c1-80)"
done
echo "test_znative: $pass passed, $fail failed ($(date -Is))"
