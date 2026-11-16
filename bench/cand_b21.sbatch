#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-b21
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/cand_b21/slurm-%j.out
# b21 (prod_pat on the GPU from order 1,024) in the phase-B configuration, against the CPU campaign (status, objective,
# errors), on the instances whose blocks reach order 1,024.
set -u
R=$HOME/cuSKY; O=$R/results/cand_b21; CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>/dev/null)
nvidia-smi -L | head -2
for n in NH3_1-A1_STO-6GN10r16g1T2_5 H3O+_1-A1_STO-6GN10r16g1T2_5 trto5 vibra4 buck5 vibra5 inc_1200 NH4+.1A1.STO6GN.r18 G60_mb shmup5 AlH_1-Sigma+_STO-6GN14r20g1T2_5; do
  CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b21 $n $O -mixed 0
  echo "$(python3 -I $R/bench/compare_result.py $CAMP/$n.log $O/$n.log | cut -c1-250)"
  grep -h "cuSKY dense offload" $O/$n.log | grep -o "prod3 [^;]*" ; grep -h "^time:" $O/$n.log | cut -c1-170
done
echo ALLDONE
