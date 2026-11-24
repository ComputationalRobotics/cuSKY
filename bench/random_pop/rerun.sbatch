#!/bin/bash
#SBATCH -J randpop
#SBATCH -p seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 06:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/random_pop/logs/rerun-%j.out
# Timing sensitivity rerun of cuSKY's timed configurations (bench/random_pop/rerun_cusky.sh); not the primary result.
# usage: RR_QUEUE=<queue> sbatch [--mem=320G] rerun.sbatch
set -u
B=$HOME/cuSKY/bench/random_pop
O=${RR_RUNS:-$HOME/cuSKY/results/random_pop/sensitivity_rerun/runs}
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/rerun_cusky.sh $B/run_one.sh $B/campaign.conf $SN/ && sha256sum $SN/*
export RP_SCRIPTS=$SN RP_CONF=$SN/campaign.conf
bash $SN/rerun_cusky.sh
