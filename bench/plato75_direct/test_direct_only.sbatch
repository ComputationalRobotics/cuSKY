#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -J plato75d-dotest
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_native_z/tests/direct_only/test-%j.out
# Tests of the direct-only mode (tools/apply_direct_hooks.py, CUSKY_DIRECT_ONLY=1) of the build $TAG (default d1):
#  T1 mode off: the build reproduces the campaign's b33 line for line (bench/compare_logs.py) on BRISK's examples and
#     on PLATO's 1dc.1024 and theta12;
#  T2 mode on, where BRISK already runs the factored interior-point method: the same log as mode off (the banner aside);
#  T3 theta12 (BRISK's matrix-free first attempt): no matrix-free line, the interior-point method;
#  T4 G48mc (BRISK's automatic Burer-Monteiro): no Burer-Monteiro line, the interior-point method;
#  T5 the "does not fit" restart (BRISK_MEMGB small): mode off restarts with the first-order engine, mode on stops (17);
#  T6 options that ask for another engine stop the run (17); their 0 forms are accepted;
#  T7 the file types of other solvers (.mps, .qps, .cbf, a SeDuMi .mat without semidefinite blocks) stop the run (17);
#  T8 truss1 (all blocks of order <= 2: BRISK's SOCP route): mode on solves it by the interior-point method, same optimum.
set -u
R=$HOME/cuSKY; T=${TAG:-d1}
O=$R/results/plato75_direct_ipm_native_z/tests/direct_only/${SLURM_JOB_ID:-local}; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
EX=$R/third_party/brisk-1.6.5/examples; CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
PY=$HOME/cusky-bench-env/bin/python3
echo "test_direct_only: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?} build $T ($(sha256sum $R/bin/cusky-$T | cut -c1-16)) b33 ($(sha256sum $R/bin/cusky-b33 | cut -c1-16)); $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
pass=0; fail=0
ok() { if [ "$1" = 1 ]; then pass=$((pass + 1)); echo "PASS $2"; else fail=$((fail + 1)); echo "FAIL $2"; fi; }
run() {   # $1 build, $2 label, $3 input, $4 direct (0/1), then extra arguments; log $O/<label>.<build>.do<d>.log, exit code in .rc
  local b=$1 lb=$2 in=$3 dz=$4; shift 4
  local de=""; [ $dz = 1 ] && de="CUSKY_DIRECT_ONLY=1"
  env $CAND $de OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 $R/bin/cusky-$b $in -threads 8 -v -mixed 0 -timelimit 900 "$@" \
    > $O/$lb.$b.do$dz.log 2> $O/$lb.$b.do$dz.err < /dev/null
  echo $? > $O/$lb.$b.do$dz.rc
}
rc() { cat $O/$1.rc; }
same() { $PY -I $R/bench/compare_logs.py $O/$1.log $O/$2.log | head -1; }
has() { grep -q -F -- "$2" $O/$1.log; }
isid() { case "$1" in identical*) return 0;; *) return 1;; esac; }
obj() { grep -m1 -o 'primal <C,X> = [-+0-9.e]*' $O/$1.log | awk '{print $4}'; }

echo "== T1 mode off: $T = b33"
for nm in control1 theta1 truss1 arch0 band120 hidden_symmetry23; do
  run b33 $nm $EX/$nm.dat-s 0; run $T $nm $EX/$nm.dat-s 0
  s=$(same $nm.b33.do0 $nm.$T.do0); ok "$(isid "$s" && echo 1)" "T1 $nm: $s"
done
for nm in 1dc.1024 theta12; do
  run b33 $nm $CANON/$nm.dat-s 0; run $T $nm $CANON/$nm.dat-s 0
  s=$(same $nm.b33.do0 $nm.$T.do0); ok "$(isid "$s" && echo 1)" "T1 $nm: $s"
done
echo "== T2 mode on where BRISK runs the interior-point method anyway"
for nm in control1 theta1 arch0 hidden_symmetry23 1dc.1024; do   # (band120: BRISK takes the SOCP route there; see T8)
  in=$EX/$nm.dat-s; [ -e $in ] || in=$CANON/$nm.dat-s
  run $T $nm $in 1
  s=$(same $nm.$T.do0 $nm.$T.do1)
  ok "$(isid "$s" && has $nm.$T.do1 "cuSKY direct-only mode" && [ "$(rc $nm.$T.do1)" = "$(rc $nm.$T.do0)" ] && echo 1)" "T2 $nm: $s, banner, exit $(rc $nm.$T.do1)"
done
echo "== T3 theta12: no matrix-free attempt"
run $T theta12 $CANON/theta12.dat-s 1
ok "$(! grep -q -i 'matrix-free' $O/theta12.$T.do1.log && has theta12.$T.do1 "Solve:             interior-point method" && echo 1)" \
   "T3 theta12: $(grep -m1 '^  Solve:' $O/theta12.$T.do1.log | tr -s ' ') exit $(rc theta12.$T.do1); mode off: $(grep -c -i 'matrix-free' $O/theta12.$T.do0.log) matrix-free lines"
echo "== T4 G48mc: no Burer-Monteiro"
run $T G48mc $CANON/G48mc.dat-s 1
ok "$(! grep -q 'Burer-Monteiro' $O/G48mc.$T.do1.log && has G48mc.$T.do1 "Solve:             interior-point method" && echo 1)" \
   "T4 G48mc: $(grep -m1 '^  Solve:' $O/G48mc.$T.do1.log | tr -s ' ') $(grep -m1 '^status:' $O/G48mc.$T.do1.log) exit $(rc G48mc.$T.do1)"
echo "== T5 the 'does not fit' restart (BRISK_MEMGB=0.01: half the limit is below the 8 m^2 bytes of theta3's M)"
BRISK_MEMGB=0.01 run $T theta3_mem $EX/theta3.dat-s 0
BRISK_MEMGB=0.01 run $T theta3_mem $EX/theta3.dat-s 1
ok "$(has theta3_mem.$T.do0 "restarting with the first-order engine" && echo 1)" "T5 mode off: BRISK restarts with the first-order engine (exit $(rc theta3_mem.$T.do0))"
ok "$([ "$(rc theta3_mem.$T.do1)" = 17 ] && has theta3_mem.$T.do1 "cuSKY direct-only: STOP: the dense Schur complement" && ! grep -q -E 'restarting with the first-order engine|^first-order|first-order engine:' $O/theta3_mem.$T.do1.log && echo 1)" \
   "T5 mode on: exit $(rc theta3_mem.$T.do1): $(grep -m1 'STOP' $O/theta3_mem.$T.do1.log | cut -c1-150)"
echo "== T6 options asking for another engine"
k=0
for opt in "-fom 1" "-mftry 1" "-bm 1" "-bm -1" "-dual" "-dualold" "-prec dd" "-mfipm 1" "-mfipm 2" "-lralm 1" "-crossover 1" "-fombound 1" "-fomrace 0.2" "-conesolver 1"; do
  k=$((k + 1)); run $T opt$k $EX/control1.dat-s 1 $opt
  ok "$([ "$(rc opt$k.$T.do1)" = 17 ] && has opt$k.$T.do1 "STOP: the option" && echo 1)" "T6 '$opt': exit $(rc opt$k.$T.do1)"
done
for opt in "-fom 0" "-mftry 0" "-dual 0" "-bm 0" "-crossover 0"; do
  k=$((k + 1)); run $T opt$k $EX/control1.dat-s 1 $opt
  ok "$([ "$(rc opt$k.$T.do1)" = 0 ] && echo 1)" "T6 '$opt' accepted: exit $(rc opt$k.$T.do1)"
done
echo "== T7 file types of other solvers"
for f in afiro.mps hs21.qps soc_small.cbf soc_small.mat; do
  run $T ft_$f $EX/$f 1
  ok "$([ "$(rc ft_$f.$T.do1)" = 17 ] && has ft_$f.$T.do1 "cuSKY direct-only: STOP" && echo 1)" "T7 $f: exit $(rc ft_$f.$T.do1): $(grep -m1 'STOP' $O/ft_$f.$T.do1.log | cut -c1-120)"
done
echo "== T8 truss1 and band120 (all blocks of order <= 2 after the chordal conversion): the interior-point method instead of the SOCP route"
run $T band120 $EX/band120.dat-s 1
ok "$(grep -q -i 'solved by the SOCP solver' $O/band120.$T.do0.log && ! grep -q -i 'SOCP solver' $O/band120.$T.do1.log && has band120.$T.do1 "Solve:             interior-point method" && echo 1)" \
   "T8 band120: mode off by the SOCP solver, mode on $(grep -m1 '^  Solve:' $O/band120.$T.do1.log | tr -s ' '); objectives $(obj band120.$T.do0) / $(obj band120.$T.do1)"
run $T truss1 $EX/truss1.dat-s 1
a=$(obj truss1.$T.do0); b=$(obj truss1.$T.do1)
ok "$(! grep -q -i 'SOCP solver' $O/truss1.$T.do1.log && has truss1.$T.do1 "Solve:             interior-point method" && \
     awk -v a=$a -v b=$b 'BEGIN{d=a-b; if (d<0) d=-d; exit !(d <= 1e-6 * (1 + (a<0?-a:a)))}' && echo 1)" \
   "T8 truss1: mode off $(grep -c -i 'SOCP solver' $O/truss1.$T.do0.log) SOCP lines, objective $a; mode on objective $b, $(grep -m1 '^  Solve:' $O/truss1.$T.do1.log | tr -s ' ')"
echo "test_direct_only: $pass passed, $fail failed ($(date -Is))"
