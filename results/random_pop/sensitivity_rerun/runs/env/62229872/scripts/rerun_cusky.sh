#!/bin/bash
# Timing sensitivity (NOT the primary result): every cuSKY timed configuration of the random-POP benchmark run once more,
# with the campaign's own run_one.sh, configuration and protocol (12 pinned cores, limits 3600/4500 s, no solution
# written), on another H200 at another time. cuSKY is deterministic: each rerun's log must equal the primary run's log
# (bench/compare_logs.py), so only the wall time can differ, and the difference measures the host-side variation of the
# shared seas_gpu nodes (seen on 2026-11-19: n = 10 runs 0.3-0.6 s on one node, 5-7.5 s on two others; the CPU Schur
# assembly of n = 40 SOS at 1e-4 took 80 s per iteration against 5.5-7 s at 1e-6 and 1e-8).
# Results: results/random_pop/sensitivity_rerun/runs/<config>/r1/<file>.*, rerun.tsv. Work is claimed per item.
# usage (in a job): rerun_cusky.sh   with RR_QUEUE (lines "config|file"), RR_RUNS
set -u
R=$HOME/cuSKY; B=$R/bench/random_pop; CONF=${RP_CONF:-$B/campaign.conf}
Q=$RR_QUEUE; O=${RR_RUNS:-$R/results/random_pop/sensitivity_rerun/runs}; PRIM=$R/results/random_pop/runs
DATA=${RP_DATA:-$HOME/cuadmm-data/random_pop/mat}
mkdir -p $O $O/claims $O/env $O/rows
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "rerun_cusky (timing sensitivity): job $J start $(date -Is) on $(hostname); queue $Q"
{ date -Is; hostname; nvidia-smi --query-gpu=index,name,uuid,memory.total,driver_version --format=csv; lscpu | head -20; free -g; cat /proc/loadavg
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} cpus ${SLURM_CPUS_ON_NODE:-?} mem ${SLURM_MEM_PER_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1)"; echo "== conf"; cat $CONF; echo "== queue"; cat $Q; } > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "rerun_cusky: GPU unit tests failed: stopping"; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG SOLVER_LIMIT_S WALL_LIMIT_S NT
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
bash ${RP_SCRIPTS:-$B}/run_one.sh "W|cusky|warm-up||-mixed 0" tiny $R/third_party/brisk-1.6.5/examples/control1.dat-s $E/warm/cusky - < /dev/null
PY=$HOME/cusky-bench-env/bin/python3
while IFS='|' read -r cn name; do
  [ -z "$name" ] && continue
  mkdir -p $O/claims/$cn; mkdir $O/claims/$cn/$name 2>/dev/null || continue
  s=$(printf '%s\n' "$CONFIGS" | grep "^$cn|")
  out=$O/$cn/r1
  bash ${RP_SCRIPTS:-$B}/run_one.sh "$s" $name $DATA/$name.mat $out - < /dev/null
  w=$(grep -o 'wall [0-9.]*' $out/$name.meta | awk '{print $2}'); pw=$(grep -o 'wall [0-9.]*' $PRIM/$cn/r1/$name.meta | awk '{print $2}')
  lg=$($PY -I $R/bench/compare_logs.py $PRIM/$cn/r1/$name.log $out/$name.log 2>&1 | head -1 | cut -c1-40)
  mkdir -p $O/rows/$cn
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n" $J $(hostname -s) $cn $name "$pw" "$w" "$lg" > $O/rows/$cn/$name.tsv
  echo "$(date +%T) $cn $name: primary $pw s, rerun $w s; log $lg"
done < $Q
echo "rerun_cusky: job $J done $(date -Is)"
