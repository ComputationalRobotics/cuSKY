#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-sd29
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/sample_diamond_b29/slurm-%j.out
# Where does diamond_patch's time go with round 2's paths (b29, the round-2 configuration, 7 threads)? gdb stack samples
# every 0.5 s (tools/stack_sample.sh), with the routine and dense-offload profiles.
set -u
R=$HOME/cuSKY; O=$R/results/sample_diamond_b29
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
F=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa/diamond_patch.dat-s
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_PROF_DENSE=1 CUSKY_ZSP_TIMING=1
$R/bin/cusky-b29 $F -threads 7 -v -mixed 0 > $O/diamond_patch.log 2>&1 &
PID=$!
sleep 3
$R/tools/stack_sample.sh $PID 900 0.5 $O/stacks.txt
wait $PID
grep -h "^time:" $O/diamond_patch.log
echo "samples: $(grep -c '^=== sample' $O/stacks.txt)"
python3 -I $R/tools/stack_agg.py $O/stacks.txt 30
echo ALLDONE
