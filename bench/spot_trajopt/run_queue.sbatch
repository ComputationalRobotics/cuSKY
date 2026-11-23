#!/bin/bash
#SBATCH -J spot-trajopt
#SBATCH -p gpu_h200,seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=400G
#SBATCH -t 0-16:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/spot_trajopt/logs/runs-%j.out
# The SPOT trajectory-optimization runs: run_queue.sh over $ST_QUEUE (several jobs share it). The scripts are copied at the
# start (NFS stale-handle pitfall of the PLATO campaign) and run from the copy.
set -u
R=$HOME/cuSKY; B=$R/bench/spot_trajopt
S=$R/results/spot_trajopt/runs/env/$SLURM_JOB_ID/scripts; mkdir -p $S; cp $B/run_queue.sh $B/run_one.sh $B/campaign.conf $S/
export ST_SCRIPTS=$S ST_CONF=${ST_CONF:-$S/campaign.conf}
bash $S/run_queue.sh ${ST_QUEUE:-$B/queue_main.txt}
