#!/bin/bash
# One run of one configuration on one SDP file (bench/structured_direct_ipm; a copy of bench/spot_trajopt/run_one.sh, unchanged in what it measures). Originally:
# bench/random_pop/run_one.sh, unchanged in what it measures, without the native-Z export: for a SeDuMi input cuSKY writes
# that Z in the layout of its internal SDPA form, which the checker does not map back). Originally: one run of one
# configuration on one SDP file of the random-POP benchmark
# call it; the configurations are in campaign.conf). The PLATO campaigns' runner (bench/plato75/run_one.sh for both
# solvers, bench/plato75_direct/run_one.sh for cuSKY's native Z), unchanged in what it measures:
#   pinned to $CORES with $NT threads where the solver takes a count, the solver's own limit $SOLVER_LIMIT_S and the outer
#   limit $WALL_LIMIT_S (SIGINT, then SIGKILL 300 s later), /usr/bin/time -v (peak RSS), the GPU's used memory sampled
#   every 100 ms by nvidia-smi (whole device: the job owns it), wall-clock time.
# cuSKY runs in this shell's environment. With a solution dir (its verification run) it writes X, y (-x, -y), the
#   reconstructed Z = C - A'y (-z, <name>.Zr) and the native Z with its metadata (CUSKY_ZNATIVE=<dir>/<name>.Zn); timed
#   runs write nothing.
# cuLoRADS 1.1.0 runs in the Ubuntu 22.04 container (its executable needs glibc >= 2.34; the host has 2.28), --nv, a
#   clean environment; its "inner" wall time is measured inside the container (the cuLoRADS process alone). It writes
#   <stem>.out.mat into the solution dir in every run (each run is checked on its own: it is not deterministic).
# usage: run_one.sh <config line> <name> <input file> <out dir> <solution dir or "-"> [extra solver flags]
# writes <out>/<name>.{log,err,meta,time_v,gpumem[,inner]}; never deletes anything.
set -u
SPEC=$1; NAME=$2; F=$3; OUT=$4; SOLD=$5; EXTRA=${6:-}
IFS='|' read -r CN SOLVER TOLDESC VENV VFLAGS <<< "$SPEC"
mkdir -p $OUT
R=$HOME/cuSKY
GPUQ="nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits"
base=$($GPUQ 2>/dev/null | head -1)
$GPUQ -lms 100 > $OUT/$NAME.gpumem 2>/dev/null &
SPID=$!
l0=$(cut -d' ' -f1 /proc/loadavg); t0=$(date +%s.%N)
if [ "$SOLVER" = cusky ]; then
  BIN=$R/bin/cusky-$CUSKY_TAG
  SOLF=""; ZENV=""
  [ "$SOLD" != "-" ] && { mkdir -p $SOLD; SOLF="-x $SOLD/$NAME.X -y $SOLD/$NAME.y -z $SOLD/$NAME.Zr"; ZENV=""; }
  CMD="env $VENV $ZENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $EXTRA $SOLF"
  /usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $WALL_LIMIT_S \
    env $VENV $ZENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $EXTRA $SOLF \
    > $OUT/$NAME.log 2> $OUT/$NAME.err < /dev/null
  rc=$?
else
  [ "$SOLD" = "-" ] && SOLD=$OUT/sol
  mkdir -p $SOLD
  CACHE=${CULORADS_CACHE:-/tmp/culorads-cache-${SLURM_JOB_ID:-x}}; mkdir -p $CACHE
  CMD="singularity exec --nv --cleanenv -B /n/netscratch,/n/home00 --env CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0} --env CULORADS_CACHE_DIR=$CACHE $CULORADS_SIF $CULORADS_PKG/bin/cuLoRADS --filePath $F --outputPath $SOLD --timeSecLimit $SOLVER_LIMIT_S $VFLAGS $EXTRA"
  /usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $WALL_LIMIT_S \
    taskset -c $CORES singularity exec --nv --cleanenv -B /n/netscratch,/n/home00 \
      --env CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0} --env CULORADS_CACHE_DIR=$CACHE \
      $CULORADS_SIF bash -c 't0=$(date +%s.%N); "$0" "$@"; rc=$?; echo "$t0 $(date +%s.%N) $rc" > '$OUT/$NAME.inner'; exit $rc' \
      $CULORADS_PKG/bin/cuLoRADS --filePath $F --outputPath $SOLD --timeSecLimit $SOLVER_LIMIT_S $VFLAGS $EXTRA \
    > $OUT/$NAME.log 2> $OUT/$NAME.err < /dev/null
  rc=$?
fi
t1=$(date +%s.%N); l1=$(cut -d' ' -f1 /proc/loadavg)
# safety net (as historically): `timeout --foreground` signals only its child (for cuLoRADS the container's starter); a
# solver process of THIS job (its cgroup names job_<id>) that outlived the run is killed, so the next run has the GPU
left=0
if [ "$SOLVER" != cusky ] && [ -n "${SLURM_JOB_ID:-}" ]; then
  for p in $(pgrep -u $(id -u) -f 'cuLoRADS.bin' 2>/dev/null); do
    grep -q "job_${SLURM_JOB_ID}[/:]" /proc/$p/cgroup 2>/dev/null || grep -q "job_${SLURM_JOB_ID}$" /proc/$p/cgroup 2>/dev/null || continue
    kill -9 $p 2>/dev/null && left=$((left + 1))
  done
  [ $left -gt 0 ] && sleep 2
fi
kill $SPID 2>/dev/null; wait $SPID 2>/dev/null
peak=$(sort -n $OUT/$NAME.gpumem 2>/dev/null | tail -1)
{
  echo "config $CN solver $SOLVER tolerance [$TOLDESC] instance $NAME input $F"
  echo "node $(hostname) job ${SLURM_JOB_ID:-?} gpu $(nvidia-smi --query-gpu=uuid --format=csv,noheader 2>/dev/null | head -1) cores $CORES"
  echo "command $CMD"
  echo "start $t0 end $t1 wall $(awk -v a=$t1 -v b=$t0 'BEGIN{printf "%.3f", a-b}') exit $rc loadavg_before $l0 loadavg_after $l1 gpumem_base_mib ${base:-?} gpumem_peak_mib ${peak:-?} leftover_killed $left"
} > $OUT/$NAME.meta
exit 0
