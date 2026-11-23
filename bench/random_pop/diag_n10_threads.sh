#!/bin/bash
# Diagnostic (not a result): cuSKY d8 on the n = 10 files, whose Schur complement (order 1,000-1,211) stays on the host
# (CUSKY_GPU_SOFTM=3000), repeated with 12 OpenMP threads (the campaign's setting) and with 1, on one CPU node; the
# campaign saw 0.3-0.6 s on one seas_gpu node and 5-7.5 s on two others for the same runs (host-threaded code only).
set -u
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
D=$HOME/cuadmm-data/random_pop/mat; O=$HOME/cuSKY/results/random_pop/diag_n10; mkdir -p $O
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 CUSKY_DIRECT_ONLY=1"
echo "node $(hostname) $(lscpu | grep 'Model name') cpus $(nproc) $(date -Is)"
for t in 12 1; do for f in randpop_n10_s1_moment randpop_n10_s1_scaled_moment; do for tol in 1e-6 1e-8; do for k in 1 2 3; do
  s=$(date +%s.%N); env $CAND OMP_NUM_THREADS=$t OPENBLAS_NUM_THREADS=1 taskset -c 0-$((t > 1 ? 11 : 0)) $HOME/cuSKY/bin/cusky-d8 $D/$f.mat -threads $t -v -timelimit 600 -mixed 0 -tol $tol > $O/$f.t$t.$tol.$k.log 2>&1
  e=$(date +%s.%N); echo "threads $t $f tol $tol run $k wall $(awk -v a=$e -v b=$s 'BEGIN{printf "%.3f", a-b}') $(grep -m1 '^status' $O/$f.t$t.$tol.$k.log) | $(grep -m1 'Schur factor' $O/$f.t$t.$tol.$k.log)"
done; done; done; done
