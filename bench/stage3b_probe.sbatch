#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:30:00
#SBATCH -J cusky-probe3b
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/stage3b_probe/slurm-%j.out
# Stage 3 completion: the in-place probe (CUSKY_ASM_PROBE) on the instances the b11 routes newly cover: LP blocks
# (NH4+, NH2, vibra5, trto5, buck5, fap09, reimer5), dense constraints (neosfbr30e8, neosfbr25, biomedP, G60_mb), both
# (inc_1200), and a plain block of order 5,477 (diamond_patch). Assemblies 1, 4 and 8, then the solve stops at 300 s:
# only the probes' comparisons and times are wanted here.
set -u
R=$HOME/cuSKY; O=$R/results/stage3b_probe; B=$R/bin/cusky-b11
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 8 0 2>> $O/env.txt)
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; echo "cores $CORES"
for n in NH4+.1A1.STO6GN.r18 NH2-.1A1.STO6G.r14 neosfbr30e8 neosfbr25 inc_1200 G60_mb biomedP diamond_patch fap09 reimer5 vibra5 trto5 buck5; do
  CUSKY_ASM_PROBE=1,4,8 CUSKY_VERBOSE=1 NT=8 CAP=300 $R/bench/run_one.sh $B $n $O
  echo "== $n"; grep -h -E "cuSKY asm probe|cuSKY GPU assembly" $O/$n.log | cut -c1-330
done
echo ALLDONE
