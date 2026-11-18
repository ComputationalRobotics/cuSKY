#!/bin/bash
#SBATCH -J plato75d
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 1-00:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_native_z/logs/campaign-%j.out
# One job of the Direct-IPM experiment = one H200 (bench/plato75_direct/campaign.sh claims work from the shared queue).
# PLATO75D_RUNS, PLATO75D_SOLROOT, PLATO75D_QUEUE, PLATO75D_CONF, PLATO75D_JOBNAME override the directories (the pilot).
# usage: sbatch campaign.sbatch [max items]. The job runs its own copies of campaign.sh and run_one.sh (in
# <runs>/env/<job>/scripts/): a script replaced while a job on another node reads it leaves that job's bash with a stale
# NFS handle (historical pilot, 2026-11-15).
set -u
B=$HOME/cuSKY/bench/plato75_direct
O=${PLATO75D_RUNS:-$HOME/cuSKY/results/plato75_direct_ipm_native_z/runs}
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/campaign.sh $B/run_one.sh ${PLATO75D_CONF:-$B/campaign.conf} $SN/ && sha256sum $SN/*
export PLATO75D_SCRIPTS=$SN
bash $SN/campaign.sh "$@"
