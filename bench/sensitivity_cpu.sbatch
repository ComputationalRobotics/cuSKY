#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=60G
#SBATCH -t 03:00:00
#SBATCH -J cusky-sens
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/sensitivity_cpu/slurm-%j.out
# How sensitive is BRISK's own outcome to rounding on the instances whose status or iterations moved under cuSKY's
# GPU paths? The reference build with BRISK's own switches that change only the rounding (the same algorithm):
# BRISK_ASMF=0 (the row products in double throughout), BRISK_SYTRF=0 (LAPACK's dsytrf for the saddle system),
# BRISK_MVFREE=0 (the PCG products from the stored M), BRISK_ASMSERIAL=1 (the assembly in one pass).
set -u
R=$HOME/cuSKY; O=$R/results/sensitivity_cpu; B=$R/bin/brisk-ref-b6
export CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>/dev/null)
lscpu | grep "Model name"; echo "cores $CORES"
for n in NH2-.1A1.STO6G.r14 trto5 inc_1200; do
  for v in default ASMF=0 SYTRF=0 MVFREE=0 ASMSERIAL=1; do
    e=""; [ $v != default ] && e="BRISK_$v"
    env $e NT=12 $R/bench/run_one.sh $B $n $O/$v
    printf "%-20s %-12s %s | %s\n" $n $v "$(grep -m1 -E '^status' $O/$v/$n.log | cut -c1-70)" "$(grep -m1 -o '^time: total [0-9.]*s' $O/$v/$n.log)"
  done
done
echo ALLDONE
