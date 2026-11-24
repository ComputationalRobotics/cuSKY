#!/bin/bash
#SBATCH -J spot-hz-check
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=200G
#SBATCH -t 0-01:30:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/spot_horizons/logs/check-%j.out
# The fixed checker (tools/dimacs_check.py, revision 2026-11-23) on every SPOT TrajOpt solution: the problem as read (the
# SeDuMi .mat), x and y as cuSKY wrote them; both normalizations (node3 official: 1 + max|b_i|, 1 + max|C_ij|; BRISK's
# sum: 1 + sum|b_i|, 1 + sum|C_ij|) are in each result. Writes results/spot_trajopt/checks/<cfg>/<name>.json.
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; CHK=$R/tools/dimacs_check.py
Q=${ST_QUEUE:-$R/bench/spot_horizons/queue_push.txt}; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_solutions
CK=$R/results/spot_horizons/checks; mkdir -p $CK
echo "node $(hostname) start $(date -Is)"; sha256sum $CHK | tee $CK/CHECKER_SHA256.txt
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY CHK SOL CK
one() {
  IFS='|' read -r cn name input <<< "$1"; o=$CK/$cn; mkdir -p $o
  [ -e $SOL/$cn/$name.X ] || { echo "$cn $name: no solution"; return 0; }
  $PY -I $CHK $input --brisk $SOL/$cn/$name --out $o/$name.json > $o/$name.txt 2>&1
  echo "$(date +%T) $cn $name: $(tail -1 $o/$name.txt | cut -c1-230)"
}
export -f one
grep -v '^\s*$' $Q | xargs -d '\n' -P 8 -I{} bash -c 'one "$@"' _ {}
echo "check_all: done $(date -Is)"
