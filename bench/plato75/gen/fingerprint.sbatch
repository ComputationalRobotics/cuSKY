#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=48G
#SBATCH -t 00:45:00
#SBATCH -J plato75-fingerprint
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/generated/fingerprint-%j.out
# Identity check of the regenerated prob_2_4_0 / prob_2_4_1 (and of the official DIMACS hamming_8_3_4.mat): BRISK 1.6.5
# (bin/brisk-ref-b6, the reference build) with 12 threads and default options, as on the PLATO page; its iteration
# table (objectives to 9 digits, residuals) is compared with PLATO's BRISK log of the same instance.
set -u
R=$HOME/cuSKY; O=$R/results/plato75/generated/fingerprint; mkdir -p $O
L=$R/results/plato75/source/plato_logs/BRISK
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
P=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/prob_2_4
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa
for spec in "prob_2_4_0|$P/prob_2_4_0/pro.mat" "prob_2_4_1|$P/prob_2_4_1/prob.dat-s" "hamming_8_3_4|$D/hamming_8_3_4.mat"; do
  n=${spec%%|*}; f=${spec#*|}
  echo "== $n ($f) $(date +%T)"
  $R/bin/brisk-ref-b6 $f -threads 12 > $O/$n.log 2> $O/$n.err; echo "exit $?"
  echo "-- ours:";  grep -E "^ +[0-9]+ +[-+]|Objective:|Status:|^Problem:" $O/$n.log | cut -c1-110
  echo "-- PLATO:"; grep -E "^ +[0-9]+ +[-+]|Objective:|Status:|^Problem:" $L/$n.bri | cut -c1-110
done
echo "done $(date -Is)"
