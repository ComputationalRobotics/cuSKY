#!/bin/bash
#SBATCH -J smoke-recheck
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem 32G
#SBATCH -t 00:30:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/culorads_install/recheck-%j.out
# Re-checks the smoke test's cuLoRADS solutions with the fixed reader (empty primal_lp) and the dual rescaling from
# each run's log (--culorads-log); one run also with dual sign -1, to confirm the sign. usage: sbatch recheck_smoke.sbatch <smoke job id>
set -u
SJ=$1; R=$HOME/cuSKY; S=$R/results/plato75/culorads_install/smoke-$SJ; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions/smoke-$SJ
CAN=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical; PY="$HOME/cusky-bench-env/bin/python3 -I"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
mkdir -p $S/recheck
for f in $SOL/L5/r1/*.out.mat $SOL/L5/r2/*.out.mat $SOL/L8/r1/*.out.mat; do
  b=$(basename $f .out.mat); rk=$(basename $(dirname $f)); c=$(basename $(dirname $(dirname $f)))
  if [ $b = tiny ]; then p=$(grep -o '/n/[^ ]*examples/tiny.dat-s' $S/$c/$rk/tiny.meta | head -1); else p=$(ls $CAN/$b.dat-s $CAN/$b.mat 2>/dev/null | head -1); fi
  echo "-- $c $rk $b ($(basename $p))"
  $PY $R/tools/dimacs_check.py $p --culorads $f --culorads-log $S/$c/$rk/$b.log --out $S/recheck/${c}_${rk}_$b.json --no-hash 2>&1 | tail -3
done
echo "-- sign check: NH2- with dual sign -1"
$PY $R/tools/dimacs_check.py $CAN/NH2-.1A1.STO6G.r14.dat-s --culorads $SOL/L5/r1/NH2-.1A1.STO6G.r14.out.mat --culorads-log $S/L5/r1/NH2-.1A1.STO6G.r14.log --dual-sign -1 --no-hash 2>&1 | tail -2
echo "-- sign check: hamming_9_5_6 (.mat) L8 with dual sign -1"
$PY $R/tools/dimacs_check.py $CAN/hamming_9_5_6.mat --culorads $SOL/L8/r1/hamming_9_5_6.out.mat --culorads-log $S/L8/r1/hamming_9_5_6.log --dual-sign -1 --no-hash 2>&1 | tail -2
echo done
