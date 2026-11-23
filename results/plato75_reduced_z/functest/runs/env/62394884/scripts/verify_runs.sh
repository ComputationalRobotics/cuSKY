#!/bin/bash
# 2026-11-20 (the reduced-problem check, build d9): bench/plato75_direct/verify_runs.sh with its own run_one.sh (which
# sets CUSKY_ZREDUCED) and three more columns: the reduced export (problem written, its self-check, native Z~ written).
# Verification runs only (one run per (configuration, instance), writing X, y, the native Z with its metadata and the
# reconstructed Z), for the PSD-lifted native-Z experiment (2026-11-18): the H200 pilot and the regression of the 55
# instances whose native Z the previous build already exported (the brief's test 12). Same protocol as a campaign's
# verification run (bench/plato75_direct/run_one.sh: 12 pinned cores, -timelimit 3600, outer limit 4500 s, the
# configuration's environment and flags from the conf file). With a reference (the previous campaign's solutions and
# logs), every run is compared with it:
#   log      bench/compare_logs.py (the solve's lines: iterations, residuals, status; timings excluded);
#   X, y, Zr bitwise (cmp): the returned point and C - A'y;
#   Zn       bitwise (cmp) when the reference had a native Z (the regression's question: unchanged), else "new";
#   meta     the reference's and the new metadata's availability and source point.
# Work is claimed per item (atomic mkdir in <runs>/claims/<config>/<instance>), so several jobs share a queue.
# usage (in a job): verify_runs.sh   with VR_QUEUE (lines "config|instance|input"), VR_RUNS, VR_SOLROOT, VR_CONF and
#   optionally VR_REF_SOL, VR_REF_RUNS (the reference's solution root and runs root: <root>/<config>/verify/<instance>.*)
set -u
R=$HOME/cuSKY; B=$R/bench/plato75_reduced
Q=$VR_QUEUE; O=$VR_RUNS; SOLROOT=$VR_SOLROOT; CONF=$VR_CONF; REFS=${VR_REF_SOL:-}; REFR=${VR_REF_RUNS:-}
mkdir -p $O $O/claims $O/env
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
source $CONF
J=${SLURM_JOB_ID:-local}; E=$O/env/$J; mkdir -p $E
PY=$HOME/cusky-bench-env/bin/python3
echo "verify_runs: job $J start $(date -Is) on $(hostname); queue $Q; runs $O; solutions $SOLROOT; reference ${REFS:-none}; build cusky-$CUSKY_TAG"
{ date -Is; hostname; uname -r; nvidia-smi
  nvidia-smi --query-gpu=index,name,uuid,pci.bus_id,memory.total,driver_version --format=csv
  lscpu | head -20; free -g; cat /proc/loadavg; echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-}"
  echo "SLURM: job $J partition ${SLURM_JOB_PARTITION:-?} gpus ${SLURM_JOB_GPUS:-?} cpus ${SLURM_CPUS_ON_NODE:-?} node ${SLURMD_NODENAME:-?}"
  echo "cuSKY: $R/bin/cusky-$CUSKY_TAG sha256 $(sha256sum $R/bin/cusky-$CUSKY_TAG | cut -d' ' -f1)"
  echo "repository: $(git -C $R rev-parse HEAD 2>/dev/null) ($(git -C $R status --porcelain 2>/dev/null | wc -l) uncommitted paths)"
  echo "== conf"; cat $CONF; echo "== queue"; cat $Q; echo "== VR_* environment"; env | grep '^VR_'
} > $E/env.txt 2>&1
OMP_NUM_THREADS=8 $R/bin/test_backend-$TESTTAG unit > $E/unit.txt 2>&1
grep -q "unit: 0 failure(s)" $E/unit.txt || { echo "verify_runs: GPU unit tests failed (faulty device?): stopping"; tail -5 $E/unit.txt; exit 3; }
CORES=$(python3 -I $R/bench/pick_cores.py $NT 0 2>> $E/env.txt); export CORES; echo "cores $CORES" >> $E/env.txt
export CUSKY_TAG SOLVER_LIMIT_S WALL_LIMIT_S NT
$R/bin/init_bench 1 > $E/init_bench.txt 2>&1
mkdir -p $E/warm
bash ${VR_SCRIPTS:-$B}/run_one.sh "W|cusky|warm-up||-mixed 0" tiny $R/third_party/brisk-1.6.5/examples/control1.dat-s $E/warm/cusky - < /dev/null
[ -s $O/verify.tsv ] || printf "date\tjob\tnode\tconfig\tinstance\twall_s\texit\tlog\tX\ty\tZr\tZn\tref_native\tnew_native\tref_source\tnew_source\tred_problem\tred_selfcheck\tred_z\n" > $O/verify.tsv
cmpf() { if [ ! -e "$1" ] || [ ! -e "$2" ]; then echo missing; elif cmp -s "$1" "$2"; then echo identical; else echo differ; fi; }
mj() { $PY -I -c "import json,sys
try: m=json.load(open(sys.argv[1])); print(str(m.get('native_z_available')) + '\t' + str((m.get('source') or {}).get('point')))
except Exception as e: print('none\tnone')" "$1"; }
rj() { $PY -I -c "import json,sys
try:
    m=json.load(open(sys.argv[1])); p=m['problem']; sc=p.get('self_check') or {}
    print(str(p.get('written')) + '\t' + str(sc.get('entries_not_bitwise')) + '/' + str(sc.get('rhs_not_bitwise')) + '\t' + str((m.get('z') or {}).get('written')))
except Exception as e: print('none\tnone\tnone')" "$1"; }
n=0
while IFS='|' read -r cn name input; do
  [ -z "$name" ] && continue
  d=$O/claims/$cn/$name; mkdir -p $O/claims/$cn
  mkdir $d 2>/dev/null || continue
  echo "$J $(hostname -s) $(date -Is)" > $d/by
  source $CONF
  s=$(printf '%s\n' "$CONFIGS" | grep "^$cn|")
  [ -n "$s" ] || { echo "verify_runs: no configuration $cn"; continue; }
  out=$O/$cn/verify; sold=$SOLROOT/$cn/verify; mkdir -p $out $sold
  bash ${VR_SCRIPTS:-$B}/run_one.sh "$s" $name $input $out $sold < /dev/null
  w=$(grep -o 'wall [0-9.]*' $out/$name.meta | awk '{print $2}'); rc=$(grep -o 'exit [0-9-]*' $out/$name.meta | awk '{print $2}')
  lg=-; cx=-; cy=-; cr=-; cz=-; rm_="-	-"
  if [ -n "$REFS" ]; then
    rs=$REFS/$cn/verify/$name; rl=$REFR/$cn/verify/$name.log
    lg=$($PY -I $R/bench/compare_logs.py $rl $out/$name.log 2>&1 | head -1 | cut -c1-60)
    cx=$(cmpf $rs.X $sold/$name.X); cy=$(cmpf $rs.y $sold/$name.y); cr=$(cmpf $rs.Zr $sold/$name.Zr)
    if [ -e $rs.Zn ]; then cz=$(cmpf $rs.Zn $sold/$name.Zn); else cz=new; fi
    rm_=$(mj $rs.Zn.meta.json)
  fi
  nm_=$(mj $sold/$name.Zn.meta.json); rr_=$(rj $sold/$name.red.meta.json)
  # (2026-11-18: one file per item, then a copy into the shared table: concurrent appends over NFS from several nodes
  # lost 4 of 300 rows of the final verification's table; rebuild_verify_tsv.sh rebuilds it from the files)
  mkdir -p $O/rows/$cn
  printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$(date +%T)" $J $(hostname -s) $cn $name $w $rc "$lg" $cx $cy $cr $cz \
    "$(echo "$rm_" | cut -f1)" "$(echo "$nm_" | cut -f1)" "$(echo "$rm_" | cut -f2)" "$(echo "$nm_" | cut -f2)" "$rr_" > $O/rows/$cn/$name.tsv
  cat $O/rows/$cn/$name.tsv >> $O/verify.tsv
  echo "$J $(date -Is)" > $d/done
  n=$((n + 1))
  echo "$(date +%T) $cn $name: $w s, exit $rc; log $lg; X $cx y $cy Zr $cr Zn $cz; native $(echo "$nm_" | cut -f1); reduced $rr_"
done < $Q
echo "verify_runs: job $J done $(date -Is) ($n items)"
