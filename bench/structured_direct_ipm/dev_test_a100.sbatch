#!/bin/bash
#SBATCH -J sdipm-a100
#SBATCH -p seas_gpu,gpu
#SBATCH --gres=gpu:nvidia_a100-sxm4-80gb:1
#SBATCH -c 16
#SBATCH --mem=160G
#SBATCH -t 0-03:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/dev/devtest-%j.out
# usage: sbatch dev_test.sbatch <case file> <out subdir name>
set -u
R=$HOME/cuSKY; S=$R/results/structured_direct_ipm/dev/$2; mkdir -p $S; cp $R/bench/structured_direct_ipm/dev_test.sh $1 $S/
bash $S/dev_test.sh $S/$(basename $1) $S
[ -x $R/bin/test_spgpu-d10 ] && CUSKY_SPGPU_MINFLOPS=0 CUSKY_SPGPU_MINSN=0 OMP_NUM_THREADS=4 $R/bin/test_spgpu-d10 > $S/test_spgpu_d10.txt 2>&1
