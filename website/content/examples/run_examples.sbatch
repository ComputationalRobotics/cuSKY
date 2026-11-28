#!/bin/bash
#SBATCH -c 12
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH --constraint=genoa
#SBATCH --mem=128G
#SBATCH -t 00:10:00
set -eo pipefail
source /etc/profile.d/lmod.sh
module load gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=12 CUSKY_VERBOSE=1
binary=${CUSKY_EXAMPLE_BINARY:-bin/cusky}
output=website/content/examples
sha256sum "$binary"
nvidia-smi --query-gpu=name --format=csv,noheader
lscpu | rg 'Model name'
for name in theta3 control1; do
    input="third_party/brisk-1.6.5/examples/$name.dat-s"
    "$binary" "$input" -threads 12 -v > "$output/$name.default.log" 2>&1
    "$binary" "$input" -threads 12 -v -tol 1e-8 > "$output/$name.strict.log" 2>&1
done
