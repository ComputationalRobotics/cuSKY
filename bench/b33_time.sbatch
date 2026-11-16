#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-b33t
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b33_time/slurm-%j.out
# b33 (cold start 6e10, per-thread timers, hardening) against b31 and BRISK's reference, round 2's best2s configuration,
# same node and cores: the instances the cold start or the timers touch.
set -u
R=$HOME/cuSKY; O=$R/results/b33_time; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CORES=$(python3 -I $R/bench/pick_cores.py 7 0 2>/dev/null)
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader; echo "cores $CORES"
C2="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
t() { grep -h -o '^time: total [0-9.]*' $1 2>/dev/null | awk '{print $3}'; }
st() { grep -h -o '^status: [A-Z ]*' $1 2>/dev/null | sed 's/status: //' | cut -c1-10; }
for name in biggs spar060-020-1_LS taha1b ros_2000 mater-6 chs_5000 BH2_2A1_STO-6GN7r14g1T2 CH2_1A1_STO-6GN8r14g1T2 NH2-.1A1.STO6G.r14 1et.2048 shmup4 vibra4 G48_mb buck5 hand foot rendl1_2000_1e-6 G40_mb tiger_texture; do
  NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/ref
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b31 $name $O/b31 -mixed 0
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b33 $name $O/b33 -mixed 0
  printf "%-28s ref %7s %-10s | b31 %7s %-10s | b33 %7s %-10s | %s\n" $name "$(t $O/ref/$name.log)" "$(st $O/ref/$name.log)" "$(t $O/b31/$name.log)" "$(st $O/b31/$name.log)" "$(t $O/b33/$name.log)" "$(st $O/b33/$name.log)" "$(grep -h -o 'cold start: [0-9]* call(s), [0-9.e+]* flops' $O/b33/$name.log | head -1); $(grep -h -o 'CUDA not started by this layer\|then CUDA started\|then another part started CUDA' $O/b33/$name.log | head -1)"
done
echo ALLDONE
