#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=60G
#SBATCH -t 00:40:00
#SBATCH -J cusky-asmcost
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/asmcost_cpu/slurm-%j.out
# BRISK's own estimate of the assembly's work per iteration (the sum of its blocks' asm_cost, BLAS-3 flops), printed by
# its embedding-first rule (BRISK_HSDASMDBG=1) at setup; each run stops at 30 s. To calibrate a cost rule for the GPU
# assembly against the measured CPU assembly times of the 12-core campaign.
set -u
R=$HOME/cuSKY; O=$R/results/asmcost_cpu; B=$R/bin/brisk-ref-b6
export CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>/dev/null)
for n in trto5 buck5 vibra5 inc_1200 fap09 reimer5 NH2-.1A1.STO6G.r14 NH4+.1A1.STO6GN.r18 G60_mb biomedP theta12 theta102 neosfbr30e8 AlH_1-Sigma+_STO-6GN14r20g1T2_5 NH3_1-A1_STO-6GN10r16g1T2_5 BH2_2A1_STO-6GN7r14g1T2 1dc.1024 taha1c sensor_1000 neosfbr25 diamond_patch; do
  BRISK_HSDASMDBG=1 NT=12 CAP=30 $R/bench/run_one.sh $B $n $O
  printf "%-34s %s\n" $n "$(grep -m1 'embedding-first rule' $O/$n.log)"
done
echo ALLDONE
