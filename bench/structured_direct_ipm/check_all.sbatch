#!/bin/bash
#SBATCH -J sdipm-check
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 0-08:00:00
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/structured_direct_ipm/logs/check-%j.out
# The fixed checker (tools/dimacs_check.py, revision 2026-11-23) on every solution of the A/B campaign: the problem as
# read (SDPA .dat-s or SeDuMi .mat), X and y as cuSKY wrote them, Z := C - A*(y) from the original data (the primary
# convention); both normalizations (node3 official: 1 + max|b_i|, 1 + max|C_ij|; BRISK's sum: 1 + sum|b_i|,
# 1 + sum|C_ij|) in each result. Only finished runs (.meta); existing results are kept. Eight at a time.
# Writes <checks>/<cfg>/<name>.{json,txt}.  usage: ST_QUEUE=<queue> sbatch check_all.sbatch   (ST_RUNS, ST_SOLROOT, ST_CHECKS)
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; CHK=$R/tools/dimacs_check.py
Q=${ST_QUEUE:?queue file}; RUNS=${ST_RUNS:-$R/results/structured_direct_ipm/runs}
SOL=${ST_SOLROOT:-/n/netscratch/hankyang_lab/Lab/yukuanwei/structured_direct_ipm_solutions}
CK=${ST_CHECKS:-$R/results/structured_direct_ipm/checks}; mkdir -p $CK
echo "node $(hostname) start $(date -Is)"; { sha256sum $CHK; date -Is; } | tee -a $CK/CHECKER_SHA256.txt
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 PY CHK SOL CK RUNS
one() {
  IFS='|' read -r cns name input <<< "$1"
  for cn in $(echo "$cns" | tr ',' ' '); do
    o=$CK/$cn; mkdir -p $o
    [ -s $RUNS/$cn/$name.meta ] || { echo "$cn $name: not finished"; continue; }
    [ -s $o/$name.json ] && continue
    [ -e $SOL/$cn/$name.X ] || { echo "$cn $name: no solution"; continue; }
    /usr/bin/time -v -o $o/$name.time_v $PY -I $CHK $input --brisk $SOL/$cn/$name --out $o/$name.json > $o/$name.txt 2>&1
    echo "$(date +%T) $cn $name: $(tail -1 $o/$name.txt | cut -c1-200)"
  done
}
export -f one
grep -v '^\s*$' $Q | grep -v '^#' | xargs -d '\n' -P 8 -I{} bash -c 'one "$@"' _ {}
echo "check_all: done $(date -Is)"
