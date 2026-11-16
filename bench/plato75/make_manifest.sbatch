#!/bin/bash
#SBATCH -p test
#SBATCH -c 4
#SBATCH --mem=48G
#SBATCH -t 01:00:00
#SBATCH -J plato75-manifest
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/manifest-%j.out
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
$HOME/cusky-bench-env/bin/python3 -I $HOME/cuSKY/bench/plato75/make_manifest.py
