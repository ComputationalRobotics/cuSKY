#!/bin/bash
# Development tests of the structured Direct IPM (2026-11-23) on one GPU: each line of the case file
#   label|binary tag|environment|input|extra flags
# runs cuSKY Direct-default (-mixed 0, the PLATO campaigns' GPU settings, direct-only) pinned to 12 cores, writing
# <out>/<label>.{log,err,X,y,time_v}. Nothing is deleted.
# usage: dev_test.sh <case file> <out dir>
set -u
R=$HOME/cuSKY; CASES=$1; OUT=$2; mkdir -p $OUT
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND_ENV="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 CUSKY_DIRECT_ONLY=1"
NT=12; CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>/dev/null)
{ date -Is; hostname; nvidia-smi -L; echo "cores $CORES"; for t in $(cut -d'|' -f2 $CASES | sort -u); do echo "cusky-$t $(sha256sum $R/bin/cusky-$t | cut -d' ' -f1)"; done; cat $CASES; } > $OUT/env.txt
$R/bin/cusky-d9 $R/third_party/brisk-1.6.5/examples/theta1.dat-s -threads 4 > /dev/null 2>&1   # (CUDA warm-up)
while IFS='|' read -r LAB TAG VENV F XF; do
  [ -z "$LAB" ] && continue; case "$LAB" in \#*) continue;; esac
  t0=$(date +%s.%N)
  /usr/bin/time -v -o $OUT/$LAB.time_v env $CAND_ENV $VENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES \
     $R/bin/cusky-$TAG $F -threads $NT -v -timelimit 3600 -mixed 0 $XF -x $OUT/$LAB.X -y $OUT/$LAB.y > $OUT/$LAB.log 2> $OUT/$LAB.err < /dev/null
  rc=$?
  echo "$LAB rc $rc wall $(awk -v a=$(date +%s.%N) -v b=$t0 'BEGIN{printf "%.2f", a-b}')" | tee -a $OUT/summary.txt
done < $CASES
echo "dev_test done $(date -Is)" >> $OUT/summary.txt
