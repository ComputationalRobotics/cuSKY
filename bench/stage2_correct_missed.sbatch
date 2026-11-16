#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 00:30:00
#SBATCH -J cusky-s2m
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage2_gputest/slurm-%j.out
# Stage 2 correctness on whatever gpu_test grants (8 cores): cuSKY with the dense Schur complement on the GPU,
# BRISK's default flags, one instance at a time; each result is compared with the 12-core CPU campaign's log
# (status, iterations, objective, DIMACS) by bench/compare_result.py. Timings here are NOT the stage-2 measurement.
set -u
R=$HOME/cuSKY; OUT=$R/results/stage2_gputest; BIN=${BIN:-$R/bin/cusky-b4}
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
for name in $(cat ${LIST:-$R/bench/stage2_correct_list.txt}); do
  [ -s $OUT/$name.log ] && grep -q -E '^ *Time:' $OUT/$name.log && continue
  NT=8 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $BIN $name $OUT
  python3 -I $R/bench/compare_result.py /n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac/$name.log $OUT/$name.log
done
echo ALLDONE
