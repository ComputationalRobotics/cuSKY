#!/bin/bash
#SBATCH -J randpop
#SBATCH -p seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 2-00:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/random_pop/logs/campaign-%j.out
# One job of the random-POP benchmark = one H200 (bench/random_pop/campaign.sh claims groups from the shared queues).
# Partition seas_gpu, H200 nodes only (gres nvidia_h200; the partition also has A100s): all runs of this benchmark on one
# node type (H200 + AMD EPYC Genoa host); the PLATO campaigns used gpu_h200 (H200 + Xeon 8480CL), busy on 2026-11-19.
# As the PLATO campaigns: 16 cores and 240 GB per H200 (one quarter of a node), GPU 0 of holygpu8a12204 excluded (faulty).
# usage: RP_QUEUES="<queue files>" sbatch campaign.sbatch [max groups]. The job runs its own copies of campaign.sh,
# run_one.sh and campaign.conf (in <runs>/env/<job>/scripts/): a script replaced while a job on another node reads it
# leaves that job's bash with a stale NFS handle (2026-11-15).
set -u
B=$HOME/cuSKY/bench/random_pop
O=${RP_RUNS:-$HOME/cuSKY/results/random_pop/runs}
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/campaign.sh $B/run_one.sh ${RP_CONF:-$B/campaign.conf} $SN/ && sha256sum $SN/*
export RP_SCRIPTS=$SN RP_CONF=$SN/$(basename ${RP_CONF:-campaign.conf})
bash $SN/campaign.sh "$@"
