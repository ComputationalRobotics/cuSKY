#!/bin/bash
#SBATCH -J plato75R-functest
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 7
#SBATCH --mem=64G
#SBATCH -t 0-01:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_reduced_z/logs/functest-%j.out
# The reduced-problem check (2026-11-20): the functional test of build d9's export (CUSKY_ZREDUCED) on nine small
# facial-reduction cells that cover every presolve combination of the 20 instances (symmetry, sign symmetry, free
# elimination, trace-bound row, dual form, pure facial reduction, the solve's second point). On whatever GPU the test
# partition gives (not an H200): the comparison with the d8 references is informative only; the result is whether
# the export is complete and consistent (bench/plato75_reduced/validate_reduced.py), not a benchmark number.
set -u
B=$HOME/cuSKY/bench/plato75_reduced; RES=$HOME/cuSKY/results/plato75_reduced_z/functest
export VR_QUEUE=$B/queue_functest.txt VR_RUNS=$RES/runs VR_CONF=$B/campaign_functest.conf
export VR_SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_reduced_functest
export VR_REF_SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_final
export VR_REF_RUNS=$HOME/cuSKY/results/plato75_direct_ipm_psd_lifted/verify_final
SN=$VR_RUNS/env/${SLURM_JOB_ID:-local}/scripts
mkdir -p $SN && cp -p $B/verify_runs.sh $B/run_one.sh $B/check_reduced.sh $VR_CONF $VR_QUEUE $SN/ && sha256sum $SN/*
export VR_SCRIPTS=$SN
bash $SN/verify_runs.sh
CR_ORIG=1 CR_PAR=8 bash $SN/check_reduced.sh $VR_QUEUE $VR_SOLROOT $RES/checks
