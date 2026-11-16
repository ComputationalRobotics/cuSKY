#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-sampd
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/sample_diamond/slurm-%j.out
# Where does diamond_patch's time go once the dense kernels are on the GPU? b21 in the campaign's candidate configuration on
# 8 cores, gdb stack samples every second (tools/stack_sample.sh), with the dense profile.
set -u
R=$HOME/cuSKY; O=$R/results/sample_diamond
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
F=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa/diamond_patch.dat-s
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_PROF_DENSE=1 CUSKY_VERBOSE=1
$R/bin/cusky-b22 $F -threads 7 -v -mixed 0 > $O/diamond_patch.log 2>&1 &
PID=$!
sleep 5
$R/tools/stack_sample.sh $PID 900 1.0 $O/stacks.txt
wait $PID
grep -h "^time:" $O/diamond_patch.log
echo "samples: $(grep -c '^=== sample' $O/stacks.txt)"
python3 -I $R/tools/stack_agg.py $O/stacks.txt 25
echo ALLDONE
