#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 01:00:00
#SBATCH -J cusky-hard
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/harden_b33/slurm-%j.out
# Stage 5 hardening of the round-2 paths (b33), A100 node, 7 cores, round 2's best2s configuration:
#  1. unit tests (bin/test_backend-b33)
#  2. no device visible (CUDA_VISIBLE_DEVICES=""): every log identical to BRISK's reference, on instances that take the
#     dense offload, the Lanczos operator, the sparse-Z products, the GPU assembly and the end phase when a device exists
#  3. CUSKY_DN_INJECT=k: the k-th device operation of the dense offload fails (any kind, the Lanczos operator included):
#     the run must finish with BRISK's status or better, through BRISK's CPU code
#  4. CUSKY_ASM_INJECT=k: the k-th block assembly on the device fails: BRISK's CPU assembly from there on
#  5. one injected run again: identical (the injection is deterministic)
set -u
R=$HOME/cuSKY; O=$R/results/harden_b33; B=$R/bin/cusky-b33
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
export LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CORES=$(python3 -I $R/bench/pick_cores.py 7 0 2>/dev/null)
nvidia-smi --query-gpu=name,pci.bus_id --format=csv,noheader; echo "cores $CORES"
OMP_NUM_THREADS=8 $R/bin/test_backend-b33 unit > $O/unit.txt 2>&1; echo "1. $(grep -h 'unit:' $O/unit.txt | tail -1)"
C2="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000"
cmp() { python3 -I $R/bench/compare_result.py $1 $2 2>&1 | cut -c1-200; }
for name in biggs hand vibra4 G40_mb rendl1_2000_1e-6 foot trto5 NH3_1-A1_STO-6GN10r16g1T2_5 inc_1200; do
  NT=7 CAP=1800 $R/bench/run_one.sh $R/bin/brisk-ref-b6 $name $O/ref
  env $C2 CUDA_VISIBLE_DEVICES= NT=7 CAP=1800 $R/bench/run_one.sh $B $name $O/nodev -mixed 0
  echo "2. $name no device vs ref: $(python3 -I $R/bench/compare_logs.py $O/ref/$name.log $O/nodev/$name.log | head -3)"
done
inj() {   # $1 instance, $2 variable, $3 k, $4 out subdir
  env $C2 $2=$3 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B $1 $O/$4 -mixed 0
  echo "   $1 $2=$3: $(cmp $O/ref/$1.log $O/$4/$1.log)"
  grep -h -E "injected|off \(|device failure|CPU operator" $O/$4/$1.err $O/$4/$1.log 2>/dev/null | sort | uniq -c | head -4 | sed 's/^/      /'
}
echo "3. dense offload failures"
inj G40_mb CUSKY_DN_INJECT 1 dn1
inj G40_mb CUSKY_DN_INJECT 40 dn40
inj G40_mb CUSKY_DN_INJECT 400 dn400
inj hand CUSKY_DN_INJECT 100 dn100
inj rendl1_2000_1e-6 CUSKY_DN_INJECT 250 dn250
inj trto5 CUSKY_DN_INJECT 150 dn150
inj inc_1200 CUSKY_DN_INJECT 300 dn300
echo "4. GPU assembly failures"
inj NH3_1-A1_STO-6GN10r16g1T2_5 CUSKY_ASM_INJECT 1 asm1
inj NH3_1-A1_STO-6GN10r16g1T2_5 CUSKY_ASM_INJECT 8 asm8
echo "5. repeat"
env $C2 CUSKY_DN_INJECT=400 NT=7 CAP=1800 CUSKY_VERBOSE=1 $R/bench/run_one.sh $B G40_mb $O/dn400_rep -mixed 0
echo "   G40_mb CUSKY_DN_INJECT=400 again: $(python3 -I $R/bench/compare_logs.py $O/dn400/G40_mb.log $O/dn400_rep/G40_mb.log | head -2)"
echo ALLDONE
