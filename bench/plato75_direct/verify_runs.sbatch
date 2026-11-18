#!/bin/bash
#SBATCH -J plato75L-verify
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 0-12:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_psd_lifted/logs/verify-%j.out
# One H200 job of verification runs (bench/plato75_direct/verify_runs.sh; VR_* variables: the queue, the directories, the
# reference). The job runs its own copies of the scripts (<runs>/env/<job>/scripts/; a script replaced during a run
# leaves bash with a stale NFS handle).
set -u
B=$HOME/cuSKY/bench/plato75_direct
SN=$VR_RUNS/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/verify_runs.sh $B/run_one.sh $VR_CONF $VR_QUEUE $SN/ && sha256sum $SN/*
export VR_SCRIPTS=$SN
bash $SN/verify_runs.sh
