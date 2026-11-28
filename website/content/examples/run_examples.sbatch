#!/bin/bash
#SBATCH -J cusky-examples
#SBATCH -p seas_gpu,gpu_requeue
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -C genoa
#SBATCH -c 12
#SBATCH --mem=32G
#SBATCH -t 00:20:00
set -eo pipefail
cd "${SLURM_SUBMIT_DIR:?submit from the repository root}"
source /etc/profile.d/lmod.sh
module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=12
binary=${CUSKY_EXAMPLE_BINARY:-bin/cusky-website}
output=website/content/examples
sha256sum "$binary"
nvidia-smi --query-gpu=name --format=csv,noheader
for name in theta3 control1; do
    input="third_party/brisk-1.6.5/examples/$name.dat-s"
    CUSKY_VERBOSE=1 "$binary" "$input" -mixed 0 -threads 12 -v > "$output/$name.default.log" 2>&1
    CUSKY_DIRECT_ONLY=1 CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 \
      CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 CUSKY_VERBOSE=1 "$binary" "$input" -mixed 0 -threads 12 -v > "$output/$name.benchmark.log" 2>&1
done
