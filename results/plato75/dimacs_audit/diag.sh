#!/bin/bash
# Diagnostic runs of bench/plato75/diag_printed_vs_saved.py (CPU only), 2026-11-16
set -u
cd ~/cuSKY/results/plato75
CAN=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions
echo "diag: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}"
for x in L6:r1:G40_mb L5:r1:G40_mb L4:r1:NH3_1-A1_STO-6GN10r16g1T2_5 L4:r1:Bex2_1_5 L8:r1:1tc.2048 L8:r1:hand L4:r1:swissroll L8:r1:prob_2_4_1; do
  IFS=: read c r n <<< "$x"
  echo "=== $c $r $n"
  ~/cusky-bench-env/bin/python3 -I ~/cuSKY/bench/plato75/diag_printed_vs_saved.py $CAN/$n.dat-s $SOL/$c/$r/$n/$n.out.mat runs/$c/$r/$n.log 2>&1
done
echo "diag: done $(date -Is)"
