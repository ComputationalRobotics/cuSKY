#!/bin/bash
# One timed run of one configuration on one instance (bench/plato75/campaign.sh calls it; the configurations are in
# campaign.conf). Both solvers: pinned to the same $CORES, $NT threads where the solver takes a count, the solver's own
# time limit $SOLVER_LIMIT_S and the outer limit $WALL_LIMIT_S (SIGINT, then SIGKILL 300 s later), /usr/bin/time -v
# (peak RSS), the GPU's used memory sampled every 100 ms by nvidia-smi (whole device: the job owns it), wall-clock time.
# cuSKY runs inside this shell's environment; cuLoRADS 1.1.0 runs in an Ubuntu 22.04 container (its executable needs
# glibc >= 2.34; the host has 2.28), --nv, a clean environment; its "inner" wall time is measured inside the container
# (the cuLoRADS process alone), the outer one includes the container's start.
# usage: run_one.sh <config line> <instance> <input file> <out dir> <solution dir or "-">
#   with a solution dir, cuSKY writes X and y there (-x, -y: verification runs) and cuLoRADS writes <stem>.out.mat
#   (cuLoRADS always writes it: its runs are checked one by one).
# writes <out>/<instance>.{log,err,meta,time_v,gpumem,inner}; never deletes anything.
set -u
SPEC=$1; NAME=$2; F=$3; OUT=$4; SOLD=$5
IFS='|' read -r CN SOLVER TOLDESC VENV VFLAGS <<< "$SPEC"
mkdir -p $OUT
R=$HOME/cuSKY
GPUQ="nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits"
base=$($GPUQ 2>/dev/null | head -1)
$GPUQ -lms 100 > $OUT/$NAME.gpumem 2>/dev/null &
SPID=$!
l0=$(cut -d' ' -f1 /proc/loadavg); t0=$(date +%s.%N)
if [ "$SOLVER" = cusky ]; then
  BIN=${PLATO75_CUSKY_BIN:-$R/bin/cusky-$CUSKY_TAG}
  SOLF=""; [ "$SOLD" != "-" ] && { mkdir -p $SOLD; SOLF="-x $SOLD/$NAME.X -y $SOLD/$NAME.y"; }
  CMD="env $VENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $SOLF"
  /usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $WALL_LIMIT_S \
    env $VENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $SOLF \
    > $OUT/$NAME.log 2> $OUT/$NAME.err < /dev/null
  rc=$?
else
  [ "$SOLD" = "-" ] && SOLD=$OUT/sol
  mkdir -p $SOLD
  CACHE=${CULORADS_CACHE:-/tmp/culorads-cache-${SLURM_JOB_ID:-x}}; mkdir -p $CACHE
  CMD="singularity exec --nv --cleanenv -B /n/netscratch,/n/home00 --env CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0} --env CULORADS_CACHE_DIR=$CACHE ${PLATO75_CONTAINER_THREADS:-} $CULORADS_SIF $CULORADS_PKG/bin/cuLoRADS --filePath $F --outputPath $SOLD --timeSecLimit $SOLVER_LIMIT_S $VFLAGS"
  /usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $WALL_LIMIT_S \
    taskset -c $CORES singularity exec --nv --cleanenv -B /n/netscratch,/n/home00 \
      --env CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0} --env CULORADS_CACHE_DIR=$CACHE ${PLATO75_CONTAINER_THREADS:-} \
      $CULORADS_SIF bash -c 't0=$(date +%s.%N); "$0" "$@"; rc=$?; echo "$t0 $(date +%s.%N) $rc" > '$OUT/$NAME.inner'; exit $rc' \
      $CULORADS_PKG/bin/cuLoRADS --filePath $F --outputPath $SOLD --timeSecLimit $SOLVER_LIMIT_S $VFLAGS \
    > $OUT/$NAME.log 2> $OUT/$NAME.err < /dev/null
  rc=$?
fi
t1=$(date +%s.%N); l1=$(cut -d' ' -f1 /proc/loadavg)
# safety net: `timeout --foreground` signals only its child (for cuLoRADS the container's starter); a solver process of
# THIS job (its cgroup names job_<id>) that outlived the run is killed, so that the next run has the GPU to itself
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
