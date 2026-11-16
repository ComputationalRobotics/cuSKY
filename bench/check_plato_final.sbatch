#!/bin/bash
#SBATCH -p test
#SBATCH -c 16
#SBATCH --mem=180G
#SBATCH -t 06:00:00
#SBATCH -J cusky-checkF
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato_h200_final/check/slurm-%j.out
# The final campaign: the independent original-data check (tools/check_dimacs.py, numpy only) of every first run of
# the final H200 campaign (bench/plato_h200_final.sh) that wrote X, y, Z (netscratch cusky_plato_sol_final/<variant>/), against its log's printed
# errors. The same as bench/check_plato.sbatch (round 1) with the final campaign's paths and variants. SDPA inputs only (the two
# SeDuMi .mat instances, hamming_9_5_6 and torusg3-15, are not readable by the checker). Six checks at a time.
# Python: ~/cuadmm-analysis-env (numpy; the system python3 has none).
set -u
R=$HOME/cuSKY; SOL=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_final; O=$R/results/plato_h200_final/check
CAMP=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
for v in ${VARIANTS:-ref8 cand8 ref6 cand6 mfg8 mfg6}; do
  mkdir -p $O/$v
  for x in $SOL/$v/*.X; do
    n=$(basename $x .X); in=$(grep -m1 -o -E "/n/netscratch[^: ]*\.(dat-s|dat|mat)" $CAMP/$n.log | head -1)
    case "$in" in *.dat-s) ;; *) echo "$v $n: input $in not SDPA, skipped" >&2; continue;; esac
    [ -s $O/$v/$n.json ] && continue
    echo "$v $n $in"
  done
done | xargs -P 6 -L 1 bash -c '$HOME/cuadmm-analysis-env/bin/python3 -I '$R'/tools/check_dimacs.py "$2" '$SOL'/"$0"/"$1" --log '$R'/results/plato_h200_final/"$0"/r1/"$1".log --out '$O'/"$0"/"$1".json > '$O'/"$0"/"$1".txt 2>&1; echo "$0 $1: $(tail -1 '$O'/"$0"/"$1".txt | cut -c1-150)"'
echo ALLDONE
