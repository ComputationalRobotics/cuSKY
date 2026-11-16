#!/bin/bash
#SBATCH -J cusky-examples
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 12
#SBATCH --mem=32G
#SBATCH -t 00:20:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/website/content/examples/run-%j.out
# Real example runs for the website's Getting Started page: cuSKY (bin/cusky-b33, the campaigns' binary) on two of
# BRISK's bundled examples, with the default environment and with the benchmark configuration. The logs are shown on
# the site verbatim.
set -u
cd /n/home00/yukuanwei/cuSKY
O=website/content/examples
echo "examples: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}"; nvidia-smi -L
echo "binary: bin/cusky-b33 $(sha256sum bin/cusky-b33 | cut -d' ' -f1)"
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1
CAND_ENV="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
for n in theta3 control1; do
  CUSKY_VERBOSE=1 bin/cusky-b33 third_party/brisk-1.6.5/examples/$n.dat-s -mixed 0 -threads 12 -v > $O/$n.default.log 2>&1; echo "$n default: exit $?"
  env $CAND_ENV CUSKY_VERBOSE=1 bin/cusky-b33 third_party/brisk-1.6.5/examples/$n.dat-s -mixed 0 -threads 12 -v > $O/$n.benchmark.log 2>&1; echo "$n benchmark configuration: exit $?"
done
echo "examples: done $(date -Is)"
