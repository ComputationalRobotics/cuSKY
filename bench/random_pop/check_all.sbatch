#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=120G
#SBATCH -t 06:00:00
#SBATCH -J randpop-check
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/random_pop/logs/check-%j.out
# The independent checks of every saved solution of the random-POP benchmark (CPU only, numpy/scipy, no solver code):
#   tools/dimacs_check.py: node3's six DIMACS errors with Z := C - A*(y) (the primary, convention-matched check for both
#     solvers) and, for cuSKY, also with its native (PSD-lifted) Z when exported (key native_z; a separate diagnostic);
#     cuLoRADS's saved dual is unscaled by the exact power of ten its log identifies (--culorads-log);
#   bench/random_pop/tightness.py: the moment matrix's eigenvalues and rank, x_hat and f(x_hat), the objectives in the
#     polynomial's convention.
# cuSKY: the verification run's files <SOL>/S<T>/verify/<name>.{X,y,Zr,Zn,Zn.meta.json}; cuLoRADS: every run's
# <SOL>/L<T>/<rep>/<name>/<name>.out.mat. Results: <CHECKS>/<config>/<rep>/<name>.{json,txt} and <TIGHT>/... .
# Only finished runs (their .meta exists); existing results are kept (skipped). Eight at a time.
# usage: sbatch check_all.sbatch      (RP_SOLROOT, RP_RUNS, RP_CHECKS, RP_TIGHT override the directories)
set -u
R=$HOME/cuSKY
SOL=${RP_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions}
RUNS=${RP_RUNS:-$R/results/random_pop/runs}
O=${RP_CHECKS:-$R/results/random_pop/checks}
T=${RP_TIGHT:-$R/results/random_pop/tightness}
DATA=${RP_DATA:-$HOME/cuadmm-data/random_pop/mat}
PY=$HOME/cusky-bench-env/bin/python3
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
mkdir -p $O $T
echo "checks (random POP): solutions $SOL (logs $RUNS) -> $O, $T; checker sha256 $(sha256sum $R/tools/dimacs_check.py | cut -d' ' -f1); tightness sha256 $(sha256sum $R/bench/random_pop/tightness.py | cut -d' ' -f1); $(date -Is) $(hostname)"
sha256sum $R/tools/dimacs_check.py $R/bench/random_pop/tightness.py > $O/CHECKER_SHA256.txt
{
  for x in $SOL/S*/verify/*.X; do
    [ -e "$x" ] || continue
    c=$(basename $(dirname $(dirname $x))); n=$(basename $x .X)
    [ -s $RUNS/$c/verify/$n.meta ] || continue
    [ -s $O/$c/verify/$n.json ] && [ -s $T/$c/verify/$n.json ] && continue
    echo "cusky $c verify $n ${x%.X}"
  done
  for f in $SOL/L*/r*/*/*.out.mat; do
    [ -e "$f" ] || continue
    n=$(basename $(dirname $f)); rep=$(basename $(dirname $(dirname $f))); c=$(basename $(dirname $(dirname $(dirname $f))))
    [ -s $RUNS/$c/$rep/$n.meta ] || continue
    [ -s $O/$c/$rep/$n.json ] && [ -s $T/$c/$rep/$n.json ] && continue
    echo "culorads $c $rep $n $f"
  done
} | xargs -P 8 -L 1 bash -c '
  s=$0; c=$1; rep=$2; n=$3; sol=$4
  in='$DATA'/$n.mat; pop='$DATA'/${n%_*}_pop.mat
  mkdir -p '$O'/$c/$rep '$T'/$c/$rep
  if [ $s = cusky ]; then
    '$PY' -I '$R'/tools/dimacs_check.py "$in" --brisk "$sol" --native-z "$sol.Zn" --out '$O'/$c/$rep/$n.json > '$O'/$c/$rep/$n.txt 2>&1
    '$PY' -I '$R'/bench/random_pop/tightness.py "$in" "$pop" --brisk "$sol" --check '$O'/$c/$rep/$n.json --out '$T'/$c/$rep/$n.json > '$T'/$c/$rep/$n.txt 2>&1
  else
    '$PY' -I '$R'/tools/dimacs_check.py "$in" --culorads "$sol" --culorads-log '$RUNS'/$c/$rep/$n.log --out '$O'/$c/$rep/$n.json > '$O'/$c/$rep/$n.txt 2>&1
    '$PY' -I '$R'/bench/random_pop/tightness.py "$in" "$pop" --culorads "$sol" --check '$O'/$c/$rep/$n.json --out '$T'/$c/$rep/$n.json > '$T'/$c/$rep/$n.txt 2>&1
  fi
  echo "$c $rep $n: $(grep -m1 "^dimacs_check: max" '$O'/$c/$rep/$n.txt | cut -c1-90) | $(cut -c1-140 '$T'/$c/$rep/$n.txt | head -1)"'
echo ALLDONE $(date -Is)
