#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-cold
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b32_test/cold1e11-%j.out
# The cold start's threshold at 1e11 flops (CUSKY_DN_COLDFLOPS; b32's default 2e11): round 2's H200 runs offloaded at
# most 5.5e10 flops on the instances the GPU does not help (vibra4) and at least 2.2e11 on those it helps (buck5), so
# 1e11 sits in the gap with half the cold work. BRISK's reference, b31 and b32 at 1e11 (best2s), same node and cores.
set -u
R=$HOME/cuSKY; O=$R/results/b32_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CORES=$(python3 -I $R/bench/pick_cores.py 7 0 2>/dev/null)
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader; echo "cores $CORES"
C2="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
t() { grep -h -o '^time: total [0-9.]*' $1 2>/dev/null | awk '{print $3}'; }
st() { grep -h -o '^status: [A-Z ]*' $1 2>/dev/null | sed 's/status: //' | cut -c1-10; }
for name in hand foot rendl1_2000_1e-6 G40_mb tiger_texture buck5 vibra4 biggs BH2_2A1_STO-6GN7r14g1T2 G48_mb; do
  NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/c_ref
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b31 $name $O/c_b31 -mixed 0
  env $C2 CUSKY_DN_COLDFLOPS=1e11 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b32 $name $O/c_b32_1e11 -mixed 0
  printf "%-26s ref %7s %-10s | b31 %7s %-10s | b32@1e11 %7s %-10s | %s\n" $name "$(t $O/c_ref/$name.log)" "$(st $O/c_ref/$name.log)" "$(t $O/c_b31/$name.log)" "$(st $O/c_b31/$name.log)" "$(t $O/c_b32_1e11/$name.log)" "$(st $O/c_b32_1e11/$name.log)" "$(grep -h -o 'cold start: .*' $O/c_b32_1e11/$name.log | head -1 | cut -c1-110)"
done
echo ALLDONE
