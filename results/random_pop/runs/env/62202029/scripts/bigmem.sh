#!/bin/bash
# The NEAR_LIMIT cuSKY files of the random-POP benchmark (make_manifest.py: 8 m^2 <= the H200's 143,771 MiB, but not with
# the measured overhead and a 5 % margin): the SOS files of n = 40, m = 135,750, a 147.4 GB Schur complement (97.8 % of
# the device). One job = one H200 with enough host memory for BRISK's own rule (a dense Schur complement may take at most
# half the job's memory limit: 8 m^2 <= 0.5 x cgroup limit -> >= 295 GB) and the host copy of M.
#   1. Initial pilot (not a result): cuSKY's S8 configuration with -maxit 3 on randpop_n40_s1_sos: three interior-point
#      iterations, i.e. three assemblies and factorizations at full size. It decides:
#        GPU_FITS              the device took the Schur complement (cuSKY's "dense Schur complement m = ... allocated"
#                              line, no "does not fit on the device", no device error, no direct-only stop);
#        RESOURCE_INFEASIBLE   otherwise (the reason and the log lines are recorded; no further run).
#   2. If GPU_FITS: the queue queue_bigmem.txt (T|file) under the campaign's protocol (run 1, runs 2-3 if run 1 < 60 s,
#      the verification run), with the same run_one.sh and configurations.
# usage (in a job): bigmem.sh   environment as campaign.sh (RP_RUNS, RP_SOLROOT, RP_CONF, RP_SCRIPTS)
set -u
R=$HOME/cuSKY; B=$R/bench/random_pop; CONF=${RP_CONF:-$B/campaign.conf}
O=${RP_RUNS:-$R/results/random_pop/runs}
SOLROOT=${RP_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions}
DATA=${RP_DATA:-$HOME/cuadmm-data/random_pop/mat}
QB=${RP_QUEUE_BIG:-$B/queue_bigmem.txt}
PILOT=randpop_n40_s1_sos
mkdir -p $O $O/claims $O/env $O/rows
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
echo "bigmem (random POP, NEAR_LIMIT files): job $J start $(date -Is) on $(hostname); mem ${SLURM_MEM_PER_NODE:-?} MB; queue $QB"
{ date -Is; hostname; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,memory.used,driver_version --format=csv
  lscpu | head -20; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} gpus ${SLURM_JOB_GPUS:-?} cpus ${SLURM_CPUS_ON_NODE:-?} mem ${SLURM_MEM_PER_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1)"
  echo "repository: $(git -C $R rev-parse HEAD 2>/dev/null) ($(git -C $R status --porcelain 2>/dev/null | wc -l) uncommitted paths)"
  echo "== conf"; cat $CONF; echo "== queue"; cat $QB
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "bigmem: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG SOLVER_LIMIT_S WALL_LIMIT_S NT
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
bash ${RP_SCRIPTS:-$B}/run_one.sh "W|cusky|warm-up||-mixed 0" tiny $R/third_party/brisk-1.6.5/examples/control1.dat-s $E/warm/cusky - < /dev/null
spec_of() { printf '%s\n' "$CONFIGS" | grep "^$1|"; }

# 1. the initial pilot (its own directory; not a result)
P=$O/nearlimit_pilot; mkdir -p $P
if [ ! -s $P/DECISION.txt ]; then
  echo "$(date +%T) pilot: S8 -maxit 3 on $PILOT"
  bash ${RP_SCRIPTS:-$B}/run_one.sh "$(spec_of S8)" $PILOT $DATA/$PILOT.mat $P - "-maxit 3" < /dev/null
  alloc=$(grep -m1 "dense Schur complement m = .* allocated" $P/$PILOT.err)
  nofit=$(grep -m1 "does not fit" $P/$PILOT.err $P/$PILOT.log)
  # a device error in the GPU assembly is one of cuSKY's designed fallbacks (BRISK's CPU assembly from then on, the factor
  # stays on the device): recorded, not a decision criterion; a device error in the factorization stops the run (exit 3)
  asmfb=$(grep -m1 "GPU assembly: device failure" $P/$PILOT.err $P/$PILOT.log)
  deverr=$(grep -i -E "device failure|device error|out of memory|CUDA error|cudaError" $P/$PILOT.err $P/$PILOT.log | grep -v "GPU assembly: device failure" | head -1)
  dstop=$(grep -m1 "cuSKY direct-only: STOP" $P/$PILOT.log)
  status=$(grep -m1 "^status:" $P/$PILOT.log)
  peak=$(grep -o 'gpumem_peak_mib [0-9]*' $P/$PILOT.meta | awk '{print $2}'); rc=$(grep -o 'exit [0-9-]*' $P/$PILOT.meta | awk '{print $2}')
  summ=$(grep -m1 "peak device memory in use" $P/$PILOT.err)
  if [ -n "$alloc" ] && [ -z "$nofit" ] && [ -z "$deverr" ] && [ -z "$dstop" ] && [ -n "$status" ] && [ "$rc" != 3 ] && [ "$rc" != 17 ]; then
    dec=GPU_FITS; else dec=RESOURCE_INFEASIBLE; fi
  { echo "decision $dec"; echo "file $PILOT m 135750 (8 m^2 = 147.4 GB)"; echo "exit $rc gpumem_peak_mib $peak"; echo "status: ${status:-none}"
    echo "allocated: ${alloc:-none}"; echo "does-not-fit: ${nofit:-none}"; echo "device error: ${deverr:-none}"; echo "direct-only stop: ${dstop:-none}"
    echo "GPU assembly fallback (designed, not a criterion): ${asmfb:-none}"
    echo "summary: ${summ:-none}"; echo "job $J node $(hostname) $(date -Is)"; } > $P/DECISION.txt
fi
cat $P/DECISION.txt
grep -q "^decision GPU_FITS" $P/DECISION.txt || { echo "bigmem: the NEAR_LIMIT files are RESOURCE_INFEASIBLE (see $P/DECISION.txt): no runs"; exit 0; }
[ "${RP_BIGMEM_PILOT_ONLY:-0}" = 1 ] && { echo "bigmem: pilot only (RP_BIGMEM_PILOT_ONLY=1): the runs follow in a later job"; exit 0; }
[ -e $O/GO_queue_main ] || { echo "bigmem: no $O/GO_queue_main (the main pilot not yet validated): no runs"; exit 0; }

# 2. the NEAR_LIMIT files under the campaign protocol
row() {
  local cn=$1 rep=$2 name=$3 out=$4 grp=$5 m=$4/$3.meta
  mkdir -p $O/rows/$cn/$rep
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $J $(hostname -s) $cn $rep $name $grp \
    "$(grep -o 'wall [0-9.]*' $m | awk '{print $2}')" "$(grep -o 'exit [0-9-]*' $m | awk '{print $2}')" \
    "$(grep -o 'loadavg_before [0-9.]*' $m | awk '{print $2}')" "$(grep -o 'gpumem_peak_mib [0-9.?]*' $m | awk '{print $2}')" > $O/rows/$cn/$rep/$name.tsv
  cat $O/rows/$cn/$rep/$name.tsv >> $O/runs.tsv
}
partial() {
  [ -e $1/$2.log ] && [ ! -s $1/$2.meta ] || return 0
  local x; for x in log err time_v gpumem; do [ -e $1/$2.$x ] && mv $1/$2.$x $1/$2.$x.partial-$J; done
  if [ "$3" != "-" ]; then for x in $3.X $3.y $3.Zr $3.Zn $3.Zn.meta.json; do [ -e $x ] && mv $x $x.partial-$J; done; fi
  echo "$(date +%T) $2: interrupted run in $1 renamed *.partial-$J"
}
while IFS='|' read -r qpos T name; do
  [ -z "$name" ] && continue
  G=big_T${T}_${name}; d=$O/claims/$G
  mkdir $d 2>/dev/null || continue
  echo "$J $(hostname -s) $(date -Is)" > $d/by
  source $CONF; s=$(spec_of S$T)
  for rep in r1 r2 r3; do
    out=$O/S$T/$rep
    if [ $rep != r1 ]; then w=$(grep -o 'wall [0-9.]*' $O/S$T/r1/$name.meta 2>/dev/null | awk '{print $2}'); awk -v w=${w:-1e9} -v l=$REPEAT_BELOW_S 'BEGIN{exit !(w < l)}' || continue; fi
    partial $out $name -
    [ -s $out/$name.meta ] || { bash ${RP_SCRIPTS:-$B}/run_one.sh "$s" $name $DATA/$name.mat $out - < /dev/null; row S$T $rep $name $out $G; }
  done
  out=$O/S$T/verify; sold=$SOLROOT/S$T/verify; partial $out $name $sold/$name
  [ -s $out/$name.meta ] || { bash ${RP_SCRIPTS:-$B}/run_one.sh "$s" $name $DATA/$name.mat $out $sold < /dev/null; row S$T verify $name $out $G; }
  echo "$J $(date -Is)" > $d/done
  echo "$(date +%T) $G done: $(grep -o 'wall [0-9.]*' $O/S$T/r1/$name.meta | awk '{print $2}') s"
done < $QB
echo "bigmem: job $J done $(date -Is)"
