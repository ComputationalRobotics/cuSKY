#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 01:00:00
#SBATCH -J dimacs-regress
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/checker_tests/regression-%j.out
# The new checker (tools/dimacs_check.py) against the old one (tools/check_dimacs.py, results/plato_h200_final/check):
# its BRISK-normalized errors must equal the old Z-from-y errors; plus the two SeDuMi .mat instances.
set -u
PY=$HOME/cusky-bench-env/bin/python3; R=$HOME/cuSKY; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_final
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa; O=$R/results/plato75/checker_tests
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8
for n in trto4 theta12 hamming_8_3_4 vibra4 mater-6 neosfbr25 G48mc diamond_patch; do
  $PY -I $R/tools/dimacs_check.py $D/$n.dat-s --brisk $SOL/cand8/$n --out $O/cand8_$n.json --no-hash > /dev/null 2> $O/cand8_$n.err
  $PY -I - $O/cand8_$n.json $R/results/plato_h200_final/check/cand8/$n.json <<'PYEOF'
import json, sys
new, old = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
if "dimacs" not in new: print(sys.argv[1], "FAILED", new.get("reason")); sys.exit()
a, b = new["dimacs_brisk_norm"], old["dimacs_Z_from_y"]
rel = max(abs(x - y) / max(abs(x), abs(y), 1e-300) for x, y in zip(a, b))
print(f"{sys.argv[1].split('cand8_')[1][:-5]:16s} old/new BRISK-normalized max rel diff {rel:.1e}  CX {new['CX']:.12e} vs {old['CX']:.12e}  "
      f"official max {new.get('max_abs_dimacs_node3', new['max_abs_dimacs']):.2e} vs BRISK-norm max {new['max_abs_dimacs_brisk_norm']:.2e}  read {new['seconds_read']:.1f} s check {new['seconds_check']:.1f} s")
PYEOF
done
for n in hamming_9_5_6 torusg3-15; do for v in ref8 cand8; do
  $PY -I $R/tools/dimacs_check.py $D/$n.mat --brisk $SOL/$v/$n --out $O/${v}_$n.json --no-hash 2>&1 | sed "s/^/$v $n: /"
  grep -m1 "DIMACS errors" $R/results/plato_h200_final/$v/r1/$n.log | sed "s/^/   log: /"
done; done
echo done
