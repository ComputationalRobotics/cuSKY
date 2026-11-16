#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-inj
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage2_inject/slurm-%j.out
# Stage 2 failure recovery inside real runs (gpu/cusky_dense.cu injection switches):
#   nomem    the device "has no room": the CPU path must give BRISK's log (compared with brisk-ref on this node)
#   factfail the first 3 FP64 device factorizations report failure (-mixed 0): BRISK's ladder must recover
#   floatfail every FP32 factorization fails: BRISK must go to FP64 (want_double) and finish
set -u
R=$HOME/cuSKY; O=$R/results/stage2_inject; B=$R/bin/cusky-b6
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
nvidia-smi --query-gpu=name --format=csv,noheader
for name in 1dc.1024 theta12; do
  NT=8 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/ref
  CUSKY_INJECT_NOMEM=1 NT=8 $R/bench/run_one.sh $B $name $O/nomem
  echo "$name nomem vs ref: $(python3 -I $R/bench/compare_logs.py $O/ref/$name.log $O/nomem/$name.log | head -3)"
  CUSKY_INJECT_FACTFAIL=3 CUSKY_VERBOSE=2 NT=8 $R/bench/run_one.sh $B $name $O/factfail -mixed 0
  echo "$name factfail: $(python3 -I $R/bench/compare_result.py $O/ref/$name.log $O/factfail/$name.log)"
  grep -m6 "FP64 Cholesky m" $O/factfail/$name.err | sed 's/^/    /'
  CUSKY_INJECT_FLOATFAIL=1000 CUSKY_VERBOSE=1 NT=8 $R/bench/run_one.sh $B $name $O/floatfail
  echo "$name floatfail: $(python3 -I $R/bench/compare_result.py $O/ref/$name.log $O/floatfail/$name.log)"
  grep "cuSKY summary: FP64" $O/floatfail/$name.err | sed 's/^/    /'
done
echo ALLDONE
