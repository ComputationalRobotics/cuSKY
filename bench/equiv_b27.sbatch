#!/bin/bash
#SBATCH -p test
#SBATCH -c 48
#SBATCH --mem=180G
#SBATCH -t 03:00:00
#SBATCH -J cusky-eq27
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/equiv_b27/slurm-%j.out
# b27's CPU path against BRISK's reference on a CPU node: the counting sort in presolve's sp_from_entries (on by default
# in the cuSKY build) must leave every log identical apart from times. Three runs at once (12 cores each):
#   ref = bin/brisk-ref-b6, sort = cusky-b27 with CUSKY_GPU=0 (CUSKY_DENSE and CUSKY_GPUASM unset), qsort = the same with
#   CUSKY_SORT=0. Instances: biomedP (facial reduction rebuilds its matrices), shmup5 (symmetry reduction) and earlier
#   equivalence instances.
set -u
R=$HOME/cuSKY; OUT=$R/results/equiv_b27; B=${B:-b27}
C0=$($R/bench/cpuset.sh 12 0); C1=$($R/bench/cpuset.sh 12 1); C2=$($R/bench/cpuset.sh 12 2)
echo "core groups: [$C0] [$C1] [$C2]"
for name in ${INST:-biomedP shmup5 rose15 hand neu2c yalsdp mater-6}; do
  CORES=$C0 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $OUT/ref &
  CORES=$C1 CUSKY_GPU=0 $R/bench/run_one.sh $R/bin/cusky-$B $name $OUT/sort &
  CORES=$C2 CUSKY_GPU=0 CUSKY_SORT=0 $R/bench/run_one.sh $R/bin/cusky-$B $name $OUT/qsort &
  wait
  for v in sort qsort; do echo "$name ref vs $v: $(python3 -I $R/bench/compare_logs.py $OUT/ref/$name.log $OUT/$v/$name.log | head -3)"; done
  for v in ref sort qsort; do echo "   $v: $(grep -h '^time:' $OUT/$v/$name.log | cut -c1-80) | $(grep -h 'cuSKY profile: facial_reduction' $OUT/$v/$name.log | cut -c1-70)"; done
done
echo ALLDONE
