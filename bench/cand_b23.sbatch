#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:30:00
#SBATCH -J cusky-b23
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/cand_b23/slurm-%j.out
# b23 (the Lanczos step-length operator on the GPU) against b22, the campaign's candidate configuration, same node/cores.
set -u
R=$HOME/cuSKY; O=$R/results/cand_b23; CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>/dev/null)
nvidia-smi -L | head -2; lscpu | grep "Model name"
for n in G60_mb AlH_1-Sigma+_STO-6GN14r20g1T2_5 diamond_patch; do
  for b in b23 b22; do
    CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_PROF_DENSE=1 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-$b $n $O/$b -mixed 0
    echo "$b $(python3 -I $R/bench/compare_result.py $CAMP/$n.log $O/$b/$n.log | cut -c1-200)"
    grep -h "^time:" $O/$b/$n.log | cut -c1-170; grep -h "cuSKY dense offload" $O/$b/$n.log | grep -o "lanczos [^;]*"; grep -h "cuSKY profile: sdp_maxstep_lam" $O/$b/$n.log
  done
done
echo ALLDONE
