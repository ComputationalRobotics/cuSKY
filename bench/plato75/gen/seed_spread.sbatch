#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=24G
#SBATCH -t 01:00:00
#SBATCH -J prob24-seeds
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/generated/seeds-%j.out
source /etc/profile.d/lmod.sh 2>/dev/null; module load matlab/R2024b-fasrc01 >/dev/null 2>&1
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/probe_work; mkdir -p $W; cd $W
matlab -nodisplay -nosplash -batch "addpath('$HOME/cuSKY/bench/plato75/gen'); seed_spread([0 1 2 3 -1 -2], '$HOME/cuSKY/results/plato75/source/generators')" 2>&1 | grep -v "^\s*$"
