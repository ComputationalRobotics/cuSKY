#!/bin/bash
# The cuSKY vs cuLoRADS campaign on the PLATO instances (bench/plato75; configuration campaign.conf, instance queue
# queue.txt). One job = one H200. The work is split into four phases, one per view, done in order:
#   A: S8 + L5 (PLATO-style)   B: S4 + L4 (1e-4)   C: S6 + L6 (1e-6)   D: S8D + L8 (1e-8)
# In each phase every job claims the next unclaimed instance (longest first; atomic mkdir in claims/<phase>/) and runs
# that phase's pair on its own GPU, so the two solvers of every comparison run on the same physical GPU and node,
# interleaved, never at the same time:
#   run 1 of both (cuSKY first on even queue positions, cuLoRADS first on odd); then runs 2 and 3, in the same order,
#   of each configuration whose first run took less than REPEAT_BELOW_S (reported: the median of 3; otherwise the single
#   run); then cuSKY's verification run (VERIFY configurations: once more, writing X and y for the independent check;
#   cuSKY is deterministic, which the analysis checks); phase A also runs the optional configuration on OPTIONAL_LIST.
#   cuLoRADS writes its solution in every run (small low-rank factors), and each run is checked as it is.
# If a phase's queue is used up, the job moves on to the next phase, so complete views come first.
# Budget: no new (phase, instance) is claimed once all jobs named $PLATO75_JOBNAME (default plato75) have used
# BUDGET_GPU_H GPU-hours together (sacct); runs in progress finish.
# Resume (PLATO75_RESUME=1): an instance claimed by a job that is no longer running and not marked done is taken over;
# finished runs are kept, an interrupted run's files are renamed *.partial-<job> (never deleted) and the run is redone.
# Logs: <runs>/<config>/r<k>/<instance>.*; cuLoRADS solutions and cuSKY X, y in $SOLROOT.
# usage (in a job): campaign.sh [max (phase, instance) items]
set -u
R=$HOME/cuSKY; B=$R/bench/plato75; CONF=$B/campaign.conf
# overridable for the pilot (its own queue, logs, solutions, job name; the campaign proper uses the defaults)
O=${PLATO75_RUNS:-$R/results/plato75/runs}
SOLROOT=${PLATO75_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions}
QUEUE=${PLATO75_QUEUE:-$B/queue.txt}
JOBNAME=${PLATO75_JOBNAME:-plato75}
RESUME=${PLATO75_RESUME:-0}
SINCE=${PLATO75_SINCE:-2026-11-15}           # the budget counts $JOBNAME jobs since this date
MAXN=${1:-100000}
mkdir -p $O $O/claims $O/env
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "campaign: job $J start $(date -Is) on $(hostname); runs $O; queue $QUEUE; limits $SOLVER_LIMIT_S/$WALL_LIMIT_S s; budget $BUDGET_GPU_H GPU-h ($JOBNAME); resume $RESUME"
{ date -Is; hostname; cat /etc/os-release | head -2; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,driver_version,clocks.max.sm,clocks.max.mem,power.limit --format=csv
  nvidia-smi topo -m; lscpu; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1); CUDA toolkit module cuda/12.9.1-fasrc01, gcc/12.2.0-fasrc01"
  ls -la $(dirname $(which nvcc))/../lib64/libcublas.so.* $(dirname $(which nvcc))/../lib64/libcusolver.so.* 2>/dev/null
  echo "cuLoRADS: $CULORADS_PKG ($(cat $CULORADS_PKG/VERSION)); container $CULORADS_SIF sha256 $(cut -d' ' -f1 $CULORADS_SIF.sha256); $(cat $CULORADS_SIF.source)"
  singularity --version; singularity exec $CULORADS_SIF cat /etc/os-release | head -2; singularity exec $CULORADS_SIF ldd --version | head -1
  singularity exec --nv $CULORADS_SIF nvidia-smi -L
  grep -E -A2 'name = "(CUDA|CUDA_Runtime_jll|CUDA_Driver_jll|CUBLAS|CUSOLVER)"' $CULORADS_PKG/share/dependency-manifest.toml | head -30
  echo "== campaign.conf"; cat $CONF; echo "== PLATO75_* environment"; env | grep '^PLATO75_'
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "campaign: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG CULORADS_PKG CULORADS_SIF SOLVER_LIMIT_S WALL_LIMIT_S NT
# warm-ups (not recorded as results): CUDA and the container's first start on this node, the solvers' first-use effects
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
for s in cusky culorads; do
  bash ${PLATO75_SCRIPTS:-$B}/run_one.sh "W|$s|warm-up||$([ $s = cusky ] && echo -mixed 0)" tiny $CULORADS_PKG/examples/tiny.dat-s $E/warm/$s $E/warm/$s/sol < /dev/null
done
[ -s $O/runs.tsv ] || printf "date\tjob\tnode\tconfig\tsolver\trepeat\tinstance\tqueue_pos\twall_s\texit\tloadavg_before\tloadavg_after\tgpumem_peak_mib\tphase\n" > $O/runs.tsv

partial() {   # $1 out dir, $2 instance, $3 solution path or -: an interrupted run (a log, no meta) is renamed, never deleted
  [ -e $1/$2.log ] && [ ! -s $1/$2.meta ] || return 0
  local x; for x in log err time_v gpumem inner; do [ -e $1/$2.$x ] && mv $1/$2.$x $1/$2.$x.partial-$J; done
  if [ "$3" != "-" ]; then for x in $3 $3.X $3.y; do [ -e $x ] && mv $x $x.partial-$J; done; fi
  echo "$(date +%T) $2: interrupted run in $1 renamed *.partial-$J"
}
run() {   # $1 config spec, $2 instance, $3 input, $4 repeat, $5 queue position, $6 solution dir or -, $7 phase
  local cn=${1%%|*}; local out=$O/$cn/r$4
  partial $out $2 $6
  [ -s $out/$2.meta ] && return
  bash ${PLATO75_SCRIPTS:-$B}/run_one.sh "$1" $2 $3 $out $6 < /dev/null      # stdin: never the queue file this loop reads
  local w=$(grep -o 'wall [0-9.]*' $out/$2.meta | awk '{print $2}') rc=$(grep -o 'exit [0-9-]*' $out/$2.meta | awk '{print $2}')
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $J $(hostname -s) $cn "$(echo $1 | cut -d'|' -f2)" r$4 $2 $5 $w $rc \
    "$(grep -o 'loadavg_before [0-9.]*' $out/$2.meta | awk '{print $2}')" "$(grep -o 'loadavg_after [0-9.]*' $out/$2.meta | awk '{print $2}')" \
    "$(grep -o 'gpumem_peak_mib [0-9.?]*' $out/$2.meta | awk '{print $2}')" $7 >> $O/runs.tsv
}
wall_of() { grep -o 'wall [0-9.]*' $O/$1/r1/$2.meta 2>/dev/null | awk '{print $2}'; }
short() { local w=$(wall_of $1 $2); [ -n "$w" ] && awk -v w=$w -v l=$REPEAT_BELOW_S 'BEGIN{exit !(w < l)}'; }
spec_of() { printf '%s\n' "$CONFIGS" | grep "^$1|"; }
used_gpu_h() {  # the larger of: all $JOBNAME jobs' elapsed time since $SINCE (sacct; FASRC refuses wide date ranges)
                # and the timed runs' wall times in the shared runs.tsv (a lower bound that needs no sacct)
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
  squeue -h -j $owner 2>/dev/null | grep -q . && return 1          # its job is still running
  mkdir $d/takeover-from-$owner 2>/dev/null || return 1             # one taker per owner
  echo "$J $(hostname -s) $(date -Is) (taken over from $owner)" >> $d/by; return 0
}

n=0
for ph in $PHASES; do
  P=${ph%%:*}; pair=${ph#*:}; SC=${pair%,*}; LC=${pair#*,}
  mkdir -p $O/claims/$P
  while IFS='|' read -r qpos name input; do
    [ -z "$name" ] && continue
    [ $n -ge $MAXN ] && break 2
    [ -e $O/claims/$P/$name/done ] && continue
    [ -d $O/claims/$P/$name ] && [ "$RESUME" != 1 ] && continue       # claimed by another job (no sacct call needed)
    u=$(used_gpu_h)
    if [ -n "$u" ] && awk -v u=$u -v b=$BUDGET_GPU_H 'BEGIN{exit !(u >= b)}'; then
      echo "$(date +%T) campaign: $u GPU-h used >= budget $BUDGET_GPU_H: no new claims"; break 2
    fi
    claim $P $name || continue
    n=$((n + 1))
    source $CONF
    s=$(spec_of $SC); l=$(spec_of $LC)
    if [ $((qpos % 2)) = 0 ]; then ordered=("$s" "$l"); else ordered=("$l" "$s"); fi
    for k in 1 2 3; do
      for sp in "${ordered[@]}"; do
        cn=${sp%%|*}; slv=$(echo "$sp" | cut -d'|' -f2)
        [ $k -gt 1 ] && { short $cn $name || continue; }
        sold=-; [ $slv = culorads ] && sold=$SOLROOT/$cn/r$k/$name     # one directory per instance: no name clashes
        run "$sp" $name $input $k $qpos $sold $P
      done
    done
    if printf '%s\n' $VERIFY | grep -qx "$SC"; then       # cuSKY's verification run
      out=$O/$SC/verify; partial $out $name $SOLROOT/$SC/verify/$name
      [ -s $out/$name.meta ] || bash ${PLATO75_SCRIPTS:-$B}/run_one.sh "$s" $name $input $out $SOLROOT/$SC/verify < /dev/null
    fi
    if [ $P = A ] && printf '%s\n' $OPTIONAL_LIST | grep -qx "$name"; then
      for k in 1 2 3; do
        [ $k -gt 1 ] && { short S8p $name || continue; }
        run "$OPTIONAL" $name $input $k $qpos - $P
      done
    fi
    echo "$J $(date -Is)" > $O/claims/$P/$name/done
    echo "$(date +%T) phase $P $name done: $SC $(wall_of $SC $name) s, $LC $(wall_of $LC $name) s; load $(cut -d' ' -f1 /proc/loadavg); $(used_gpu_h) GPU-h used"
  done < $QUEUE
done
echo "campaign: job $J done $(date -Is) ($n items)"
