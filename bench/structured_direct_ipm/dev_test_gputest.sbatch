#!/bin/bash
#SBATCH -J sdipm-gtest
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=48G
#SBATCH -t 0-02:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/dev/devtest-%j.out
# usage: sbatch dev_test.sbatch <case file> <out subdir name>
set -u
R=$HOME/cuSKY; S=$R/results/structured_direct_ipm/dev/$2; mkdir -p $S; cp $R/bench/structured_direct_ipm/dev_test.sh $1 $S/
bash $S/dev_test.sh $S/$(basename $1) $S

