#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=64G
#SBATCH -t 01:30:00
#SBATCH -J cusky-dump
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage1_dumps/slurm-%j.out
# Stage 1: real Schur complements of BRISK's CPU path (cuSKY with CUSKY_GPU=0: identical to BRISK) at early, middle
# and late factorizations, with the first right-hand side and BRISK's refined solution (tools/apply_dump_hooks.py).
set -u
R=$HOME/cuSKY; BIN=$R/bin/cusky-b5; DD=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_dumps
for name in rose15 yalsdp neu2c vibra5 swissroll inc_1200 sensor_1000 1dc.1024 reimer5 taha1c neosfbr25 fap09; do
  mkdir -p $DD/$name
  CUSKY_GPU=0 CUSKY_DUMP_DIR=$DD/$name CUSKY_DUMP_MAXM=15000 CUSKY_DUMP_CALLS=1,4,8,12,16,20,25,30,40,50,60,80,100,120 \
    NT=12 CAP=1800 $R/bench/run_one.sh $BIN $name $R/results/stage1_dumps
  echo "$name: $(ls $DD/$name | grep -c '^M_f') dumps, $(du -sh $DD/$name | cut -f1); $(grep -m1 '^status' $R/results/stage1_dumps/$name.log)"
done
echo ALLDONE
