#!/bin/bash
#SBATCH -J randpop
#SBATCH -p seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=320G
#SBATCH -t 12:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/random_pop/logs/bigmem-%j.out
# The NEAR_LIMIT cuSKY files (bench/random_pop/bigmem.sh): one H200 and 320 GB of host memory (BRISK lets a dense Schur
# complement take at most half the job's memory limit: 147.4 GB needs >= 295 GB). Same job name as the campaign, so that
# the budget counts it. The job runs its own copies of the scripts (stale NFS handle pitfall, 2026-11-15).
set -u
B=$HOME/cuSKY/bench/random_pop
O=${RP_RUNS:-$HOME/cuSKY/results/random_pop/runs}
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/bigmem.sh $B/run_one.sh $B/nearlimit_decide.sh ${RP_CONF:-$B/campaign.conf} $SN/ && sha256sum $SN/*
export RP_SCRIPTS=$SN RP_CONF=$SN/$(basename ${RP_CONF:-campaign.conf})
bash $SN/bigmem.sh "$@"
