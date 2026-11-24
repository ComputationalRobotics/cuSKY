#!/bin/bash
#SBATCH -J sdipm-validate
#SBATCH -p gpu_h200,seas_gpu
#SBATCH --gres=gpu:nvidia_h200:1
#SBATCH -c 16
#SBATCH --mem=400G
#SBATCH -t 0-02:00:00
#SBATCH --exclude=holygpu8a12204
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/logs/validate-clone-%j.out
# The branch as a reviewer gets it (2026-11-23): a fresh clone of <ref> -> tools/prepare_sources.sh -> build.sh (tag
# clone) -> the GPU backend's unit tests, the structured path's unit tests (tools/test_spgpu.c) and the checker's three
# test files -> solves with the campaign's configuration, each log compared with the campaign's own log of that cell
# (bench/compare_logs.py, times removed): the path off (A) on three PLATO instances and PushT N=5, the path on (B) on
# PushT N=10 and PushBox N=20. The clone's binary must reproduce the campaign's (deterministic on the same kind of node).
# usage: sbatch validate_clone.sbatch [repository, default ~/cuSKY] [ref, default feat/structured-direct-ipm]
set -euo pipefail
SRC=${1:-$HOME/cuSKY}; REF_BR=${2:-feat/structured-direct-ipm}
R=$HOME/cuSKY; RUNS=$R/results/structured_direct_ipm/runs
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical; SD=/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_sdp
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_validate/${SLURM_JOB_ID:-local}
mkdir -p $W && cd $W
echo "validate: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}; clone of $SRC ($REF_BR) into $W"; nvidia-smi -L
git clone -q --branch "$REF_BR" "$SRC" cuSKY && cd cuSKY
git log -1 --format='commit %H (%s)'; echo "uncommitted paths in the clone: $(git status --porcelain | wc -l)"
bash tools/prepare_sources.sh
BUILD_TAG=clone bash build.sh all 2>&1 | tail -2
bash bench/structured_direct_ipm/build_test_spgpu.sh clone 2>&1 | tail -1
echo "the clone's cusky-clone: $(sha256sum bin/cusky-clone | cut -c1-16); the campaign's d11: $(sha256sum $R/bin/cusky-d11 | cut -c1-16) (a different build directory and time: the binaries may differ in bytes, the logs must not)"
fail=0
echo "--- unit tests"
bin/test_backend unit > $W/unit.txt 2>&1 && echo "backend: $(tail -1 $W/unit.txt)" || { echo "backend unit tests FAILED"; fail=1; }
CUSKY_SPGPU_MINFLOPS=0 CUSKY_SPGPU_MINSN=0 OMP_NUM_THREADS=4 bin/test_spgpu-clone > $W/test_spgpu.txt 2>&1 && echo "structured: $(grep 'test_spgpu:' $W/test_spgpu.txt)" || { echo "structured unit tests FAILED: $(grep 'test_spgpu:' $W/test_spgpu.txt)"; fail=1; }
for t in test_dimacs_check.py test_dimacs_check_exact.py test_dimacs_check_more.py; do
  $HOME/cusky-bench-env/bin/python3 -I tools/$t > $W/$t.txt 2>&1 && echo "$t: $(tail -1 $W/$t.txt)" || { echo "$t FAILED"; fail=1; }
done
source bench/structured_direct_ipm/campaign.conf
CORES=$(python3 -I bench/pick_cores.py 12 0)
echo "--- solves (cores $CORES)"
for spec in "A_S8|theta12|$CANON/theta12.dat-s" "A_S6|G48_mb|$CANON/G48_mb.dat-s" "A_S4|broyden25|$CANON/broyden25.dat-s" "A_S8|PushT_N005|$SD/PushT/PushT_N005.mat" \
            "B_S8|PushT_N010|$SD/PushT/PushT_N010.mat" "B_S8|PushBox_N020|$SD/PushBox/PushBox_N020.mat"; do
  IFS='|' read -r cn n in <<< "$spec"
  line=$(printf '%s\n' "$CONFIGS" | grep "^$cn|"); IFS='|' read -r _ _ _ VENV VFLAGS <<< "$line"
  env $VENV OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES bin/cusky-clone "$in" -threads 12 -v -timelimit 3600 $VFLAGS > $W/$cn.$n.log 2>&1 || true
  r=$(python3 -I bench/compare_logs.py $W/$cn.$n.log $RUNS/$cn/$n.log | head -3)
  echo "$cn $n: $(grep -m1 -E '^ *Status' $W/$cn.$n.log | tr -s ' ' || true) | against the campaign's log: $r"
  case "$r" in identical*) ;; *) fail=1;; esac
done
echo "validate: $([ $fail = 0 ] && echo PASSED || echo DIFFERENCES) $(date -Is)"
