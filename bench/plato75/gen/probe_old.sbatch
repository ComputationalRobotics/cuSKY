#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=24G
#SBATCH -t 02:00:00
#SBATCH -J prob24-old
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/generated/probe_old-%j.out
# Older MATLAB releases (fresh sessions, their startup stream) and the legacy twister seedings in R2024b.
set -u
source /etc/profile.d/lmod.sh 2>/dev/null
G=$HOME/cuSKY/results/plato75/source/generators; P=$HOME/cuSKY/bench/plato75/gen
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/probe_work; mkdir -p $W; cd $W
for v in R2012b-ncf R2015b-ncf R2019b-fasrc01-ncf; do
  module purge >/dev/null 2>&1; module load ncf/1.0.0-fasrc01 >/dev/null 2>&1
  module load matlab/$v >/dev/null 2>&1 || { echo "== $v: module load failed"; continue; }
  echo "== $v ($(which matlab))"
  for flags in "[0]" "[1]"; do
    timeout 1800 matlab -nodisplay -nosplash -r "addpath('$P'); probe_gen($flags, '$G'); exit" 2>&1 | grep -E "probe|rror" | sed "s/^/  $flags  /"
  done
done
module purge >/dev/null 2>&1; module load matlab/R2024b-fasrc01 >/dev/null 2>&1
echo "== R2024b legacy twister seedings"
matlab -nodisplay -nosplash -batch "addpath('$P'); legacy_tw('$G')" 2>&1 | grep -E "legacy|rror"
echo "done $(date -Is)"
