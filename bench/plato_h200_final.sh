#!/bin/bash
# The final PLATO campaign (stage 5, docs/PLAN.md): accuracy-qualified timings at 1e-8 (BRISK's default) and 1e-6
# (-acc low), BRISK's reference against the cuSKY candidate, on one H200 node, 12 cores on the GPU's NUMA node, one run
# at a time, all 73 runnable instances. Lessons of round 2 (results/plato_h200_r2/: the reference's first runs were
# slowed by other jobs on the shared node while the candidate's, an hour later, were not):
#   - the variants run interleaved, instance by instance (ref8, cand8, ref6, cand6), so both see the same conditions;
#   - every instance runs at least twice per variant (three times under REPEAT_BELOW_S in the CPU campaign); medians;
#   - the node's load average is logged with every run (runs.tsv), so a slowed run can be recognized.
# First runs write X, y, Z (netscratch) for the independent check (bench/check_plato_final.sbatch); BRISK's reported
# time does not include the writing. The policy option (CUSKY_MFTRY_GPU, kept apart) runs on the instances with a
# matrix-free first attempt. Configuration: bench/plato_h200_final.conf (re-read before each pass).
# Logs: results/plato_h200_final/<variant>/r<k>/<name>.*
set -u
R=$HOME/cuSKY; O=$R/results/plato_h200_final; CONF=$R/bench/plato_h200_final.conf
SOLROOT=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_final
mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
T0=$(date +%s)
echo "plato_h200_final: start $(date -Is) on $(hostname), GPU $(nvidia-smi --query-gpu=pci.bus_id --format=csv,noheader)"
{ date -Is; hostname; nvidia-smi; nvidia-smi topo -m; lscpu | grep -E "Model name|NUMA"; free -g; cat /proc/loadavg; } > $O/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $O/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $O/unit.txt || { echo "plato_h200_final: unit tests failed on this GPU (faulty device?): stopping"; tail -5 $O/unit.txt; exit 3; }
{ echo "--- run 1"; $R/bin/init_bench 1; } > $O/init_bench.txt 2>&1
CORES=$(python3 -I $R/bench/pick_cores.py 12 0 2>> $O/env.txt); export CORES; echo "cores $CORES" >> $O/env.txt
CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
ORDER=$(for f in $CAMP/*.log; do n=$(basename $f .log); t=$(grep -m1 -o '^time: total [0-9.]*' $f | awk '{print $3}'); echo "${t:-0} $n"; done | sort -rn | awk '{print $2}')
ctime() { grep -m1 -o '^time: total [0-9.]*' $CAMP/$1.log | awk '{print $3}'; }
[ -s $O/runs.tsv ] || printf "date\tvariant\trepeat\tinstance\tbrisk_s\twall_s\tloadavg_1m_before\tloadavg_1m_after\n" > $O/runs.tsv
runv() {   # $1 variant spec "name|binary tag variable|environment|extra BRISK flags", $2 instance, $3 repeat
  local vn tv venv vflags; IFS='|' read -r vn tv venv vflags <<< "$1"
  local tag=${!tv}; local bin=$R/bin/cusky-$tag; [ $tv = REFTAG ] && bin=$R/bin/brisk-ref-$tag
  [ -s $O/$vn/r$3/$2.log ] && grep -q -E '^ *Time:' $O/$vn/r$3/$2.log && return
  mkdir -p $O/$vn/r$3; echo "$bin" > $O/$vn/r$3/BINARY_$2
  local l0 w0; l0=$(cut -d' ' -f1 /proc/loadavg); w0=$(date +%s.%N)
  env $venv SOL=$([ $3 = 1 ] && echo 1 || echo 0) SOLDIR=$SOLROOT/$vn NT=12 CAP=${CAP_S:-3600} CUSKY_VERBOSE=1 $R/bench/run_one_sol.sh $bin $2 $O/$vn/r$3 $vflags
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $vn $3 $2 "$(grep -m1 -o '^time: total [0-9.]*' $O/$vn/r$3/$2.log 2>/dev/null | awk '{print $3}')" \
    "$(awk -v a=$(date +%s.%N) -v b=$w0 'BEGIN{print a - b}')" $l0 "$(cut -d' ' -f1 /proc/loadavg)" >> $O/runs.tsv
}
tl() { local out=""; for v in $VNAMES; do out="$out $v $(grep -m1 -o '^time: total [0-9.]*' $O/$v/r$1/$name.log 2>/dev/null | awk '{print $3}')"; done; echo "$out"; }
VNAMES=$(while IFS= read -r v; do [ -n "$v" ] && echo "${v%%|*}"; done <<< "$VARIANTS" | tr '\n' ' ')
# pass 1: every instance, every variant, interleaved; solutions written
for name in $ORDER; do
  while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name 1; done <<< "$VARIANTS"
  echo "$(date +%T) r1 $name:$(tl 1)  load $(cut -d' ' -f1 /proc/loadavg)"
done
echo "$(date +%T) pass 1 done ($(( ($(date +%s) - T0) / 60 )) min)"
# the policy option, first runs
source $CONF
for name in $POLICY_LIST; do while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name 1; done <<< "$POLICY"; done
# pass 2: every instance again (the long ones first: the medians of two guard against a slowed run); pass 3: the short ones
for k in 2 3; do
  source $CONF
  for name in $ORDER; do
    t=$(ctime $name); [ $k = 3 ] && { awk -v t=${t:-0} -v c=${REPEAT_BELOW_S:-100} 'BEGIN{exit !(t < c)}' || continue; }
    el=$(( ($(date +%s) - T0) / 60 )); [ $el -ge ${BUDGET_MIN:-450} ] && { echo "$(date +%T) budget of ${BUDGET_MIN:-450} min reached: pass $k stops before $name"; break 2; }
    while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name $k; done <<< "$VARIANTS"
    echo "$(date +%T) r$k $name:$(tl $k)  load $(cut -d' ' -f1 /proc/loadavg)"
  done
  for name in $POLICY_LIST; do while IFS= read -r v; do [ -n "$v" ] && runv "$v" $name $k; done <<< "$POLICY"; done
  echo "$(date +%T) pass $k done ($(( ($(date +%s) - T0) / 60 )) min)"
done
echo "plato_h200_final: done $(date -Is)"
