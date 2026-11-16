#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 03:00:00
#SBATCH -J cusky-s3c4a
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage4a/slurm-%j.out
# (1) stage 3: b14's GPU assembly with route statistics and per-route GPU timings (CUSKY_ASM_TIMING) on NH4+ (free
#     variables, saddle mode: now allowed), neosfbr30e8 (slow heavy route), NH2; diamond_patch's statistics (probe, 120 s).
# (2) stage 4, first measurement: G60_mb with the dense-kernel profile (CUSKY_PROF_DENSE=1), BRISK's CPU dense algebra
#     (CUSKY_DENSE=0) against the GPU offload (CUSKY_DENSE=1), both with the GPU assembly, same binary and cores.
set -u
R=$HOME/cuSKY; B=$R/bin/cusky-b14; O3=$R/results/stage3c; O4=$R/results/stage4a
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O4/env.txt)
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; echo "cores $CORES"
for n in NH2-.1A1.STO6G.r14 NH4+.1A1.STO6GN.r18 neosfbr30e8; do
  CUSKY_GPUASM=1 CUSKY_ASM_TIMING=1 CUSKY_VERBOSE=1 NT=8 $R/bench/run_one.sh $B $n $O3/gasm
  echo "== $n"; grep -h -E "cuSKY GPU assembly" $O3/gasm/$n.log | head -8 | cut -c1-260
  grep -h "cuSKY asm timing" $O3/gasm/$n.log | awk '{for(i=1;i<=NF;i++){if($i=="light"){l+=$(i+1)} if($i=="heavy"){h+=$(i+1)} if($i=="dense"){d+=$(i+1)}}} END{printf "   GPU route totals: rows+light %.1f ms, heavy %.1f ms, dense %.1f ms\n", l, h, d}'
  grep -h -E "^Status|^status|^time:" $O3/gasm/$n.log | cut -c1-200
done
CUSKY_ASM_PROBE=1 CUSKY_VERBOSE=1 NT=8 CAP=120 $R/bench/run_one.sh $B diamond_patch $O3/probe
echo "== diamond_patch"; grep -h -E "cuSKY GPU assembly|cuSKY asm probe" $O3/probe/diamond_patch.log | head -5 | cut -c1-300
for v in 0 1; do
  CUSKY_GPUASM=1 CUSKY_PROF_DENSE=1 CUSKY_DENSE=$v NT=8 $R/bench/run_one.sh $B G60_mb $O4/dense$v
  echo "== G60_mb CUSKY_DENSE=$v"; grep -h -E "^Status|^status|^time:|DIMACS errors|cuSKY dense offload" $O4/dense$v/G60_mb.log | cut -c1-400
  grep -h "cuSKY profile" $O4/dense$v/G60_mb.log | head -24
done
echo ALLDONE
