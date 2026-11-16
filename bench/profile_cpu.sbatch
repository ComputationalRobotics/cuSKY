#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=96G
#SBATCH -t 02:30:00
#SBATCH -J cusky-prof
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage1_profile/slurm-%j.out
# Stage 1 profile of BRISK's CPU path (cuSKY with CUSKY_GPU=0, whose numerics equal BRISK's): the scope timers split
# the end phase (polishes, augmented-system end phase, double-double endgame) and the presolve/postsolve routines.
# BRISK -v (verbosity 2, run_one.sh) adds BRISK's own timings of these phases. One run at a time on the job's 12 cores.
set -u
R=$HOME/cuSKY; O=$R/results/stage1_profile
for name in foot tiger_texture shmup5 G60_mb diamond_patch biomedP; do
  CUSKY_GPU=0 NT=12 CAP=3600 $R/bench/run_one.sh $R/bin/cusky-b6 $name $O/v2
  echo "== $name: $(grep -m1 '^time:' $O/v2/$name.log)"
  grep "cuSKY profile" $O/v2/$name.log | head -14
done
echo ALLDONE
