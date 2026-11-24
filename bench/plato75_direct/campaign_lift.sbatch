#!/bin/bash
#SBATCH -J plato75L
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=240G
#SBATCH -t 0-12:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_psd_lifted/logs/campaign-%j.out
# One H200 job of the PSD-lifted native-Z rerun (2026-11-18): bench/plato75_direct/campaign.sh, unchanged, with
# campaign_lift.conf (the four configurations of the Direct-IPM experiment, the build with the lift) on the 20
# facial-reduction instances (queue_fr20.txt: timed runs, repeats below 60 s, the verification run with the native Z),
# then diamond_patch at Direct-S6 (campaign_lift_dp.conf, queue_dp.txt). Runs in results/plato75_direct_ipm_psd_lifted/runs,
# solutions on netscratch (plato75_direct_psd_lifted_solutions). Jobs share the queues (claims). The job runs its own
# copies of the scripts (<runs>/env/<job>/scripts/).
set -u
B=$HOME/cuSKY/bench/plato75_direct
O=$HOME/cuSKY/results/plato75_direct_ipm_psd_lifted/runs
SN=$O/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/campaign.sh $B/run_one.sh $B/campaign_lift.conf $B/campaign_lift_dp.conf $B/queue_fr20.txt $B/queue_dp.txt $SN/ && sha256sum $SN/*
export PLATO75D_SCRIPTS=$SN PLATO75D_RUNS=$O PLATO75D_SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_solutions \
       PLATO75D_JOBNAME=plato75L PLATO75D_SINCE=2026-11-18
PLATO75D_CONF=$SN/campaign_lift.conf PLATO75D_QUEUE=$SN/queue_fr20.txt bash $SN/campaign.sh "$@"
PLATO75D_CONF=$SN/campaign_lift_dp.conf PLATO75D_QUEUE=$SN/queue_dp.txt bash $SN/campaign.sh
