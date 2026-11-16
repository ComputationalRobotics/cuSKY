#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:30:00
#SBATCH -J cusky-zspt
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/zsp_test/slurm-%j.out
# The sparse-Z products on the GPU and the large-block GPU assembly (b26), on the instances that use BRISK's sparse-Z route.
# 1. probes (BRISK's path; the GPU result compared with BRISK's at the first products and at chosen assemblies);
# 2. the solves with the new paths on, against b24's measurement (results/zsp_measure/: same node type, 7 threads).
set -u
R=$HOME/cuSKY; O=$R/results/zsp_test; mkdir -p $O
TAG=${TAG:-b26}
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
BASE="CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_DENSE_LZ=0 CUSKY_PROF_DENSE=1"
nvidia-smi --query-gpu=name,pci.bus_id,memory.total --format=csv,noheader
run() {   # $1 label, $2 instance, $3 extra env, $4 timeout s
    echo "=== $1 $2 ($3) $(date +%T)"
    env $BASE $3 timeout ${4:-3000} $R/bin/cusky-$TAG $D/$2.dat-s -threads 7 -v -mixed 0 > $O/$1_$2.log 2> $O/$1_$2.err
    echo "exit $?"; grep -h "^time:\|^status:" $O/$1_$2.log; grep -h "sparse-Z probe\|asm probe" $O/$1_$2.log $O/$1_$2.err | head -40
    grep -h "cuSKY dense offload\|cuSKY GPU assembly:" $O/$1_$2.log | tail -3
}
if [ "${PROBE:-1}" = 1 ]; then
    run probe shmup5 "CUSKY_ZSP=1 CUSKY_ZSP_PROBE=16" 240
    run probe diamond_patch "CUSKY_ZSP=1 CUSKY_ZSP_PROBE=12 CUSKY_GPUASM_LARGEDIV=1 CUSKY_ASM_PROBE=1,2,10,25" 420
fi
for P in ${INST:-shmup5 diamond_patch}; do
    run zsp $P "CUSKY_ZSP=1"
done
echo ALLDONE
