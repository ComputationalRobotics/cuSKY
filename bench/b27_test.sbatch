#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=62G
#SBATCH -t 02:00:00
#SBATCH -J cusky-b27t
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/b27_test/slurm-%j.out
# b27 on one A100 node, 7 threads: the large-block assembly with the light-heavy pairs from the heavy side (probe), the
# sparse-Z products, the end phase's and the postsolve's direct LAPACK calls on the GPU, the Lanczos operator (b23), and
# the matrix-free attempt's rule priced with the device (CUSKY_MFTRY_GPU, a policy option, reported separately).
set -u
R=$HOME/cuSKY; O=$R/results/b27_test; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
CAND="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_PROF_DENSE=1"
nvidia-smi --query-gpu=name,pci.bus_id,memory.total --format=csv,noheader
run() {   # $1 label, $2 binary tag, $3 instance, $4 extra env, $5 timeout s, $6 extra flags
    echo "=== $1 $3 ($2: $4 ${6:-}) $(date +%T)"
    env $CAND $4 timeout ${5:-3000} $R/bin/cusky-$2 $D/$3.dat-s -threads 7 -v -mixed 0 ${6:-} > $O/$1_$3.log 2> $O/$1_$3.err
    echo "exit $?"; grep -h "^time:\|^status:" $O/$1_$3.log; grep -h "asm probe\|matrix-free\|cuSKY: no matrix" $O/$1_$3.log | head -8
    grep -h "cuSKY dense offload\|cuSKY GPU assembly:" $O/$1_$3.log | tail -2
}
# 1. the large-block assembly against BRISK's (the solve's assembly on the CPU: threshold back to 5e10)
run probe b27 diamond_patch "CUSKY_ZSP=1 CUSKY_DENSE_LZ=0 CUSKY_GPUASM_LARGEDIV=1 CUSKY_ASM_PROBE=1,2,10,25 CUSKY_ASM_TIMING=1 CUSKY_VERBOSE=1" 200
grep -h "asm timing\|GPU assembly: block" $O/probe_diamond_patch.log | head -6
# 2. everything on (b27), against b24 (= the H200 campaign's candidate b22 + timers) on the same node
for P in diamond_patch biomedP shmup5; do
    run new b27 $P "CUSKY_ZSP=1"
    run old b24 $P "CUSKY_DENSE_LZ=0"
done
# 3. the policy option on theta12 (the attempt runs and fails under BRISK's rule)
run pol0 b27 theta12 "CUSKY_ZSP=1"
run pol1 b27 theta12 "CUSKY_ZSP=1 CUSKY_MFTRY_GPU=1"
echo ALLDONE
