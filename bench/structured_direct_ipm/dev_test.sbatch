#!/bin/bash
#SBATCH -J sdipm-dev
#SBATCH -p gpu_h200,seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=400G
#SBATCH -t 0-04:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/dev/devtest-%j.out
# usage: sbatch dev_test.sbatch <case file> <out subdir name>
set -u
R=$HOME/cuSKY; S=$R/results/structured_direct_ipm/dev/$2; mkdir -p $S; cp $R/bench/structured_direct_ipm/dev_test.sh $1 $S/
bash $S/dev_test.sh $S/$(basename $1) $S
