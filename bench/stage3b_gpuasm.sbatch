#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 03:00:00
#SBATCH -J cusky-gasm3b
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage3b_gpuasm/slurm-%j.out
# Stage 3 completion: the solve path with the GPU assembly (CUSKY_GPUASM=1) against the stage-2 path (GPU factor,
# CPU assembly), same binary (b11), same node, same 8 pinned cores, one run each, on the instances the b11 routes
# newly cover. The fastest first, so that a time-out loses the long ones only.
set -u
R=$HOME/cuSKY; O=$R/results/stage3b_gpuasm; B=$R/bin/cusky-b11
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O/env.txt)
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; echo "cores $CORES"
for n in neosfbr25 fap09 reimer5 NH2-.1A1.STO6G.r14 trto5 buck5 vibra5 inc_1200 NH4+.1A1.STO6GN.r18 neosfbr30e8 G60_mb diamond_patch biomedP; do
  CUSKY_GPUASM=0 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/base
  CUSKY_GPUASM=1 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/gasm
  echo "$n: $(python3 -I $R/bench/compare_result.py $O/base/$n.log $O/gasm/$n.log)"
  grep -h "cuSKY GPU assembly" $O/gasm/$n.log | head -3
  grep -h "^time:" $O/base/$n.log $O/gasm/$n.log | cut -c1-160
done
echo ALLDONE
