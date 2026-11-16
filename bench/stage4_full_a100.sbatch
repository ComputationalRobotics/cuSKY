#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 06:00:00
#SBATCH -J cusky-full
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage4_full_a100/slurm-%j.out
# Correctness of a candidate configuration over the benchmark (72 instances; theta123 needs the H200): each result
# compared with the 12-core CPU campaign's log (status, iterations, objectives, DIMACS) by bench/compare_result.py.
# env: BIN (cuSKY binary), TAG (output subfolder), FLAGS (extra BRISK flags), and the CUSKY_* switches of the variant.
# Timings here are not the measurement (8 cores, shared node); statuses, iterations and errors are.
set -u
R=$HOME/cuSKY; OUT=$R/results/stage4_full_a100/${TAG:-cand}; BIN=${BIN:-$R/bin/cusky-b14}
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
mkdir -p $OUT; export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $OUT/env.txt)
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; echo "bin $BIN flags [${FLAGS:-}] cores $CORES"; env | grep '^CUSKY_' | sort | tr '\n' ' '; echo
for name in $(cat ${LIST:-$R/bench/plato72_a100.txt}); do
  [ -s $OUT/$name.log ] && grep -q -E '^ *Time:' $OUT/$name.log && continue
  NT=8 CAP=1800 $R/bench/run_one.sh $BIN $name $OUT ${FLAGS:-}
  python3 -I $R/bench/compare_result.py /n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac/$name.log $OUT/$name.log
done
echo ALLDONE
