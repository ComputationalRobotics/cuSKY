#!/bin/bash
#SBATCH -J spot-horizons
#SBATCH -p gpu_h200,seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=400G
#SBATCH -t 0-12:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/spot_horizons/logs/runs-%j.out
# The MIST-paper horizon experiments (bench/spot_horizons): bench/spot_trajopt/run_queue.sh (unchanged) over $ST_QUEUE,
# configuration bench/spot_trajopt/campaign.conf (cuSKY d9 Direct-default). Scripts copied at the start and run from the copy.
set -u
R=$HOME/cuSKY; B=$R/bench/spot_trajopt
S=$R/results/spot_horizons/runs/env/$SLURM_JOB_ID/scripts; mkdir -p $S; cp $B/run_queue.sh $B/run_one.sh $B/campaign.conf $S/
export ST_SCRIPTS=$S ST_CONF=$S/campaign.conf ST_RUNS=$R/results/spot_horizons/runs ST_SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_solutions
bash $S/run_queue.sh ${ST_QUEUE:-$R/bench/spot_horizons/queue_push.txt}
