#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 02:00:00
#SBATCH -J plato75d-chkreg
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75_direct_ipm_native_z/checker_tests/hist_regression-%j.out
# Regression of the extended checker (tools/dimacs_check.py, 2026-11-18: native Z, fail-closed readers) on historical
# solutions: each result must equal the campaign's checks_final/ result in every field but the timings. A sample of
# cuSKY solutions (S8 verification runs: a SeDuMi .mat input, a max-cut X, a large dense block) and cuLoRADS runs (L5 r1,
# with the dual rescaling). Writes <out>/<config>/<name>.json; never overwrites results/plato75/.
set -u
R=$HOME/cuSKY
OUT=$R/results/plato75_direct_ipm_native_z/checker_tests/hist_regression
SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_solutions
CANON=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical
OLD=$R/results/plato75/checks_final
PY=$HOME/cusky-bench-env/bin/python3
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p $OUT/S8 $OUT/L5
echo "checker regression: $(date -Is) $(hostname) job ${SLURM_JOB_ID:-?}; checker sha256 $(sha256sum $R/tools/dimacs_check.py | cut -d' ' -f1)"
in_of() { ls $CANON/$1.dat-s $CANON/$1.mat 2>/dev/null | head -1; }
{
  for n in G48mc 1dc.1024 theta102 hamming_9_5_6 swissroll biomedP NH2- torusg3-15; do echo "brisk S8 $n"; done
  for n in theta102 hamming_9_5_6 G48mc NH2- 1dc.1024; do echo "culorads L5 $n"; done
} | xargs -P 4 -L 1 bash -c '
  kind=$0; c=$1; n=$2; in=$(ls '$CANON'/$n.dat-s '$CANON'/$n.mat 2>/dev/null | head -1)
  if [ $kind = brisk ]; then
    '$PY' -I '$R'/tools/dimacs_check.py "$in" --brisk '$SOL'/$c/verify/$n --out '$OUT'/$c/$n.json > '$OUT'/$c/$n.txt 2>&1
    old='$OLD'/$c/$n.json; new='$OUT'/$c/$n.json
  else
    x=$(ls '$SOL'/$c/r1/$n/*.out.mat | head -1)
    '$PY' -I '$R'/tools/dimacs_check.py "$in" --culorads "$x" --dual-sign 1 --culorads-log '$R'/results/plato75/runs/$c/r1/$n.log --out '$OUT'/$c/$n.r1.json > '$OUT'/$c/$n.r1.txt 2>&1
    old='$OLD'/$c/$n.r1.json; new='$OUT'/$c/$n.r1.json
  fi
  echo "$c $n: $('$PY' -I '$R'/bench/plato75_direct/compare_check_json.py $old $new)"'
echo ALLDONE
