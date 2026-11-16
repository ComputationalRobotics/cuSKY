#!/bin/bash
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 08:00:00
#SBATCH -J cusky-plato2
#SBATCH --exclude=holygpu8a12204   # GPU 0 there (bus 3D:00.0) has uncorrected ECC errors and fails every allocation
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato_h200_r2/slurm-%j.out
# The PLATO campaign, round 2, on one H200 (bench/plato_h200_r2.sh, configured by bench/plato_h200_r2.conf).
bash $HOME/cuSKY/bench/plato_h200_r2.sh
