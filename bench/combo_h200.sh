#!/bin/bash
# Experiment (not the baseline): the measured improvements together on the H200 - GPU assembly (CUSKY_GPUASM=1),
# FP64 factors (-mixed 0) and no matrix-free first attempt (-mftry 0) - on the Schur-dominated instances, with the
# GPU assembly alone for comparison. Same node, same 12 pinned cores as results/stage2_h200.
R=$HOME/cuSKY; O=$R/results/stage2_h200; B=$R/bin/cusky-b10
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>/dev/null)
for n in theta12 theta102 neosfbr30e8 theta123; do
  CUSKY_GPUASM=1 NT=12 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/gasm/r1
  CUSKY_GPUASM=1 NT=12 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/combo/r1 -mixed 0 -mftry 0
  echo "$(date +%T) $n: ref $(grep -m1 -o '^time: total [0-9.]*s' $O/ref/r1/$n.log) gpu $(grep -m1 -o '^time: total [0-9.]*s' $O/gpu/r1/$n.log) gasm $(grep -m1 -o '^time: total [0-9.]*s' $O/gasm/r1/$n.log) combo $(grep -m1 -o '^time: total [0-9.]*s' $O/combo/r1/$n.log)"
done
echo "combo: done $(date -Is)"
