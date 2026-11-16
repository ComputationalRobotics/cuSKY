#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 05:00:00
#SBATCH -J cusky-s4b
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage4b/slurm-%j.out
# (1) stage 3: the device-only M (CUSKY_GPUASM_NOHOST=1: no host copy of a device-assembled M, no host zeroing) must give
#     logs identical to the host-copy mode apart from times (any host reader of M would see a stale M otherwise).
# (2) stage 4: the dense-kernel offload against BRISK's CPU dense algebra, same binary (b20), node and cores, both with
#     the GPU assembly (forced: CUSKY_GPUASM=2) and FP64 factors, with the dense-kernel profile (CUSKY_PROF_DENSE=1).
set -u
R=$HOME/cuSKY; B=$R/bin/cusky-b20; O=$R/results/stage4b; ON=$R/results/stage3d_nohost
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O/env.txt)
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; nvidia-smi -L; echo "cores $CORES"
for n in theta12 NH3_1-A1_STO-6GN10r16g1T2_5 fap09 1dc.1024 theta102 neosfbr30e8; do
  for v in 0 1; do CUSKY_GPUASM=2 CUSKY_DENSE=1 CUSKY_GPUASM_NOHOST=$v CUSKY_VERBOSE=1 NT=8 $R/bench/run_one.sh $B $n $ON/nohost$v -mixed 0; done
  echo "== nohost $n: $(python3 -I $R/bench/compare_logs.py $ON/nohost0/$n.log $ON/nohost1/$n.log | head -2 | tr '\n' ' ')"
  grep -h "^time:" $ON/nohost0/$n.log $ON/nohost1/$n.log | cut -c1-200
done
for n in G60_mb inc_1200 shmup5 NH4+.1A1.STO6GN.r18 AlH_1-Sigma+_STO-6GN14r20g1T2_5 diamond_patch biomedP; do
  for v in 1 0; do
    CUSKY_GPUASM=2 CUSKY_PROF_DENSE=1 CUSKY_DENSE=$v CUSKY_VERBOSE=1 NT=8 $R/bench/run_one.sh $B $n $O/dense$v -mixed 0
  done
  echo "== $n: $(python3 -I $R/bench/compare_result.py $O/dense0/$n.log $O/dense1/$n.log)"
  grep -h "cuSKY dense offload" $O/dense1/$n.log | cut -c1-500
  grep -h "^time:" $O/dense0/$n.log $O/dense1/$n.log | cut -c1-220
  grep -h "cuSKY profile" $O/dense0/$n.log | head -14
done
echo ALLDONE
