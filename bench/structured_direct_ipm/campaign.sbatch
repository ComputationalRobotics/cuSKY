#!/bin/bash
#SBATCH -J sdipm-ab
#SBATCH -p gpu_h200,seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=400G
#SBATCH -t 1-00:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/logs/runs-%j.out
# The structured Direct-IPM A/B campaign: bench/structured_direct_ipm/run_queue.sh over $ST_QUEUE (configuration
# campaign.conf). The scripts are copied at the start and run from the copy (edits during the campaign do not reach it).
set -u
R=$HOME/cuSKY; B=$R/bench/structured_direct_ipm
RUNS=${ST_RUNS:-$R/results/structured_direct_ipm/runs}
S=$RUNS/env/$SLURM_JOB_ID/scripts; mkdir -p $S; cp $B/run_queue.sh $B/run_one.sh $B/campaign.conf $S/
export ST_SCRIPTS=$S ST_CONF=$S/campaign.conf ST_RUNS=$RUNS ST_SOLROOT=${ST_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/structured_direct_ipm_solutions}
bash $S/run_queue.sh ${ST_QUEUE:?queue file}
