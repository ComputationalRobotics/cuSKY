#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-cand
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/cand_check/slurm-%j.out
# The phase-B candidate (b20; GPU assembly by the cost rule at 3e10 flops, device-only M, dense offload from order
# CUSKY_DENSE_MINN, FP64 factors) on the instances whose path moved in the full pass: does each keep the campaign's status?
set -u
R=$HOME/cuSKY; O=$R/results/cand_check; CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>/dev/null)
nvidia-smi -L | head -2
for mn in 1024; do
  for n in trto5 vibra4 vibra5 buck5 NH2-.1A1.STO6G.r14 BH2_2A1_STO-6GN7r14g1T2; do
    CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=3e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=$mn NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b20 $n $O/minn$mn -mixed 0
    echo "minn $mn $(python3 -I $R/bench/compare_result.py $CAMP/$n.log $O/minn$mn/$n.log | cut -c1-230)"
    grep -h "BRISK's estimate" $O/minn$mn/$n.log | head -1
  done
done
echo ALLDONE
