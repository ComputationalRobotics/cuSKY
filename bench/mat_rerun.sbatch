#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 00:30:00
#SBATCH -J cusky-mat
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/mat_rerun/slurm-%j.out
# hamming_9_5_6 and torusg3-15 from the campaign's input (the DIMACS .mat files; bench/run_one.sh now takes the input
# named in the campaign's log): cuSKY's stage-2 default (b18) and the candidate configuration (b20), against the campaign.
set -u
R=$HOME/cuSKY; O=$R/results/mat_rerun; CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>/dev/null)
for n in hamming_9_5_6 torusg3-15; do
  NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b18 $n $O/s2
  CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=3e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=2048 NT=8 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b20 $n $O/best -mixed 0
  for v in s2 best; do echo "$v $(grep -o 'input [^ ]*' $O/$v/$n.meta | sed 's#.*/##') $(python3 -I $R/bench/compare_result.py $CAMP/$n.log $O/$v/$n.log | cut -c1-200)"; done
done
echo ALLDONE
