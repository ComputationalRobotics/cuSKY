#!/bin/bash
#SBATCH -p test
#SBATCH -c 36
#SBATCH --mem=150G
#SBATCH -t 01:30:00
#SBATCH -J cusky-nodev
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/nodev_b33/slurm-%j.out
# b33 with round 2's whole configuration on a node without a GPU must give BRISK's own logs: every hook (dense offload
# and its cold start, Lanczos, sparse-Z products, GPU assembly and dispatch, end phase, postsolve) declines and BRISK's
# code runs. Matched flags: both with -mixed 0 (the candidate's FP64 factors; -mixed changes BRISK's own CPU path).
# Three runs at once on 12 cores each: ref -mixed 0, b33 (round-2 configuration) -mixed 0, and b33 with CUSKY_GPU=0.
set -u
R=$HOME/cuSKY; OUT=$R/results/nodev_b33
C0=$($R/bench/cpuset.sh 12 0); C1=$($R/bench/cpuset.sh 12 1); C2=$($R/bench/cpuset.sh 12 2)
echo "core groups: [$C0] [$C1] [$C2]; $(lscpu | grep 'Model name')"
C2V="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
for name in ${INST:-biggs hand vibra4 G40_mb rendl1_2000_1e-6 foot trto5 NH3_1-A1_STO-6GN10r16g1T2_5 inc_1200 shmup5 diamond_patch}; do
  CORES=$C0 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $OUT/ref_m0 -mixed 0 &
  env $C2V CUDA_VISIBLE_DEVICES= CORES=$C1 $R/bench/run_one.sh $R/bin/cusky-b33 $name $OUT/b33_nodev -mixed 0 &
  CUSKY_GPU=0 CORES=$C2 $R/bench/run_one.sh $R/bin/cusky-b33 $name $OUT/b33_gpu0 -mixed 0 &
  wait
  for v in b33_nodev b33_gpu0; do echo "$name ref -mixed 0 vs $v: $(python3 -I $R/bench/compare_logs.py $OUT/ref_m0/$name.log $OUT/$v/$name.log | head -3)"; done
done
echo ALLDONE
