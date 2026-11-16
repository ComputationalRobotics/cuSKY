#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 02:30:00
#SBATCH -J cusky-policy
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/policy_a100/slurm-%j.out
# POLICY EXPERIMENTS (not the unchanged-policy baseline; PLAN.md section 1): each BRISK option against cuSKY's baseline
# on the same node and the same 8 pinned cores (A100, gpu_test).
#   -mftry 0    no automatic matrix-free first attempt (theta12, theta102, neosfbr30e8: 9.5-44 s on the CPU)
#   -nodd       no double-double endgame and no augmented-system end phase (biomedP: aug_endgame 271 s)
#   -nopolishx  no X-metric polish of the returned point (diamond_patch: polish_xmetric 80 s)
set -u
R=$HOME/cuSKY; O=$R/results/policy_a100; B=$R/bin/cusky-b6
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O/env.txt)
nvidia-smi --query-gpu=name --format=csv,noheader; echo "cores $CORES"
pair() {   # $1 name, $2 tag, $3... the option
  local n=$1 tag=$2; shift 2
  NT=8 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/base
  NT=8 CAP=3600 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $n $O/$tag "$@"
  echo "$n $tag: $(python3 -I $R/bench/compare_result.py $O/base/$n.log $O/$tag/$n.log)"
}
pair theta12 mftry0 -mftry 0
pair theta102 mftry0 -mftry 0
pair neosfbr30e8 mftry0 -mftry 0
pair diamond_patch nopolishx -nopolishx
pair biomedP nodd -nodd
echo ALLDONE
