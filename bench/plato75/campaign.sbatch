#!/bin/bash
#SBATCH -J plato75
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 2-00:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/logs/campaign-%j.out
# One campaign job = one H200 (bench/plato75/campaign.sh claims work from the shared queue). Pass PLATO75_RUNS,
# PLATO75_SOLROOT, PLATO75_QUEUE, ... through the environment for the pilot. usage: sbatch campaign.sbatch [max items]
# The job runs its own copies of campaign.sh and run_one.sh (in <runs>/env/<job>/scripts/): replacing a script that a
# job on another node is reading, even by an atomic rename, leaves that job's bash with a stale NFS handle (it died
# after the solver in the pilot, 2026-11-15), so the originals in bench/ can then be edited safely.
set -u
B=$HOME/cuSKY/bench/plato75
O=${PLATO75_RUNS:-$HOME/cuSKY/results/plato75/runs}
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/campaign.sh $B/run_one.sh $SN/ && sha256sum $SN/campaign.sh $SN/run_one.sh
export PLATO75_SCRIPTS=$SN
bash $SN/campaign.sh "$@"
