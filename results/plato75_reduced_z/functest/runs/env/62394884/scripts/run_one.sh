#!/bin/bash
# 2026-11-20 (the reduced-problem check, build d9): bench/plato75_direct/run_one.sh with one addition: a verification run
# also sets CUSKY_ZREDUCED=<dir>/<name>.red (tools/apply_zreduced_hooks.py: the problem the interior-point method solved,
# after facial reduction, and the returned point on it with the method's own Z). Everything else is unchanged.
# One timed run of one cuSKY configuration on one instance (the Direct-IPM experiment; bench/plato75_direct/campaign.sh
# calls it; the configurations are in campaign.conf). As the historical runner bench/plato75/run_one.sh for cuSKY:
# pinned to $CORES, $NT threads, the solver's own limit $SOLVER_LIMIT_S and the outer limit $WALL_LIMIT_S (SIGINT, then
# SIGKILL 300 s later), /usr/bin/time -v (peak RSS), the GPU's used memory sampled every 100 ms by nvidia-smi (whole
# device: the job owns it), wall-clock time. Only cuSKY runs here (the cuLoRADS results are reused).
# usage: run_one.sh <config line> <instance> <input file> <out dir> <solution dir or "-">
#   with a solution dir (verification run): X, y (-x, -y), the native Z with its metadata (CUSKY_ZNATIVE=<dir>/<name>.Zn)
#   and the reconstructed Z = C - A'y as a diagnostic (-z, <name>.Zr) are written there; timed runs write nothing.
# writes <out>/<instance>.{log,err,meta,time_v,gpumem}; never deletes anything.
set -u
SPEC=$1; NAME=$2; F=$3; OUT=$4; SOLD=$5
IFS='|' read -r CN SOLVER TOLDESC VENV VFLAGS <<< "$SPEC"
[ "$SOLVER" = cusky ] || { echo "run_one: only cuSKY runs in this experiment ($SOLVER)"; exit 2; }
mkdir -p $OUT
R=$HOME/cuSKY
GPUQ="nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits"
base=$($GPUQ 2>/dev/null | head -1)
$GPUQ -lms 100 > $OUT/$NAME.gpumem 2>/dev/null &
SPID=$!
l0=$(cut -d' ' -f1 /proc/loadavg); t0=$(date +%s.%N)
BIN=$R/bin/cusky-$CUSKY_TAG
SOLF=""; ZENV=""; [ "$SOLD" != "-" ] && { mkdir -p $SOLD; SOLF="-x $SOLD/$NAME.X -y $SOLD/$NAME.y -z $SOLD/$NAME.Zr"; ZENV="CUSKY_ZNATIVE=$SOLD/$NAME.Zn CUSKY_ZREDUCED=$SOLD/$NAME.red"; }
CMD="env $VENV $ZENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $SOLF"
/usr/bin/time -v -o $OUT/$NAME.time_v timeout --foreground --signal=INT --kill-after=300 --preserve-status $WALL_LIMIT_S \
  env $VENV $ZENV OMP_NUM_THREADS=$NT OPENBLAS_NUM_THREADS=1 CUSKY_VERBOSE=1 taskset -c $CORES $BIN $F -threads $NT -v -timelimit $SOLVER_LIMIT_S $VFLAGS $SOLF \
  > $OUT/$NAME.log 2> $OUT/$NAME.err < /dev/null
rc=$?
t1=$(date +%s.%N); l1=$(cut -d' ' -f1 /proc/loadavg)
kill $SPID 2>/dev/null; wait $SPID 2>/dev/null
peak=$(sort -n $OUT/$NAME.gpumem 2>/dev/null | tail -1)
{
  echo "config $CN solver $SOLVER tolerance [$TOLDESC] instance $NAME input $F"
  echo "node $(hostname) job ${SLURM_JOB_ID:-?} gpu $(nvidia-smi --query-gpu=uuid --format=csv,noheader 2>/dev/null | head -1) cores $CORES"
  echo "command $CMD"
  echo "start $t0 end $t1 wall $(awk -v a=$t1 -v b=$t0 'BEGIN{printf "%.3f", a-b}') exit $rc loadavg_before $l0 loadavg_after $l1 gpumem_base_mib ${base:-?} gpumem_peak_mib ${peak:-?} leftover_killed 0"
} > $OUT/$NAME.meta
exit 0
