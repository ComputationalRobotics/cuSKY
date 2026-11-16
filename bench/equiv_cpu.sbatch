#!/bin/bash
#SBATCH -p test
#SBATCH -c 48
#SBATCH --mem=180G
#SBATCH -t 02:00:00
#SBATCH -J cusky-equiv
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage1_equiv/slurm-%j.out
# Stage 1, build check on a CPU node (no GPU): for each instance, four builds at once (12 cores each):
#   campaign = the binary of the 2026-11-11 CPU campaign, ref = bin/brisk-ref (pristine source, this build),
#   cusky0 = bin/cusky with CUSKY_GPU=0, cuskyF = bin/cusky with CUSKY_GPU=1 on a node without a GPU (must fall back).
set -u
R=$HOME/cuSKY; OUT=$R/results/stage1_equiv
CAMP=$HOME/cuadmm-experiments/2026-11-10_brisk_mfipm/bin/brisk-1.6.5
C0=$($R/bench/cpuset.sh 12 0); C1=$($R/bench/cpuset.sh 12 1); C2=$($R/bench/cpuset.sh 12 2); C3=$($R/bench/cpuset.sh 12 3)
echo "core groups: [$C0] [$C1] [$C2] [$C3]"
for name in rose15 taha1a mater-6 yalsdp neu2c vibra4 1dc.1024 hand G40_mb theta12; do
  CORES=$C0  $R/bench/run_one.sh $CAMP $name $OUT/campaign &
  CORES=$C1 $R/bench/run_one.sh $R/bin/brisk-ref $name $OUT/ref &
  CORES=$C2 CUSKY_GPU=0 $R/bench/run_one.sh $R/bin/cusky $name $OUT/cusky0 &
  CORES=$C3 CUSKY_GPU=1 $R/bench/run_one.sh $R/bin/cusky $name $OUT/cuskyF &
  wait
  for v in ref cusky0 cuskyF; do echo "$name campaign vs $v: $(python3 -I $R/bench/compare_logs.py $OUT/campaign/$name.log $OUT/$v/$name.log | head -3)"; done
done
echo ALLDONE
