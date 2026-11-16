#!/bin/bash
#SBATCH -J cusky-validate
#SBATCH -p gpu_h200
#SBATCH --gres=gpu:1
#SBATCH -c 16
#SBATCH --mem=64G
#SBATCH -t 01:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/validate_clone/validate-%j.out
# Validates the repository as a user would get it: a fresh clone, tools/prepare_sources.sh, build.sh, the GPU
# backend's unit tests, then four PLATO instances solved with the 75-instance campaign's S8 configuration (the same
# environment and flags as bench/plato75/run_one.sh), each log compared with the campaign's own S8 log of that
# instance by bench/compare_logs.py (times and host facts removed). cuSKY is deterministic, so a faithful build on
# the same kind of node gives identical logs.
# usage: sbatch bench/validate_clone.sbatch [repository: a path or URL, default ~/cuSKY]
set -euo pipefail
SRC=${1:-$HOME/cuSKY}
REF=$HOME/cuSKY/results/plato75/runs/S8/r1                       # the campaign's logs
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_validate/${SLURM_JOB_ID:-local}
mkdir -p $W && cd $W
echo "validate: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}; clone of $SRC into $W"
nvidia-smi -L
git clone -q "$SRC" cuSKY && cd cuSKY
git log -1 --format='commit %H (%s)'
git status --porcelain | head -5
bash tools/prepare_sources.sh
BUILD_TAG=clone bash build.sh all 2>&1 | tail -3
fail=0
echo "--- unit tests"
bin/test_backend unit > $W/unit.txt 2>&1 && ut=0 || { ut=$?; fail=1; }
tail -4 $W/unit.txt; echo "unit tests: exit $ut"
source bench/plato75/campaign.conf                                   # CAND_ENV, as the campaign used it
CORES=$(python3 -I bench/pick_cores.py 12 0)
echo "--- solves (CAND_ENV: $CAND_ENV; cores $CORES)"
for n in NH3_1-A1_STO-6GN10r16g1T2_5 G48_mb theta12 hamming_9_5_6; do
    in=$CANON/$n.dat-s; [ -e "$in" ] || in=$CANON/$n.mat                 # (no ls | head: pipefail would stop the script)
    env $CAND_ENV OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES \
        bin/cusky "$in" -threads 12 -v -timelimit 3600 -mixed 0 > $W/$n.log 2>&1 || true
    r=$(python3 -I bench/compare_logs.py $W/$n.log $REF/$n.log | head -3)
    echo "$n: $(grep -m1 -E '^(Status|  Status|status)' $W/$n.log | tr -s ' ' || true) | compare with the campaign's S8 log: $r"
    case "$r" in identical*) ;; *) fail=1;; esac
done
echo "validate: $([ $fail = 0 ] && echo PASSED || echo DIFFERENCES) $(date -Is)"
