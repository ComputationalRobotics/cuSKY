#!/bin/bash
# The H200 pilot of the Direct-IPM experiment: the seven historical cuSKY S4 node3 failures (queue_pilot.txt: 1dc.1024,
# 1et.2048, 1tc.2048, G48mc, swissroll, theta102, theta123), all four configurations, the full protocol (3600 s limit,
# repeats, verification runs with the native Z), in its own directories (results/plato75_direct_ipm_native_z/pilot/,
# netscratch plato75_direct_solutions_pilot/). Then its checks:
#   bash pilot.sh check
# usage: bash pilot.sh [jobs (default 2) | check]
set -u
R=$HOME/cuSKY; P=$R/results/plato75_direct_ipm_native_z/pilot
mkdir -p $P/logs $P/checks
export PLATO75D_RUNS=$P/runs PLATO75D_SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions_pilot \
       PLATO75D_QUEUE=$R/bench/plato75_direct/queue_pilot.txt PLATO75D_JOBNAME=plato75d-pilot PLATO75D_CHECKS=$P/checks
if [ "${1:-}" = check ]; then
  sbatch -J plato75d-pilot-check -o $P/checks/slurm-%j.out --export=ALL $R/bench/plato75_direct/check_all.sbatch
else
  for j in $(seq 1 ${1:-2}); do sbatch -J plato75d-pilot -o $P/logs/campaign-%j.out --export=ALL $R/bench/plato75_direct/campaign.sbatch; done
fi
