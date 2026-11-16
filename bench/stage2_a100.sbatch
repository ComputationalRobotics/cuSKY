#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 03:00:00
#SBATCH -J cusky-a100
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage2_a100/slurm-%j.out
# Stage 2 controlled comparison on a gpu_test A100 (8 cores: gpu_test's limit), the fallback while no H200 is granted:
# brisk-ref, cusky (BRISK's mixed-precision rule) and cusky -mixed 0 on the same node and the same 8 pinned cores.
# theta123 is left out (its dense M, 65 GB, does not fit in 40 GB).
OUT=$HOME/cuSKY/results/stage2_a100 NTH=8 STEP=check bash $HOME/cuSKY/bench/stage2_h200.sh
OUT=$HOME/cuSKY/results/stage2_a100 NTH=8 STEP=runs LARGE="theta102 neosfbr30e8" bash $HOME/cuSKY/bench/stage2_h200.sh
