#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=24G
#SBATCH -t 02:00:00
#SBATCH -J prob24-probe
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/generated/probe-%j.out
# Which MATLAB versions reproduce PLATO's prob_2_4_0 / prob_2_4_1? Fresh session per flag, then both flags in one
# session (prob_2_4_1 after prob_2_4_0). Prints b'y (the generator's optimal value) and data hashes per version.
set -u
source /etc/profile.d/lmod.sh 2>/dev/null
G=$HOME/cuSKY/results/plato75/source/generators
P=$HOME/cuSKY/bench/plato75/gen
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/probe_work; mkdir -p $W; cd $W
echo "node $(hostname) $(date -Is)"; lscpu | grep "Model name"
ls ~/Documents/MATLAB/startup.m ~/matlab/startup.m 2>/dev/null && echo "WARNING: a startup.m exists"
for v in ${VERSIONS:-R2012b-ncf R2015b-ncf R2019b-fasrc01-ncf R2022b-fasrc01 R2024b-fasrc01 R2026a-fasrc01}; do
  module purge >/dev/null 2>&1; module load matlab/$v >/dev/null 2>&1 || { echo "== $v: module load failed"; continue; }
  echo "== $v ($(which matlab))"
  for flags in "[0]" "[1]" "[0 1]"; do
    t0=$(date +%s)
    timeout 1800 matlab -nodisplay -nosplash -batch "addpath('$P'); probe_gen($flags, '$G')" 2>&1 | grep -E "probe|rror" | sed "s/^/  $flags  /"
    echo "  $flags  exit ${PIPESTATUS[0]}, $(( $(date +%s) - t0 )) s"
  done
done
echo "done $(date -Is)"
