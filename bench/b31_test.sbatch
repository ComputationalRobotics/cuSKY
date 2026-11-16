#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-b31t
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b31_test/slurm-%j.out
# b31 (Aop_ZR0X on the threads) against b30 on diamond_patch, the round-2 configuration, same node and cores.
set -u
R=$HOME/cuSKY; O=$R/results/b31_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_PROF_DENSE=1"
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader
for T in b30 b31 b30 b31; do
    echo "=== $T $(date +%T)"
    env $CAND $R/bin/cusky-$T $D/diamond_patch.dat-s -threads 7 -v -mixed 0 > $O/${T}_diamond_patch.log 2>&1
    echo "exit $?"; grep -h "^time:\|^status:" $O/${T}_diamond_patch.log
done
python3 -I $R/bench/compare_logs.py $O/b30_diamond_patch.log $O/b31_diamond_patch.log | head -3
echo ALLDONE
