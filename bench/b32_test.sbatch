#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:30:00
#SBATCH -J cusky-b32
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b32_test/slurm-%j.out
# b32 (per-thread scope timers; the dense offload's cold start, CUSKY_DN_COLDFLOPS) against b31 and BRISK's reference,
# in round 2's best2s configuration, on the instances that lost time on the H200 (CUDA start-up, timer locks) and on
# some that gained (to see that nothing is lost), same node, cores and inputs. Then b32 again on three (determinism).
set -u
R=$HOME/cuSKY; O=$R/results/b32_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CORES=$(python3 -I $R/bench/pick_cores.py 7 0 2>/dev/null)
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader; echo "cores $CORES"
OMP_NUM_THREADS=8 $R/bin/test_backend-b32 unit > $O/unit.txt 2>&1; grep -h "unit:" $O/unit.txt | tail -1
C2="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
t() { grep -h -o '^time: total [0-9.]*' $1 2>/dev/null | awk '{print $3}'; }
st() { grep -h -o '^status: [A-Z ]*' $1 2>/dev/null | sed 's/status: //' | cut -c1-10; }
for name in ${INST:-biggs spar060-020-1_LS taha1b e_moment_stable_17_0.5_2_2 ros_2000 mater-6 chs_5000 Bst_jcbpaf2 NH2-.1A1.STO6G.r14 BH2_2A1_STO-6GN7r14g1T2 CH2_1A1_STO-6GN8r14g1T2 1et.2048 shmup4 hand foot rendl1_2000_1e-6 G40_mb shmup5}; do
  NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/ref
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b31 $name $O/b31 -mixed 0
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b32 $name $O/b32 -mixed 0
  printf "%-32s ref %7s %-10s | b31 %7s %-10s | b32 %7s %-10s | %s\n" $name "$(t $O/ref/$name.log)" "$(st $O/ref/$name.log)" "$(t $O/b31/$name.log)" "$(st $O/b31/$name.log)" "$(t $O/b32/$name.log)" "$(st $O/b32/$name.log)" "$(grep -h -o 'cold start: .*' $O/b32/$name.log | head -1 | cut -c1-120)"
done
for name in biggs NH2-.1A1.STO6G.r14 shmup4; do
  env $C2 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $R/bin/cusky-b32 $name $O/b32_rep -mixed 0
  echo "repeat $name: $(python3 -I $R/bench/compare_logs.py $O/b32/$name.log $O/b32_rep/$name.log 2>&1 | tail -1)"
done
echo ALLDONE
