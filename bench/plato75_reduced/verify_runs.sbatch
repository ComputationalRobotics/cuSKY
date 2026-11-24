#!/bin/bash
#SBATCH -J plato75R-verify
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 0-03:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/verify-%j.out
# The reduced-problem check (2026-11-20): one GPU job of verification runs (bench/plato75_reduced/verify_runs.sh; VR_*
# variables: the queue, the directories, the reference). The job runs its own copies of the scripts
# (<runs>/env/<job>/scripts/; a script replaced during a run leaves bash with a stale NFS handle).
# The partition and GPU type may be overridden on the sbatch command line (e.g. a functional test on another GPU).
set -u
B=$HOME/cuSKY/bench/plato75_reduced
SN=$VR_RUNS/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/verify_runs.sh $B/run_one.sh $VR_CONF $VR_QUEUE $SN/ && sha256sum $SN/*
export VR_SCRIPTS=$SN
bash $SN/verify_runs.sh
