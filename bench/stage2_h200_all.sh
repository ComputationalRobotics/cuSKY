#!/bin/bash
# The whole H200 session in priority order (an allocation may be short): health check and unit tests; the
# largest-memory dry run at m = 90,020; theta123 (GPU, GPU FP64, then the CPU reference); the other stage-2 instances
# once; their repeats; the snapshot tests. Run as: srun --jobid=<id> --overlap -c <all cores> bash stage2_h200_all.sh
R=$HOME/cuSKY; S=$R/bench/stage2_h200.sh
export TAG=b10 REFTAG=b6 TESTTAG=b6      # cusky-b10 = b6 plus the stage-3 code, inactive unless CUSKY_GPUASM is set
SMALL11="rose15 yalsdp 1dc.1024 neosfbr25 reimer5 sensor_1000 taha1c fap09 swissroll theta12 inc_1200"
STEP=check bash $S
grep -q "unit: 0 failure(s)" $R/results/stage2_h200/unit.txt || { echo "stage2_h200_all: unit tests failed on this GPU (faulty device?): stopping"; tail -5 $R/results/stage2_h200/unit.txt; exit 3; }
STEP=dry bash $S
STEP=runs SMALL=" " LARGE="theta123" REPEATS=" " bash $S
STEP=runs SMALL="$SMALL11" LARGE="theta102 neosfbr30e8" REPEATS="2 3" bash $S
STEP=gasm bash $S
STEP=snap bash $S
echo "stage2_h200_all: done $(date -Is)"
