#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -J plato75d-lifttest
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_psd_lifted/tests/psd_lift/test-%j.out
# Tests of the PSD-lifted native Z (tools/apply_znative_hooks.py v5) of the build $TAG, in the direct-only mode, checked by
# the independent checker (tools/dimacs_check.py: native_z, its reduced_check and basis_check) and asserted by
# bench/plato75_direct/lift_test_check.py. The synthetic problems come from gen_fr_tests.py (seeded). The brief's tests:
#   L0  the export does not change the solve (logs with and without CUSKY_ZNATIVE identical);
#   L1  one facial-reduction step with a known lift (fr1: X_11 = 0, T a selection: Z row/column 1 zero, T'T = I);
#   L2  several steps (fr4: depth 2, the second step a rank-one face; e_moment_stable: depth 3; tiger_texture: 600 rank-one
#       steps);
#   L3  several SDP blocks and an LP block (fr3);
#   L4  a non-orthonormal basis (fr2: the rank-one face u = e2 - e3, max|T'T - I| >= 0.5);
#   L5  a nonzero dual equality residual: fr2 and fr4 stopped after 2 iterations and G40_mb after 4 (they converge in 4
#       and 15), unpolished: a residual on the face >= 1e-6 (the iterate's own; the native reduced Z is not C - A'y there)
#       with the complementarity of the same point kept; and the converged G40_mb, whose residual is off the face;
#   L6  a polished X (swissroll: the returned X is a polish; the metadata says so and both complementarities are given);
#   L7  symmetry with facial reduction (fr5 -symmin 1: Z 1 = 0; neu1; taha1b: depth 5);
#   L8  facial reduction with the dual form (fr6 -dualize 1: the dual form's primal is Z, its unused index removed; fr6
#       without it: the unused index removed from X; spar060 at -tol 1e-6: the returned X' is a polish, Z from the captured
#       point's X'; fap09);
#   L9  PSD (every lifted Z: lambda_min >= -10 x rounding), L10 complementarity (unpolished: <X, Z_o> = <X~, Z~>; not for
#       the dual form, whose original X is BRISK's reconstruction from the dual form's y, not the iterate's slack),
#   L11 not reconstructed (the native Z file differs from C - A'y; a stopped point has err3 >= 1e-6, which C - A'y cannot
#       have) are asserted in every run above (lift_test_check.py's default set).
#   L13 (v6) the solve's second point: inc_1200 at the default tolerance, where BRISK's alt_judge returns the point before
#       the polishes instead of the polished one: its own capture (the snapshot whose scaled y is the slot's), lifted.
# L12, the regression of the 55 previously supported instances, is bench/plato75_direct/verify_runs.sh (H200 jobs).
set -u
R=$HOME/cuSKY; T=${TAG:-d7}
O=$R/results/plato75_direct_ipm_psd_lifted/tests/psd_lift/${SLURM_JOB_ID:-local}; mkdir -p $O $O/inputs
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
PY=$HOME/cusky-bench-env/bin/python3; B=$R/bench/plato75_direct
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=8
echo "test_psd_lift: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?} build $T ($(sha256sum $R/bin/cusky-$T | cut -c1-16)); checker $(sha256sum $R/tools/dimacs_check.py | cut -c1-16); $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
$PY -I $B/gen_fr_tests.py $O/inputs
pass=0; fail=0
ok() { if [ "$1" = 1 ]; then pass=$((pass + 1)); echo "PASS $2"; else fail=$((fail + 1)); echo "FAIL $2"; fi; }
inp() { for f in $O/inputs/$1.dat-s $CANON/$1.dat-s $CANON/$1.mat; do [ -e $f ] && { echo $f; return; }; done; }
solve() {   # $1 label, $2 instance, then extra solver arguments: direct-only, X, y, the native Z and the reconstructed Z (-z)
  local lb=$1 in=$(inp $2); shift 2
  env $CAND CUSKY_DIRECT_ONLY=1 CUSKY_VERBOSE=1 CUSKY_ZNATIVE=$O/$lb.Zn $R/bin/cusky-$T $in -threads 8 -v -mixed 0 -timelimit 900 \
      -x $O/$lb.X -y $O/$lb.y -z $O/$lb.Zr "$@" > $O/$lb.log 2> $O/$lb.err < /dev/null; echo $? > $O/$lb.rc
  $PY -I $R/tools/dimacs_check.py $in --brisk $O/$lb --native-z $O/$lb.Zn --out $O/$lb.json --no-hash > $O/$lb.chk 2>&1
}
plain() { local lb=$1 in=$(inp $2); shift 2
  env $CAND CUSKY_DIRECT_ONLY=1 CUSKY_VERBOSE=1 $R/bin/cusky-$T $in -threads 8 -v -mixed 0 -timelimit 900 "$@" > $O/$lb.plain.log 2>&1 < /dev/null; }
lt() {      # $1 test id, $2 label, $3 instance, then lift_test_check.py options
  local id=$1 lb=$2 in=$(inp $3); shift 3
  local out; out=$($PY -I $B/lift_test_check.py $O/$lb.json --problem $in --zn $O/$lb.Zn "$@" 2>&1); local rc=$?
  local nr=$( [ -s $O/$lb.Zn ] && [ -s $O/$lb.Zr ] && ! cmp -s $O/$lb.Zn $O/$lb.Zr && echo 1 || echo 0)
  ok "$([ $rc = 0 ] && [ $nr = 1 ] && echo 1)" "$id $lb: $out; Zn file differs from C - A'y: $nr; maps: $(grep -o '"maps": "[^"]*' $O/$lb.Zn.meta.json | cut -c10-170)"
}
E1='{"1": [[1,0,0,0,0]]}'
U='{"1": [[1,0,0,0,0], [0,1,-1,0,0]]}'
echo "== L0 the export does not change the solve"
for nm in fr1 fr2 fr4 neu1 spar060-020-1_LS inc_1200; do
  solve $nm $nm; plain $nm $nm
  s=$($PY -I $R/bench/compare_logs.py $O/$nm.plain.log $O/$nm.log | head -1)
  ok "$(case "$s" in identical*) echo 1;; esac)" "L0 $nm: the solve with the export = without ($s)"
done
echo "== L1 one facial-reduction step, known lift (a selection)"
lt L1 fr1 fr1 --zero-dirs "$E1" --maps 'PSD-preserving lift'
echo "== L2 several facial-reduction steps"
lt L2 fr4 fr4 --zero-dirs "$U" --non-orthonormal --maps 'PSD-preserving lift'
ok "$(grep -q 'depth 2' $O/fr4.log && echo 1)" "L2 fr4: $(grep -m1 'facial reduction removed' $O/fr4.log)"
solve e_moment_stable e_moment_stable_17_0.5_2_2 -tol 1e-6
lt L2 e_moment_stable e_moment_stable_17_0.5_2_2 --maps 'PSD-preserving lift'
ok "$(grep -q 'depth 3' $O/e_moment_stable.log && echo 1)" "L2 e_moment_stable: $(grep -m1 'facial reduction removed' $O/e_moment_stable.log)"
solve tiger_texture tiger_texture -tol 1e-6
lt L2 tiger_texture tiger_texture --maps 'PSD-preserving lift'
echo "== L3 several SDP blocks and an LP block"
solve fr3 fr3
lt L3 fr3 fr3 --zero-dirs '{"1": [[0,0,0,1]], "2": [[1,0,0]]}' --maps 'PSD-preserving lift'
ok "$($PY -I -c "
import json,sys; sys.path.insert(0,'$R/tools'); import dimacs_check as dc
P=dc.read_problem('$(inp fr3)'); Z=dc.read_brisk_blocks('$O/fr3.Zn', P.blocks); print(1 if Z[2][1] == 0 else 0)")" "L3 fr3: the LP slack of the removed variable is 0"
echo "== L4 a non-orthonormal basis"
lt L4 fr2 fr2 --zero-dirs "$U" --non-orthonormal --maps 'PSD-preserving lift'
echo "== L5 a nonzero dual equality residual"
solve early_fr2 fr2 -maxit 2 -nopolish -nodd
lt L5 early_fr2 fr2 --zero-dirs "$U" --min-err3 1e-6 --min-onface 1e-6 --non-orthonormal
solve early_fr4 fr4 -maxit 2 -nopolish -nodd
lt L5 early_fr4 fr4 --zero-dirs "$U" --min-err3 1e-6 --min-onface 1e-6
solve early_G40_mb G40_mb -maxit 4 -nopolish -nodd
lt L5 early_G40_mb G40_mb --min-err3 1e-6 --min-onface 1e-6
solve G40_mb G40_mb -tol 1e-6
lt L5 G40_mb G40_mb --maps 'PSD-preserving lift'
echo "== L6 a polished X"
solve swissroll swissroll -tol 1e-6
lt L6 swissroll swissroll --polished --maps 'PSD-preserving lift'
echo "== L7 symmetry with facial reduction"
solve fr5 fr5 -symmin 1
lt L7 fr5 fr5 --zero-dirs '{"1": [[1,1,1,1,1,1,1,1]]}' --maps 'symmetry reduction'
grep -E '^presolve: (symmetry|facial)' $O/fr5.log | head -4
for nm in neu1 taha1b; do solve $nm $nm -tol 1e-6; lt L7 $nm $nm --maps 'PSD-preserving lift|symmetry reduction'; done
echo "== L8 facial reduction with the dual form"
solve fr6_dual fr6 -dualize 1
lt L8 fr6_dual fr6 --zero-dirs '{"1": [[0,0,0,0,1]]}' --maps 'dual form' --need valid,psd
grep -E '^presolve: (dual form|facial)' $O/fr6_dual.log | head -3
solve fr6 fr6
lt L8 fr6 fr6 --zero-dirs '{"1": [[0,0,0,0,1]]}' --maps 'PSD-preserving lift'
solve spar060 spar060-020-1_LS -tol 1e-6
lt L8 spar060 spar060-020-1_LS --maps 'dual form' --need valid,psd
solve fap09 fap09 -tol 1e-6
lt L8 fap09 fap09 --maps 'dual form' --need valid,psd
echo "== L13 the solve's second point (alt_judge returns the point before the polishes; v6: its own capture, mapped)"
lt L13 inc_1200 inc_1200 --maps 'PSD-preserving lift|second point'
ok "$(grep -q "the solve's second point (the method's point before the polishes).*returned" $O/inc_1200.log && echo 1)" "L13 inc_1200: $(grep -m1 "the solve's second point" $O/inc_1200.log | cut -c1-120)"
echo "test_psd_lift: $pass passed, $fail failed ($(date -Is))"
