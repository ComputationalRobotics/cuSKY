#!/bin/bash
# Runs one Mittelmann sparse-SDP instance with one binary, as the CPU campaign of 2026-11-11 did:
#   <bin> <file> -threads $NT -v -timelimit $CAP [extra flags], OMP_NUM_THREADS=$NT, OPENBLAS_NUM_THREADS=1.
# usage: run_one.sh <binary> <instance name> <out dir> [extra BRISK flags ...]
# env:   NT (12), CAP (1800 s), CORES (taskset list, optional), SOL=1 (write X, y, Z for the independent check,
#        into SOLDIR if set, else the out dir),
#        CUSKY_* (passed through to the cuSKY binary)
# writes <out>/<name>.{log,err,meta,time_v} (+ .X .y .Z with SOL=1); never deletes anything.
set -u
BIN=$1; NAME=$2; OUT=$3; shift 3
DATA=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
# the input the 12-core CPU campaign used (its log names it: the SeDuMi .mat for hamming_9_5_6 and torusg3-15, whose
# converted .dat-s files are other problems); otherwise the .dat-s, else the .dat
CAMPLOG=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac/$NAME.log
F=""; [ -f $CAMPLOG ] && F=$(grep -m1 -o -E "/n/netscratch[^: ]*\.(dat-s|dat|mat)" $CAMPLOG | head -1)
[ -n "$F" ] && [ -f "$F" ] || { F=$DATA/$NAME.dat-s; [ -f $F ] || F=$DATA/$NAME.dat; }
[ -f $F ] || { echo "no input for $NAME"; exit 2; }
NT=${NT:-12}; CAP=${CAP:-1800}
mkdir -p $OUT
export OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
unset OMP_PROC_BIND OMP_PLACES GOMP_CPU_AFFINITY BRISK_BLASMT
SOLD=${SOLDIR:-$OUT}; [ "${SOL:-0}" = 1 ] && mkdir -p $SOLD
SOLF=""; [ "${SOL:-0}" = 1 ] && SOLF="-x $SOLD/$NAME.X -y $SOLD/$NAME.y -z $SOLD/$NAME.Z"
PIN=""; [ -n "${CORES:-}" ] && PIN="taskset -c $CORES"
{
  echo "node $(hostname) job ${SLURM_JOB_ID:-?} start $(date -Is) input $F"
  echo "binary $BIN sha256 $(sha256sum $BIN | cut -d' ' -f1)"
  echo "flags [-threads $NT -v -timelimit $CAP $* $SOLF] cores [${CORES:-all of the job}] OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1"
  env | grep -E '^(CUSKY_|BRISK_|CUDA_VISIBLE)' | sort | tr '\n' ' '; echo
  command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv,noheader 2>/dev/null | tr '\n' ';'; echo
} > $OUT/$NAME.meta
/usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $CAP \
  $PIN $BIN $F -threads $NT -v -timelimit $CAP "$@" $SOLF > $OUT/$NAME.log 2> $OUT/$NAME.err
echo "exit $? end $(date -Is)" >> $OUT/$NAME.meta
