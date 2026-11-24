#!/bin/bash
# The decision of the near-limit pilot (bigmem.sh step 1), from the pilot run's files only (no GPU needed):
#   GPU_FITS             the device took the dense Schur complement (cuSKY's "dense Schur complement m = ... allocated"),
#                        no "does not fit on the device" (BRISK's CPU factorization), no direct-only stop, no device error
#                        outside the GPU assembly, the solve reached a status, exit code not 3 (device error) or 17
#   RESOURCE_INFEASIBLE  otherwise
# A device error inside the GPU assembly (cusky_asm.cu's CKI macro prints "cuSKY asm: CUDA error ..." and returns 1;
# solver.c then prints "[cuSKY GPU assembly: block k: no device room for its data]" and assembles M with BRISK's CPU code
# from then on, the factorization staying on the device) is one of cuSKY's designed fallbacks: recorded, not a criterion.
# Correction 2026-11-19: the first version of this rule (inside bigmem.sh, job 62202029) excluded only the words "GPU
# assembly: device failure" and so took the assembly's out-of-memory line for a fatal device error; its output is kept as
# DECISION.first-rule.txt.
# usage: nearlimit_decide.sh <pilot dir> <file stem> <job id>    writes <pilot dir>/DECISION.txt
set -u
P=$1; PILOT=$2; J=${3:-?}
alloc=$(grep -m1 "dense Schur complement m = .* allocated" $P/$PILOT.err)
nofit=$(grep -m1 "does not fit" $P/$PILOT.err $P/$PILOT.log)
asmfb=$(grep -E "cuSKY asm: CUDA error|GPU assembly: device failure|no device room for its data" $P/$PILOT.err $P/$PILOT.log | head -2 | tr '\n' ' ')
deverr=$(grep -i -E "device failure|device error|out of memory|CUDA error|cudaError" $P/$PILOT.err $P/$PILOT.log | grep -v -E "cuSKY asm: CUDA error|GPU assembly: device failure|no device room for its data" | head -1)
dstop=$(grep -m1 "cuSKY direct-only: STOP" $P/$PILOT.log)
status=$(grep -m1 "^status:" $P/$PILOT.log)
peak=$(grep -o 'gpumem_peak_mib [0-9]*' $P/$PILOT.meta | awk '{print $2}'); rc=$(grep -o 'exit [0-9-]*' $P/$PILOT.meta | awk '{print $2}')
summ=$(grep -m1 "peak device memory in use" $P/$PILOT.err)
chol=$(grep -m1 "FP64 Cholesky" $P/$PILOT.err)
if [ -n "$alloc" ] && [ -z "$nofit" ] && [ -z "$deverr" ] && [ -z "$dstop" ] && [ -n "$status" ] && [ "$rc" != 3 ] && [ "$rc" != 17 ]; then
  dec=GPU_FITS; else dec=RESOURCE_INFEASIBLE; fi
{ echo "decision $dec"; echo "file $PILOT m 135750 (8 m^2 = 147.4 GB)"; echo "exit $rc gpumem_peak_mib $peak"; echo "status: ${status:-none}"
  echo "allocated: ${alloc:-none}"; echo "does-not-fit: ${nofit:-none}"; echo "device error (outside the GPU assembly): ${deverr:-none}"
  echo "direct-only stop: ${dstop:-none}"; echo "GPU assembly fallback (designed, not a criterion): ${asmfb:-none}"
  echo "factorizations: ${chol:-none}"; echo "summary: ${summ:-none}"
  echo "pilot job $J; decided by nearlimit_decide.sh on $(hostname) $(date -Is)"; } > $P/DECISION.txt
cat $P/DECISION.txt
