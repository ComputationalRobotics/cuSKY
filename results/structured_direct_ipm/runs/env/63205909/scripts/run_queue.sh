#!/bin/bash
# The structured Direct-IPM A/B campaign (bench/structured_direct_ipm; a copy of bench/spot_trajopt/run_queue.sh whose
# queue items name SEVERAL configurations, "A_S8,B_S8|name|input": they run one after the other on the same GPU, so the
# two arms of a cell are paired on one device). One job = one H200; several jobs share one queue: each claims the next
# unclaimed item (atomic mkdir in <runs>/claims/) and runs each of its configurations once, as a verification run that
# writes X, y and Z = C - A*(y) (-x, -y, -z) into the solution dir. The protocol
# of the PLATO and random-POP campaigns: 12 cores pinned on the GPU's NUMA node, the solver's limit 3600 s and the outer
# limit 4500 s, CUDA warmed up once per job (not recorded), the job's environment recorded, the backend's GPU unit tests
# at the start (a faulty device stops the job).
# Resume (ST_RESUME=1): an item claimed by a job that is no longer running and not marked done is taken over; an
# interrupted run's files are renamed *.partial-<job>, never deleted.
# usage (in a job): run_queue.sh <queue file: config|name|input per line>   environment: ST_RUNS, ST_SOLROOT, ST_CONF
set -u
R=$HOME/cuSKY; B=$R/bench/structured_direct_ipm; CONF=${ST_CONF:-$B/campaign.conf}
O=${ST_RUNS:-$R/results/structured_direct_ipm/runs}
SOLROOT=${ST_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/structured_direct_ipm_solutions}
Q=$1; RESUME=${ST_RESUME:-0}
mkdir -p $O $O/claims $O/env $O/rows
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "run_queue (structured Direct IPM): job $J start $(date -Is) on $(hostname); queue $Q; runs $O; solutions $SOLROOT; limits $SOLVER_LIMIT_S/$WALL_LIMIT_S s; resume $RESUME"
{ date -Is; hostname; cat /etc/os-release | head -2; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,driver_version,clocks.max.sm,clocks.max.mem,power.limit --format=csv
  nvidia-smi topo -m; lscpu; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} gpus ${SLURM_JOB_GPUS:-?} cpus ${SLURM_CPUS_ON_NODE:-?} mem ${SLURM_MEM_PER_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1); CUDA toolkit module cuda/12.9.1-fasrc01, gcc/12.2.0-fasrc01"
  echo "repository: $(git -C $R rev-parse HEAD 2>/dev/null) ($(git -C $R status --porcelain 2>/dev/null | wc -l) uncommitted paths)"
  echo "data: the queue's inputs"; echo "== campaign.conf"; cat $CONF; echo "== queue"; cat $Q; echo "== ST_* environment"; env | grep '^ST_'
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "run_queue: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG SOLVER_LIMIT_S WALL_LIMIT_S NT
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
bash ${ST_SCRIPTS:-$B}/run_one.sh "W|cusky|warm-up||-mixed 0" theta1 $R/third_party/brisk-1.6.5/examples/theta1.dat-s $E/warm $E/warm/sol < /dev/null
running() { squeue -h -j "$1" -o %T 2>/dev/null | grep -q .; }
partial() {   # an interrupted run (a log, no meta) is renamed, never deleted
  local out=$1 name=$2 sol=$3 x
  [ -e $out/$name.log ] && [ ! -s $out/$name.meta ] || return 0
  for x in log err time_v gpumem; do [ -e $out/$name.$x ] && mv $out/$name.$x $out/$name.$x.partial-$J; done
  for x in X y Zr; do [ -e $sol/$name.$x ] && mv $sol/$name.$x $sol/$name.$x.partial-$J; done
  echo "$(date +%T) $name: interrupted run renamed *.partial-$J"
}
n=0
while IFS='|' read -r cns name input; do
  [ -z "$name" ] && continue
  case "$cns" in \#*) continue;; esac
  key=$(echo "$cns" | tr ',' '+')
  c=$O/claims/$key/$name; mkdir -p $O/claims/$key
  if ! mkdir $c 2>/dev/null; then
    [ "$RESUME" = 1 ] && [ ! -e $c/done ] && [ -s $c/job ] && ! running "$(cat $c/job)" || continue
    echo "$(date +%T) $cns $name: taking over the claim of job $(cat $c/job) (not running, not done)"
  fi
  echo $J > $c/job
  # repeats: the first run of each configuration is the verification run (it writes X, y, Z); a configuration whose first
  # run took less than REPEAT_BELOW_S (wall) runs twice more without files (r2, r3; the timing is their median with r1);
  # the configurations alternate within each repeat, so the arms of a cell are interleaved on the same GPU
  for rep in 1 2 3; do
    for cn in $(echo "$cns" | tr ',' ' '); do
      source $CONF
      spec=$(printf '%s\n' "$CONFIGS" | grep "^$cn|")
      [ -z "$spec" ] && { echo "$(date +%T) $cn: no such configuration"; continue; }
      if [ $rep = 1 ]; then out=$O/$cn; sold=$SOLROOT/$cn; else
        w1=$(awk '/^start/{for(i=1;i<=NF;i++) if($i=="wall") print $(i+1)}' $O/$cn/$name.meta 2>/dev/null)
        [ -n "$w1" ] && awk -v w=$w1 -v t=${REPEAT_BELOW_S:-60} 'BEGIN{exit !(w < t)}' || continue
        out=$O/$cn/r$rep; sold=-
      fi
      mkdir -p $out; [ "$sold" != - ] && mkdir -p $sold
      [ -s $out/$name.meta ] && { echo "$(date +%T) $cn $name r$rep: done before (kept)"; continue; }
      partial $out $name ${sold/#-/$out}
      echo "$(date +%T) $cn $name r$rep: start"
      bash ${ST_SCRIPTS:-$B}/run_one.sh "$spec" $name $input $out $sold < /dev/null
      st=$(grep -m1 -E '^ *Status' $out/$name.log | head -1 | cut -c1-100)
      mkdir -p $O/rows/$cn; { tail -1 $out/$name.meta; echo "status_line $st"; } > $O/rows/$cn/$name.r$rep.row
      echo "$(date +%T) $cn $name r$rep: $(tail -1 $out/$name.meta | cut -c1-120)"
      n=$((n + 1))
    done
  done
  touch $c/done
done < $Q
echo "run_queue: job $J done $(date -Is) ($n runs)"
