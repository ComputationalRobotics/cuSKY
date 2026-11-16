#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=60G
#SBATCH -t 01:00:00
#SBATCH -J cusky-sample
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/sample_alh/slurm-%j.out
# Where does AlH's dense block algebra spend its time? BRISK's reference build on 12 cores, sampled by gdb every second.
set -u
R=$HOME/cuSKY; O=$R/results/sample_alh; B=$R/bin/brisk-ref-b6
F=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa/AlH_1-Sigma+_STO-6GN14r20g1T2_5.dat-s
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
$B $F -threads 12 -v > $O/alh.log 2>&1 &
PID=$!
sleep 5
$R/tools/stack_sample.sh $PID 600 0.5 $O/stacks.txt
wait $PID
grep -h "^time:" $O/alh.log
echo "samples: $(grep -c '^=== sample' $O/stacks.txt)"
echo ALLDONE
