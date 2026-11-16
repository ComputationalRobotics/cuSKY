#!/bin/bash
# Second set of diagnostic runs of bench/plato75/diag_printed_vs_saved.py (CPU only), 2026-11-16
set -u
cd ~/cuSKY/results/plato75
CAN=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions
echo "diag2: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}"
for x in L4:r1:NH3_1-A1_STO-6GN10r16g1T2_5 L4:r1:Bex2_1_5 L4:r1:BH2_2A1_STO-6GN7r14g1T2 L4:r1:CH2_1A1_STO-6GN8r14g1T2 L8:r1:G60_mb L8:r1:foot L6:r1:shmup4 L4:r1:G48_mb L6:r1:neu2g L8:r1:neu3; do
  IFS=: read c r n <<< "$x"
  in=$CAN/$n.dat-s; [ -e "$in" ] || in=$CAN/$n.mat
  echo "=== $c $r $n"
  ~/cusky-bench-env/bin/python3 -I ~/cuSKY/bench/plato75/diag_printed_vs_saved.py $in $SOL/$c/$r/$n/$n.out.mat runs/$c/$r/$n.log 2>&1
done
echo "diag2: done $(date -Is)"
