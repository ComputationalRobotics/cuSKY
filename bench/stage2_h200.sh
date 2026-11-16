#!/bin/bash
# Stage 2 measurement on one H200 (run inside the allocation: srun --jobid=<id> --overlap -c <all> bash stage2_h200.sh).
# 0 device health check; 1 unit tests; 2 the largest-memory dry run at m = 90,020; 3 the real-iterate snapshot tests;
# 4 the timed runs, one instance at a time on 12 cores pinned to the GPU's NUMA node: brisk-ref (CPU reference),
#   cusky (BRISK's mixed-precision rule) and cusky -mixed 0 (FP64 only), interleaved per instance, repeats by size.
# Outputs: results/stage2_h200/{env.txt,unit.txt,dry.json,dry.txt,snap.csv,snap.txt,<variant>/r<k>/<name>.*}
set -u
R=$HOME/cuSKY; O=${OUT:-$R/results/stage2_h200}; TAG=${TAG:-b6}; NTH=${NTH:-12}
BIN_GPU=$R/bin/cusky-$TAG; BIN_REF=$R/bin/brisk-ref-${REFTAG:-b6}; BIN_TEST=$R/bin/test_backend-${TESTTAG:-b6}
mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 gcc/12.2.0-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
STEP=${STEP:-all}
if [ $STEP = all ] || [ $STEP = check ]; then
  { date -Is; hostname; nvidia-smi; nvidia-smi topo -m; lscpu | grep -E "Model name|NUMA"; free -g; ulimit -l; } > $O/env.txt 2>&1
  OMP_NUM_THREADS=8 $BIN_TEST unit > $O/unit.txt 2>&1; echo "unit: $(tail -1 $O/unit.txt)"
fi
if [ $STEP = all ] || [ $STEP = dry ]; then
  OMP_NUM_THREADS=16 CUSKY_VERBOSE=2 $BIN_TEST dry 90020 $O/dry.json > $O/dry.txt 2>&1; echo "dry: $(tail -1 $O/dry.txt)"
fi
if [ $STEP = all ] || [ $STEP = snap ]; then
  DD=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_dumps
  OMP_NUM_THREADS=12 SNAP_CSV=$O/snap.csv $BIN_TEST snap $(ls -d $DD/*/) > $O/snap.txt 2>&1; echo "snap: $(tail -1 $O/snap.txt)"
fi
if [ $STEP = all ] || [ $STEP = runs ]; then
  CORES=$(python3 -I $R/bench/pick_cores.py $NTH 0 2>> $O/env.txt); export CORES
  echo "cores $CORES" >> $O/env.txt
  # instances by CPU time (campaign): three repeats below 100 s, one above
  SMALL=${SMALL:-"rose15 yalsdp 1dc.1024 neosfbr25 reimer5 sensor_1000 taha1c fap09 swissroll theta12 inc_1200"}
  LARGE=${LARGE:-"theta102 neosfbr30e8 theta123"}
  run3() {   # $1 name, $2 repeat (the GPU variants first: if the allocation ends early, they are the scarce data)
    SOL=$([ $2 = 1 ] && echo 1 || echo 0) NT=$NTH CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $BIN_GPU $1 $O/gpu/r$2
    NT=$NTH CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $BIN_GPU $1 $O/gpu64/r$2 -mixed 0
    NT=$NTH CAP=3600 $R/bench/run_one.sh $BIN_REF $1 $O/ref/r$2
    echo "$(date +%T) $1 r$2: ref $(grep -m1 -o '^time: total [0-9.]*s' $O/ref/r$2/$1.log) gpu $(grep -m1 -o '^time: total [0-9.]*s' $O/gpu/r$2/$1.log) gpu64 $(grep -m1 -o '^time: total [0-9.]*s' $O/gpu64/r$2/$1.log)"
  }
  for name in $SMALL; do run3 $name 1; done
  for name in $LARGE; do run3 $name 1; done
  for k in ${REPEATS:-2 3}; do for name in $SMALL; do run3 $name $k; done; done
fi
if [ $STEP = gasm ]; then
  CORES=$(python3 -I $R/bench/pick_cores.py $NTH 0 2>> $O/env.txt); export CORES
  GASML=${GASM:-"NH3_1-A1_STO-6GN10r16g1T2_5 H3O+_1-A1_STO-6GN10r16g1T2_5 AlH_1-Sigma+_STO-6GN14r20g1T2_5"}
  for name in $GASML; do
    CUSKY_GPUASM=1 NT=$NTH CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $BIN_GPU $name $O/gasm/r1
    NT=$NTH CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $BIN_GPU $name $O/gpu/r1
    NT=$NTH CAP=3600 $R/bench/run_one.sh $BIN_REF $name $O/ref/r1
    echo "$(date +%T) $name: ref $(grep -m1 -o '^time: total [0-9.]*s' $O/ref/r1/$name.log) gpu $(grep -m1 -o '^time: total [0-9.]*s' $O/gpu/r1/$name.log) gasm $(grep -m1 -o '^time: total [0-9.]*s' $O/gasm/r1/$name.log)"
  done
fi
echo "stage2_h200 $STEP: done $(date -Is)"
