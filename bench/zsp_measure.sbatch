#!/bin/bash
#SBATCH -p gpu_test
#SBATCH --gres=gpu:1
#SBATCH -c 8
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-zspm
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/zsp_measure/slurm-%j.out
# Where do the sparse-Z instances spend their iterations? b24 (= b22 + scope timers on the sparse-Z routines; the Lanczos
# offload off, as b22) in the H200 campaign's candidate configuration, 7 threads, BRISK's loop-phase timers (BRISK_ZTIME).
set -u
R=$HOME/cuSKY; O=$R/results/zsp_measure; mkdir -p $O
source /etc/profile.d/lmod.sh 2>/dev/null; module load cuda/12.9.1-fasrc01 >/dev/null 2>&1
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
export OMP_NUM_THREADS=7 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
export CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_DENSE_LZ=0
export CUSKY_PROF_DENSE=1 BRISK_ZTIME=1 BRISK_HSDASMDBG=1
nvidia-smi --query-gpu=name,pci.bus_id,memory.total --format=csv,noheader
[ -n "${STATS:-1}" ] && for P in diamond_patch; do ~/cuadmm-analysis-env/bin/python3 -I $R/tools/sdpa_stats.py $D/$P.dat-s; done
for P in ${INST:-shmup5 diamond_patch}; do
    /usr/bin/time -v $R/bin/cusky-b24 $D/$P.dat-s -threads 7 -v -mixed 0 > $O/$P.log 2> $O/$P.err
    echo "$P exit $?"; grep -h "^time:" $O/$P.log; grep -h "loop phases" $O/$P.err
done
echo ALLDONE
