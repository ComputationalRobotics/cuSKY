#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-b29t
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b29_test/slurm-%j.out
# b29 on diamond_patch (A100 node, 7 threads): the chunked row kernel of the GPU assembly (b28), and the sparse-Z
# products' time by phase with the device's leading dimension n (odd: 5477) and padded to a multiple of 32.
set -u
R=$HOME/cuSKY; O=$R/results/b29_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_PROF_DENSE=1 CUSKY_ZSP_TIMING=1 CUSKY_ASM_TIMING=1"
nvidia-smi --query-gpu=name,pci.bus_id,memory.total,clocks.sm,clocks.max.sm,power.limit --format=csv,noheader
for PAD in 0 1; do
    echo "=== diamond_patch LDPAD=$PAD $(date +%T)"
    env $CAND CUSKY_ZSP_LDPAD=$PAD $R/bin/cusky-b29 $D/diamond_patch.dat-s -threads 7 -v -mixed 0 > $O/pad${PAD}_diamond_patch.log 2> $O/pad${PAD}_diamond_patch.err
    echo "exit $?"; grep -h "^time:\|^status:" $O/pad${PAD}_diamond_patch.log
    grep -h "cuSKY sparse-Z products\|cuSKY GPU assembly:" $O/pad${PAD}_diamond_patch.log | tail -3
    grep -h "asm timing" $O/pad${PAD}_diamond_patch.log | head -2
done
echo ALLDONE
