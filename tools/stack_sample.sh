#!/bin/bash
# Poor man's profiler: every SEC seconds, the stacks of every thread of process PID (gdb, batch), N times.
# usage: stack_sample.sh <pid> <samples> <seconds between> <out file>
PID=$1; N=$2; SEC=$3; OUT=$4
for i in $(seq 1 $N); do
  kill -0 $PID 2>/dev/null || break
  echo "=== sample $i $(date +%s.%N)" >> $OUT
  timeout 20 gdb -p $PID -batch -nx -ex "set pagination off" -ex "thread apply all bt 25" 2>/dev/null | grep -E "^Thread|^#" >> $OUT
  sleep $SEC
done
