#!/bin/bash
# The Direct-IPM experiment on the PLATO instances (bench/plato75_direct; configuration campaign.conf, instance queue
# queue.txt = the historical campaign's order, longest first). One job = one H200. One phase per configuration, in the
# order of PHASES (complete configurations first). In a phase, every job claims the next unclaimed instance (atomic mkdir
# in claims/<phase>/) and runs on its own GPU, one run at a time:
#   run 1; runs 2 and 3 when run 1 took less than REPEAT_BELOW_S (reported: the median of 3; otherwise the single run);
#   then the verification run (once more, writing X, y, the native Z with its metadata and the reconstructed Z; cuSKY is
#   deterministic, and the analysis checks that its log equals the timed runs' logs).
# The historical protocol (docs/BENCHMARK_PLATO75.md) is kept: 12 cores pinned on the GPU's NUMA node, the solver's
# limit 3600 s and the outer limit 4500 s, CUDA warmed up once per job, the job's environment recorded. cuLoRADS does not
# run: its results are reused (docs/RESULTS_PLATO75_DIRECT_IPM_NATIVE_Z.md says which).
# Budget: no new (phase, instance) is claimed once all jobs named $PLATO75D_JOBNAME have used BUDGET_GPU_H GPU-hours.
# Resume (PLATO75D_RESUME=1): as the historical campaign (interrupted runs renamed *.partial-<job>, never deleted).
# usage (in a job): campaign.sh [max (phase, instance) items]
set -u
R=$HOME/cuSKY; B=$R/bench/plato75_direct; CONF=${PLATO75D_CONF:-$B/campaign.conf}
O=${PLATO75D_RUNS:-$R/results/plato75_direct_ipm_native_z/runs}
SOLROOT=${PLATO75D_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_solutions}
QUEUE=${PLATO75D_QUEUE:-$B/queue.txt}
JOBNAME=${PLATO75D_JOBNAME:-plato75d}
RESUME=${PLATO75D_RESUME:-0}
SINCE=${PLATO75D_SINCE:-2026-11-18}
MAXN=${1:-100000}
mkdir -p $O $O/claims $O/env
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "campaign (Direct-IPM): job $J start $(date -Is) on $(hostname); runs $O; queue $QUEUE; limits $SOLVER_LIMIT_S/$WALL_LIMIT_S s; budget $BUDGET_GPU_H GPU-h ($JOBNAME); resume $RESUME"
{ date -Is; hostname; cat /etc/os-release | head -2; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,driver_version,clocks.max.sm,clocks.max.mem,power.limit --format=csv
  nvidia-smi topo -m; lscpu; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} gpus ${SLURM_JOB_GPUS:-?} cpus ${SLURM_CPUS_ON_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1); CUDA toolkit module cuda/12.9.1-fasrc01, gcc/12.2.0-fasrc01"
  grep " cusky-$CUSKY_TAG:" $R/build/logs/build_env.txt | tail -1
  echo "repository: $(git -C $R rev-parse HEAD 2>/dev/null) ($(git -C $R status --porcelain 2>/dev/null | wc -l) uncommitted paths)"
  ls -la $(dirname $(which nvcc))/../lib64/libcublas.so.* $(dirname $(which nvcc))/../lib64/libcusolver.so.* 2>/dev/null
  echo "== campaign.conf"; cat $CONF; echo "== PLATO75D_* environment"; env | grep '^PLATO75D_'
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "campaign: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG SOLVER_LIMIT_S WALL_LIMIT_S NT
# warm-ups (not recorded as results): CUDA on this node, the solver's first-use effects
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
bash ${PLATO75D_SCRIPTS:-$B}/run_one.sh "W|cusky|warm-up||-mixed 0" tiny $R/third_party/brisk-1.6.5/examples/control1.dat-s $E/warm/cusky - < /dev/null
[ -s $O/runs.tsv ] || printf "date\tjob\tnode\tconfig\tsolver\trepeat\tinstance\tqueue_pos\twall_s\texit\tloadavg_before\tloadavg_after\tgpumem_peak_mib\tphase\n" > $O/runs.tsv

partial() {   # $1 out dir, $2 instance, $3 solution dir or -: an interrupted run (a log, no meta) is renamed, never deleted
  [ -e $1/$2.log ] && [ ! -s $1/$2.meta ] || return 0
  local x; for x in log err time_v gpumem; do [ -e $1/$2.$x ] && mv $1/$2.$x $1/$2.$x.partial-$J; done
  if [ "$3" != "-" ]; then for x in X y Zn Zn.meta.json Zr; do [ -e $3/$2.$x ] && mv $3/$2.$x $3/$2.$x.partial-$J; done; fi
  echo "$(date +%T) $2: interrupted run in $1 renamed *.partial-$J"
}
run() {   # $1 config spec, $2 instance, $3 input, $4 repeat, $5 queue position, $6 phase
  local cn=${1%%|*}; local out=$O/$cn/r$4
  partial $out $2 -
  [ -s $out/$2.meta ] && return
  bash ${PLATO75D_SCRIPTS:-$B}/run_one.sh "$1" $2 $3 $out - < /dev/null      # stdin: never the queue file this loop reads
  local w=$(grep -o 'wall [0-9.]*' $out/$2.meta | awk '{print $2}') rc=$(grep -o 'exit [0-9-]*' $out/$2.meta | awk '{print $2}')
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $J $(hostname -s) $cn cusky r$4 $2 $5 $w $rc \
    "$(grep -o 'loadavg_before [0-9.]*' $out/$2.meta | awk '{print $2}')" "$(grep -o 'loadavg_after [0-9.]*' $out/$2.meta | awk '{print $2}')" \
    "$(grep -o 'gpumem_peak_mib [0-9.?]*' $out/$2.meta | awk '{print $2}')" $6 >> $O/runs.tsv
}
wall_of() { grep -o 'wall [0-9.]*' $O/$1/r1/$2.meta 2>/dev/null | awk '{print $2}'; }
short() { local w=$(wall_of $1 $2); [ -n "$w" ] && awk -v w=$w -v l=$REPEAT_BELOW_S 'BEGIN{exit !(w < l)}'; }
spec_of() { printf '%s\n' "$CONFIGS" | grep "^$1|"; }
used_gpu_h() {  # the larger of: all $JOBNAME jobs' elapsed time since $SINCE (sacct) and the runs' wall times in runs.tsv
  local a b
  a=$(sacct -n -X -S $SINCE --name=$JOBNAME -o ElapsedRaw 2>/dev/null | awk '$1 ~ /^[0-9]+$/ {s += $1; n++} END {if (n) printf "%.2f", s / 3600}')
  b=$(awk -F'\t' 'NR > 1 && $9 ~ /^[0-9.]+$/ {s += $9} END {printf "%.2f", s / 3600}' $O/runs.tsv 2>/dev/null)
  awk -v a=${a:-0} -v b=${b:-0} 'BEGIN {printf "%.2f", (a > b ? a : b)}'
}
claim() {     # $1 phase, $2 instance: succeeds if this job takes the instance
  local d=$O/claims/$1/$2 owner
  if mkdir $d 2>/dev/null; then echo "$J $(hostname -s) $(date -Is)" > $d/by; return 0; fi
  [ "$RESUME" = 1 ] && [ ! -e $d/done ] || return 1
  owner=$(tail -1 $d/by 2>/dev/null | awk '{print $1}')
  [ -n "$owner" ] && [ "$owner" != "$J" ] || return 1
  squeue -h -j $owner 2>/dev/null | grep -q . && return 1
  mkdir $d/takeover-from-$owner 2>/dev/null || return 1
  echo "$J $(hostname -s) $(date -Is) (taken over from $owner)" >> $d/by; return 0
}

n=0
for ph in $PHASES; do
  P=${ph%%:*}; CNAME=${ph#*:}
  mkdir -p $O/claims/$P
  while IFS='|' read -r qpos name input; do
    [ -z "$name" ] && continue
    [ $n -ge $MAXN ] && break 2
    [ -e $O/claims/$P/$name/done ] && continue
    [ -d $O/claims/$P/$name ] && [ "$RESUME" != 1 ] && continue
    u=$(used_gpu_h)
    if [ -n "$u" ] && awk -v u=$u -v b=$BUDGET_GPU_H 'BEGIN{exit !(u >= b)}'; then
      echo "$(date +%T) campaign: $u GPU-h used >= budget $BUDGET_GPU_H: no new claims"; break 2
    fi
    claim $P $name || continue
    n=$((n + 1))
    source $CONF
    s=$(spec_of $CNAME)
    for k in 1 2 3; do
      [ $k -gt 1 ] && { short $CNAME $name || continue; }
      run "$s" $name $input $k $qpos $P
    done
    out=$O/$CNAME/verify; sold=$SOLROOT/$CNAME/verify; partial $out $name $sold
    [ -s $out/$name.meta ] || bash ${PLATO75D_SCRIPTS:-$B}/run_one.sh "$s" $name $input $out $sold < /dev/null
    echo "$J $(date -Is)" > $O/claims/$P/$name/done
    echo "$(date +%T) phase $P $name done: $CNAME $(wall_of $CNAME $name) s; load $(cut -d' ' -f1 /proc/loadavg); $(used_gpu_h) GPU-h used"
  done < $QUEUE
done
echo "campaign: job $J done $(date -Is) ($n items)"
