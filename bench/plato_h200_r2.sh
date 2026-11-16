#!/bin/bash
# PLATO campaign, round 2 (2026-11-13), on one H200 node, 12 cores pinned to the GPU's NUMA node, one instance at a time,
# all 73 runnable instances. Phase A: BRISK's reference again (the same node as the candidate: round 1's node may differ).
# Phase B (once GO_B=1 in the configuration, i.e. after the A100 checks of the build): the round-2 candidate. Then the
# repeats of the short instances (medians) and the policy option on the instances with a matrix-free attempt.
# Logs: results/plato_h200_r2/<variant>/r<k>/<name>.*; configuration: bench/plato_h200_r2.conf (re-read per phase).
set -u
R=$HOME/cuSKY; O=$R/results/plato_h200_r2; CONF=$R/bench/plato_h200_r2.conf
mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
echo "plato_h200_r2: start $(date -Is) on $(hostname), GPU $(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader)"
{ date -Is; hostname; nvidia-smi; nvidia-smi topo -m; lscpu | grep -E "Model name|NUMA"; free -g; } > $O/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $O/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $O/unit.txt || { echo "plato_h200_r2: unit tests failed on this GPU (faulty device?): stopping"; tail -5 $O/unit.txt; exit 3; }
{ echo "--- run 1"; $R/bin/init_bench 3; echo "--- run 2"; $R/bin/init_bench 1; } > $O/init_bench.txt 2>&1
$R/bin/gemm_bench > $O/gemm_bench.txt 2>&1
CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>> $O/env.txt); export CORES; echo "cores $CORES" >> $O/env.txt
CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
ORDER=$(for f in $CAMP/*.log; do n=$(basename $f .log); t=$(grep -m1 -o '^time: total [0-9.]*' $f | awk '{print $3}'); echo "${t:-0} $n"; done | sort -rn | awk '{print $2}')
ctime() { grep -m1 -o '^time: total [0-9.]*' $CAMP/$1.log | awk '{print $3}'; }
runv() {   # $1 variant spec, $2 instance, $3 repeat
  local vn tv venv vflags; IFS='|' read -r vn tv venv vflags <<< "$1"
  local tag=${!tv}; local bin=$R/bin/cusky-$tag; [ $tv = REFTAG ] && bin=$R/bin/brisk-ref-$tag
  [ -s $O/$vn/r$3/$2.log ] && grep -q -E '^ *Time:' $O/$vn/r$3/$2.log && return
  mkdir -p $O/$vn/r$3; echo "$bin" > $O/$vn/r$3/BINARY_$2
  env $venv SOL=$([ $3 = 1 ] && echo 1 || echo 0) SOLDIR=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_r2/$vn NT=12 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one_sol.sh $bin $2 $O/$vn/r$3 $vflags
}
tline() { local out=""; for vn in "$@"; do out="$out $vn $(grep -m1 -o '^time: total [0-9.]*s' $O/$vn/r1/$name.log 2>/dev/null)  "; done; echo "$out"; }
# phase A: the reference
echo "phase A: $VARIANT_A"
for name in $ORDER; do runv "$VARIANT_A" $name 1; echo "$(date +%T) A $name:$(tline ref)"; done
# phase B: the candidate, once released
source $CONF
for i in $(seq 1 ${GO_B_WAIT_MIN:-180}); do [ "${GO_B:-0}" = 1 ] && break; sleep 60; source $CONF; done
VB=""; if [ "${GO_B:-0}" = 1 ]; then VB="$VARIANTS_B"; while IFS= read -r v; do echo "phase B variant: $v"; done <<< "$VB"; echo "(TAG=$TAG)"
  for name in $ORDER; do
    while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name 1; done <<< "$VB"
    echo "$(date +%T) B $name:$(tline ref best2 best2s)"
  done
else echo "plato_h200_r2: GO_B not set: phase B skipped"; fi
# repeats of the short instances (medians), every variant that ran
ALLV="$VARIANT_A"; [ -n "$VB" ] && ALLV="$ALLV
$VB"
for k in 2 3; do for name in $ORDER; do
  t=$(ctime $name); awk -v t=${t:-0} -v c=${REPEAT_BELOW_S:-100} 'BEGIN{exit !(t < c)}' || continue
  while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name $k; done <<< "$ALLV"
done; echo "$(date +%T) repeats r$k done"; done
if [ -n "$VB" ]; then for name in $POLICY_LIST; do runv "$POLICY" $name 1; echo "$(date +%T) policy $name: $(grep -m1 -o '^time: total [0-9.]*s' $O/best2_mfg/r1/$name.log)"; done; fi
echo "plato_h200_r2: done $(date -Is)"
