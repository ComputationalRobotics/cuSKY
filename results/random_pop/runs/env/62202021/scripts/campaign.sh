#!/bin/bash
# The cuSKY vs cuLoRADS benchmark on the random-POP SDPs (bench/random_pop; configuration campaign.conf; the memory classes
# in results/random_pop/feasibility.tsv, written by make_manifest.py). One job = one H200.
# Work unit = a group (tolerance level T in {4,6,8}, n, variant raw|scaled): on one GPU, one run at a time,
#   cuSKY S<T> on the moment file   if its class is FEASIBLE
#   cuSKY S<T> on the SOS file      if its class is FEASIBLE   (NEAR_LIMIT files: bigmem.sh; RESOURCE_INFEASIBLE: not run)
#   cuLoRADS L<T> on the moment file
# so that every comparison of a group runs on the same physical GPU and node. Order: run 1 of every item, the item list
# rotated by the queue position; then runs 2 and 3 of every item whose run 1 took less than REPEAT_BELOW_S (the median of
# 3 is reported; otherwise the single run); then cuSKY's verification runs (once more, writing X, y, the reconstructed Z
# and the native Z with its metadata; cuSKY is deterministic and the analysis checks that the verification log equals the
# timed runs' logs). cuLoRADS writes its solution in every run and each run is checked on its own.
# Every job claims the next unclaimed group of the queue files (atomic mkdir in claims/), in the order given.
# Protocol of the PLATO campaigns (docs/BENCHMARK_PLATO75.md): 12 cores pinned on the GPU's NUMA node, the solvers'
# limit 3600 s and the outer limit 4500 s, CUDA and the container warmed up once per job (not recorded), the job's
# environment recorded, GPU unit tests at the start (a faulty device stops the job).
# Budget: no new group is claimed once all jobs named $RP_JOBNAME (default randpop) have used BUDGET_GPU_H GPU-hours.
# Resume (RP_RESUME=1): a group claimed by a job that is no longer running and not marked done is taken over; finished
# runs are kept, an interrupted run's files are renamed *.partial-<job>, never deleted.
# usage (in a job): campaign.sh [max groups]   environment: RP_QUEUES (queue files, in order), RP_RUNS, RP_SOLROOT
set -u
R=$HOME/cuSKY; B=$R/bench/random_pop; CONF=${RP_CONF:-$B/campaign.conf}
O=${RP_RUNS:-$R/results/random_pop/runs}
SOLROOT=${RP_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions}
DATA=${RP_DATA:-$HOME/cuadmm-data/random_pop/mat}
FEAS=${RP_FEAS:-$R/results/random_pop/feasibility.tsv}
QUEUES=${RP_QUEUES:-$B/queue_pilot.txt}
JOBNAME=${RP_JOBNAME:-randpop}
RESUME=${RP_RESUME:-0}
SINCE=${RP_SINCE:-2026-11-19}
MAXN=${1:-100000}
mkdir -p $O $O/claims $O/env $O/rows
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "campaign (random POP): job $J start $(date -Is) on $(hostname); runs $O; queues $QUEUES; limits $SOLVER_LIMIT_S/$WALL_LIMIT_S s; budget $BUDGET_GPU_H GPU-h ($JOBNAME); resume $RESUME"
{ date -Is; hostname; cat /etc/os-release | head -2; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,driver_version,clocks.max.sm,clocks.max.mem,power.limit --format=csv
  nvidia-smi topo -m; lscpu; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} gpus ${SLURM_JOB_GPUS:-?} cpus ${SLURM_CPUS_ON_NODE:-?} mem ${SLURM_MEM_PER_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1); CUDA toolkit module cuda/12.9.1-fasrc01, gcc/12.2.0-fasrc01"
  echo "repository: $(git -C $R rev-parse HEAD 2>/dev/null) ($(git -C $R status --porcelain 2>/dev/null | wc -l) uncommitted paths)"
  ls -la $(dirname $(which nvcc))/../lib64/libcublas.so.* $(dirname $(which nvcc))/../lib64/libcusolver.so.* 2>/dev/null
  echo "cuLoRADS: $CULORADS_PKG ($(cat $CULORADS_PKG/VERSION)); container $CULORADS_SIF sha256 $(cut -d' ' -f1 $CULORADS_SIF.sha256); $(cat $CULORADS_SIF.source)"
  singularity --version; singularity exec $CULORADS_SIF cat /etc/os-release | head -2; singularity exec $CULORADS_SIF ldd --version | head -1
  singularity exec --nv $CULORADS_SIF nvidia-smi -L
  echo "data: $DATA"; (cd $DATA && sha256sum -c SHA256SUMS 2>&1 | grep -c ': OK$' | sed 's/^/SHA256SUMS OK lines: /')
  echo "== campaign.conf"; cat $CONF; echo "== feasibility"; cat $FEAS; echo "== RP_* environment"; env | grep '^RP_'
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "campaign: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG CULORADS_PKG CULORADS_SIF SOLVER_LIMIT_S WALL_LIMIT_S NT
# warm-ups (not recorded as results): CUDA and the container's first start on this node, the solvers' first-use effects
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
for s in cusky culorads; do
  bash ${RP_SCRIPTS:-$B}/run_one.sh "W|$s|warm-up||$([ $s = cusky ] && echo -mixed 0)" tiny $CULORADS_PKG/examples/tiny.dat-s $E/warm/$s $E/warm/$s/sol < /dev/null
done

partial() {   # $1 out dir, $2 name, $3 solution prefix or dir, or -: an interrupted run (a log, no meta) is renamed, never deleted
  [ -e $1/$2.log ] && [ ! -s $1/$2.meta ] || return 0
  local x; for x in log err time_v gpumem inner; do [ -e $1/$2.$x ] && mv $1/$2.$x $1/$2.$x.partial-$J; done
  if [ "$3" != "-" ]; then for x in $3 $3.X $3.y $3.Zr $3.Zn $3.Zn.meta.json; do [ -e $x ] && mv $x $x.partial-$J; done; fi
  echo "$(date +%T) $2: interrupted run in $1 renamed *.partial-$J"
}
row() {       # one file per run (concurrent appends to one table over NFS lost rows on 2026-11-18), then the shared table
  local cn=$1 rep=$2 name=$3 out=$4 grp=$5 m=$4/$3.meta
  mkdir -p $O/rows/$cn/$rep
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $J $(hostname -s) $cn $rep $name $grp \
    "$(grep -o 'wall [0-9.]*' $m | awk '{print $2}')" "$(grep -o 'exit [0-9-]*' $m | awk '{print $2}')" \
    "$(grep -o 'loadavg_before [0-9.]*' $m | awk '{print $2}')" "$(grep -o 'gpumem_peak_mib [0-9.?]*' $m | awk '{print $2}')" > $O/rows/$cn/$rep/$name.tsv
  cat $O/rows/$cn/$rep/$name.tsv >> $O/runs.tsv
}
run() {       # $1 config spec, $2 name, $3 repeat (r1 r2 r3 verify), $4 group id
  local cn=${1%%|*} slv; slv=$(echo "$1" | cut -d'|' -f2)
  local out=$O/$cn/$3 sold=-
  [ $slv = culorads ] && sold=$SOLROOT/$cn/$3/$2                      # one directory per run: no name clashes
  [ $slv = cusky ] && [ $3 = verify ] && sold=$SOLROOT/$cn/verify
  partial $out $2 $([ $slv = cusky ] && [ $3 = verify ] && echo $sold/$2 || echo $sold)
  [ -s $out/$2.meta ] && return
  bash ${RP_SCRIPTS:-$B}/run_one.sh "$1" $2 $DATA/$2.mat $out $sold < /dev/null      # stdin: never the queue file
  row $cn $3 $2 $out $4
}
wall_of() { grep -o 'wall [0-9.]*' $O/$1/r1/$2.meta 2>/dev/null | awk '{print $2}'; }
short() { local w=$(wall_of $1 $2); [ -n "$w" ] && awk -v w=$w -v l=$REPEAT_BELOW_S 'BEGIN{exit !(w < l)}'; }
spec_of() { printf '%s\n' "$CONFIGS" | grep "^$1|"; }
class_of() { awk -F'\t' -v s=$1 -v c=$2 '$1 == s {print $c}' $FEAS; }    # $2: 2 = cuSKY class, 3 = cuLoRADS class
used_gpu_h() {
  sacct -n -X -S $SINCE --name=$JOBNAME -o ElapsedRaw 2>/dev/null | awk '$1 ~ /^[0-9]+$/ {s += $1} END {printf "%.2f", s / 3600}'
}
claim() {     # $1 group id: succeeds if this job takes the group
  local d=$O/claims/$1 owner
  if mkdir $d 2>/dev/null; then echo "$J $(hostname -s) $(date -Is)" > $d/by; return 0; fi
  [ "$RESUME" = 1 ] && [ ! -e $d/done ] || return 1
  owner=$(tail -1 $d/by 2>/dev/null | awk '{print $1}')
  [ -n "$owner" ] && [ "$owner" != "$J" ] || return 1
  squeue -h -j $owner 2>/dev/null | grep -q . && return 1
  mkdir $d/takeover-from-$owner 2>/dev/null || return 1
  echo "$J $(hostname -s) $(date -Is) (taken over from $owner)" >> $d/by; return 0
}

gate() {      # $1 queue file: a gated queue (RP_GATED, basenames) is used only once $O/GO_<basename without .txt> exists
              # (created by hand after the pilot passed); a job waits for it at most RP_GO_WAIT_S, then ends
  local qb=$(basename $1 .txt) w=0
  printf '%s\n' ${RP_GATED:-queue_main.txt} | grep -qx "$(basename $1)" || return 0
  while [ ! -e $O/GO_$qb ]; do
    [ $w -ge ${RP_GO_WAIT_S:-2700} ] && { echo "$(date +%T) campaign: no $O/GO_$qb after ${w} s: ending"; return 1; }
    [ $w = 0 ] && echo "$(date +%T) campaign: waiting for $O/GO_$qb (the pilot's validation)"
    sleep 60; w=$((w + 60))
  done
  return 0
}

n=0
for Q in $QUEUES; do
  gate $Q || break
  while IFS='|' read -r qpos T N V; do
    [ -z "$N" ] && continue
    [ $n -ge $MAXN ] && break 2
    sfx=""; [ "$V" = scaled ] && sfx=_scaled
    G=T${T}_n${N}_${V}
    [ -e $O/claims/$G/done ] && continue
    [ -d $O/claims/$G ] && [ "$RESUME" != 1 ] && continue
    u=$(used_gpu_h)
    if [ -n "$u" ] && awk -v u=$u -v b=$BUDGET_GPU_H 'BEGIN{exit !(u >= b)}'; then
      echo "$(date +%T) campaign: $u GPU-h used >= budget $BUDGET_GPU_H: no new claims"; break 2
    fi
    claim $G || continue
    n=$((n + 1))
    source $CONF
    M=randpop_n${N}_s1${sfx}_moment; S=randpop_n${N}_s1${sfx}_sos
    items=()
    [ "$(class_of $M 2)" = FEASIBLE ] && items+=("S$T|$M")
    [ "$(class_of $S 2)" = FEASIBLE ] && items+=("S$T|$S")
    [ "$(class_of $M 3)" = FEASIBLE ] && items+=("L$T|$M")
    k=${#items[@]}; rot=$((qpos % k)); ordered=("${items[@]:$rot}" "${items[@]:0:$rot}")
    echo "$(date +%T) group $G (queue $Q position $qpos): ${ordered[*]}"
    for rep in r1 r2 r3; do
      for it in "${ordered[@]}"; do
        cn=${it%%|*}; name=${it#*|}
        [ $rep != r1 ] && { short $cn $name || continue; }
        run "$(spec_of $cn)" $name $rep $G
      done
    done
    for it in "${ordered[@]}"; do
      cn=${it%%|*}; name=${it#*|}
      [ "$(spec_of $cn | cut -d'|' -f2)" = cusky ] && run "$(spec_of $cn)" $name verify $G
    done
    echo "$J $(date -Is)" > $O/claims/$G/done
    echo "$(date +%T) group $G done:$(for it in "${ordered[@]}"; do echo -n " ${it%%|*} ${it#*|} $(wall_of ${it%%|*} ${it#*|}) s;"; done) load $(cut -d' ' -f1 /proc/loadavg); $(used_gpu_h) GPU-h used"
  done < $Q
done
echo "campaign: job $J done $(date -Is) ($n groups)"
