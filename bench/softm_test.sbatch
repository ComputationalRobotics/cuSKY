#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:30:00
#SBATCH -J cusky-softm
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/softm_test/slurm-%j.out
# The dispatch of small Schur complements (b30, CUSKY_GPU_SOFTM=3000) on the PLATO instances of order 1,000-3,000: the
# round-2 configuration with and without the rule, and BRISK's reference, on the same node, cores and inputs.
set -u
R=$HOME/cuSKY; O=$R/results/softm_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export CORES=$(python3 -I $R/bench/pick_cores.py 7 0 2>/dev/null)
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader; echo "cores $CORES"
C2="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1"
for name in ${INST:-e_moment_stable_17_0.5_2_2 biggs spar060-020-1_LS taha1b vibra4 hand BH2_2A1_STO-6GN7r14g1T2 CH2_1A1_STO-6GN8r14g1T2 NH2-.1A1.STO6G.r14 tiger_texture G40_mb rendl1_2000_1e-6 foot H3O+_1-A1_STO-6GN10r16g1T2_5 NH3_1-A1_STO-6GN10r16g1T2_5 buck5}; do
  NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/ref
  env $C2 NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/cusky-b30 $name $O/r2 -mixed 0
  env $C2 CUSKY_GPU_SOFTM=3000 NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/cusky-b30 $name $O/r2soft -mixed 0
  t() { grep -h -o '^time: total [0-9.]*' $1 | awk '{print $3}'; }
  st() { grep -h -o '^status: [A-Z ]*' $1 | sed 's/status: //' | cut -c1-12; }
  printf "%-34s ref %7s %-12s | r2 %7s %-12s | r2soft %7s %-12s | %s\n" $name $(t $O/ref/$name.log) "$(st $O/ref/$name.log)" $(t $O/r2/$name.log) "$(st $O/r2/$name.log)" $(t $O/r2soft/$name.log) "$(st $O/r2soft/$name.log)" "$(grep -h -o 'CUSKY_GPU_SOFTM = [0-9]*) [a-z ]*' $O/r2soft/$name.log | head -1)"
done
echo ALLDONE
