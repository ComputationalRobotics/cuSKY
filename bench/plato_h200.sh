#!/bin/bash
# The PLATO campaign on one H200 node, 12 cores pinned to the GPU's NUMA node, every runnable instance (73), one at a
# time. Phase A: BRISK's reference and cuSKY's stage-2 default, interleaved per instance. Phase B (once GO_BEST=1 in
# the configuration): the candidate configuration. Then the repeats of the short instances (every variant that ran)
# and the policy experiment. Logs: results/plato_h200/<variant>/r<k>/<name>.*. The longest instances first.
# Run as the batch script's step (bench/plato_h200.sbatch); configuration: bench/plato_h200.conf (re-read per phase).
set -u
R=$HOME/cuSKY; O=$R/results/plato_h200; CONF=$R/bench/plato_h200.conf
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
for i in $(seq 1 ${GO_WAIT_MIN:-60}); do [ "${GO:-0}" = 1 ] && break; sleep 60; source $CONF; done
[ "${GO:-0}" = 1 ] || { echo "plato_h200: GO not set within ${GO_WAIT_MIN} min: releasing the GPU"; exit 2; }
echo "plato_h200: start $(date -Is) on $(hostname), GPU $(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader)"
{ date -Is; hostname; nvidia-smi; nvidia-smi topo -m; lscpu | grep -E "Model name|NUMA"; free -g; } > $O/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $O/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $O/unit.txt || { echo "plato_h200: unit tests failed on this GPU (faulty device?): stopping"; tail -5 $O/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>> $O/env.txt); export CORES; echo "cores $CORES" >> $O/env.txt
CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
ORDER=$(for f in $CAMP/*.log; do n=$(basename $f .log); t=$(grep -m1 -o '^time: total [0-9.]*' $f | awk '{print $3}'); echo "${t:-0} $n"; done | sort -rn | awk '{print $2}')
ctime() { grep -m1 -o '^time: total [0-9.]*' $CAMP/$1.log | awk '{print $3}'; }
runv() {   # $1 variant spec, $2 instance, $3 repeat
  local vn tv venv vflags; IFS='|' read -r vn tv venv vflags <<< "$1"
  local tag=${!tv}; local bin=$R/bin/cusky-$tag; [ $tv = REFTAG ] && bin=$R/bin/brisk-ref-$tag
  [ -s $O/$vn/r$3/$2.log ] && grep -q -E '^ *Time:' $O/$vn/r$3/$2.log && return
  mkdir -p $O/$vn/r$3; echo "$bin" > $O/$vn/r$3/BINARY_$2
  env $venv SOL=$([ $3 = 1 ] && echo 1 || echo 0) SOLDIR=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol/$vn NT=12 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one_sol.sh $bin $2 $O/$vn/r$3 $vflags
}
tline() { local out=""; for vn in "$@"; do out="$out $vn $(grep -m1 -o '^time: total [0-9.]*s' $O/$vn/r1/$name.log 2>/dev/null)  "; done; echo "$out"; }
# phase A
while IFS= read -r v; do echo "phase A variant: $v"; done <<< "$VARIANTS_A"
for name in $ORDER; do
  while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name 1; done <<< "$VARIANTS_A"
  echo "$(date +%T) A $name:$(tline ref s2)"
done
# phase B
source $CONF
for i in $(seq 1 ${GO_BEST_WAIT_MIN:-120}); do [ "${GO_BEST:-0}" = 1 ] && break; sleep 60; source $CONF; done
VB=""; if [ "${GO_BEST:-0}" = 1 ]; then VB="$VARIANTS_B"; echo "phase B variant: $VB (TAG=$TAG)";
  for name in $ORDER; do runv "$VB" $name 1; echo "$(date +%T) B $name:$(tline best)"; done
else echo "plato_h200: GO_BEST not set: phase B skipped"; fi
# repeats of the short instances, every variant that ran
ALLV="$VARIANTS_A"; [ -n "$VB" ] && ALLV="$ALLV
$VB"
for k in 2 3; do for name in $ORDER; do
  t=$(ctime $name); awk -v t=${t:-0} -v c=${REPEAT_BELOW_S:-100} 'BEGIN{exit !(t < c)}' || continue
  while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name $k; done <<< "$ALLV"
done; echo "$(date +%T) repeats r$k done"; done
if [ -n "$VB" ]; then for name in $POLICY_LIST; do runv "$POLICY" $name 1; echo "$(date +%T) policy $name: $(grep -m1 -o '^time: total [0-9.]*s' $O/best_mf0/r1/$name.log)"; done; fi
echo "plato_h200: done $(date -Is)"
