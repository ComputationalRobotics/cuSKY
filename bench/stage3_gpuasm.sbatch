#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:30:00
#SBATCH -J cusky-gasm
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage3_gpuasm/slurm-%j.out
# Stage 3: the GPU assembly used by the solve (CUSKY_GPUASM=1) against the stage-2 path (GPU factor, CPU assembly),
# same binary, same node, same 8 pinned cores. NH2 has LP variables: the GPU assembly must step aside.
set -u
R=$HOME/cuSKY; O=$R/results/stage3_gpuasm; B=$R/bin/cusky-b10
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O/env.txt)
nvidia-smi --query-gpu=name --format=csv,noheader; echo "cores $CORES"
for n in BH2_2A1_STO-6GN7r14g1T2 CH2_1A1_STO-6GN8r14g1T2 NH2-.1A1.STO6G.r14 NH3_1-A1_STO-6GN10r16g1T2_5 H3O+_1-A1_STO-6GN10r16g1T2_5 AlH_1-Sigma+_STO-6GN14r20g1T2_5; do
  CUSKY_GPUASM=0 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/base
  CUSKY_GPUASM=1 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/gasm
  echo "$n: $(python3 -I $R/bench/compare_result.py $O/base/$n.log $O/gasm/$n.log)"
  grep -h "cuSKY GPU assembly" $O/gasm/$n.log | head -2
  grep -h "^time:" $O/base/$n.log $O/gasm/$n.log | cut -c1-140
done
echo ALLDONE
