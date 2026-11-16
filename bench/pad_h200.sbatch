#!/bin/bash
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 00:20:00
#SBATCH -J cusky-pad
#SBATCH --exclude=holygpu8a12204   # GPU 0 there (bus 3D:00.0) has uncorrected ECC errors and fails every allocation
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/pad_bench/h200-%j.out
# Does the H200's FP64 rate depend on the leading dimension or on the order (tools/pad_bench.cu)? Plus the GPU's
# persistence mode and CUDA's start-up with lazy and eager module loading (tools/init_bench.cu), for the start-up item.
set -u
R=$HOME/cuSKY
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
date -Is; hostname; nvidia-smi --query-gpu=name,pci.bus_id,persistence_mode,driver_version --format=csv,noheader
$R/bin/pad_bench
echo "--- init_bench, CUDA_MODULE_LOADING unset"; $R/bin/init_bench 1
echo "--- init_bench, CUDA_MODULE_LOADING=EAGER"; CUDA_MODULE_LOADING=EAGER $R/bin/init_bench 1
echo ALLDONE
