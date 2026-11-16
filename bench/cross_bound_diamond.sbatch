#!/bin/bash
#SBATCH -p test
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 01:00:00
#SBATCH -J cusky-xbound
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato_h200_final/cross_bound/slurm-%j.out
# diamond_patch's objectives differ by about 2e-4 relative between BRISK's and the candidate's points although all
# have small DIMACS errors: each primal point against each dual point (tools/cross_bound.py), on the original data.
set -u
R=$HOME/cuSKY; O=$R/results/plato_h200_final/cross_bound
S=/n/netscratch/hankyang_lab/Lab/yukuanwei/cusky_plato_sol_final
D=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa/diamond_patch.dat-s
# Python: ~/cuadmm-analysis-env (numpy; the system python3 has none)
export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
for pd in "cand8 ref8" "ref8 cand8" "cand8 cand8" "cand6 ref8" "ref6 ref8" "ref8 ref8"; do
  set -- $pd
  echo "== primal $1, dual $2 ($(date +%T))"
  $HOME/cuadmm-analysis-env/bin/python3 -I $R/tools/cross_bound.py $D $S/$1/diamond_patch $S/$2/diamond_patch --out $O/diamond_patch_X-$1_y-$2.json > /dev/null \
    && $HOME/cuadmm-analysis-env/bin/python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); b=d["blocks_detail"][0]; print("  <C,X> %.10f  b\x27y %.10f  gap %.3e = <Z,X> %.3e (negative part of X %.3e) + y\x27(A(X)-b) %.3e  [identity residual %.1e]" % (d["CX_primal"], d["by_dual"], d["gap"], d["term_ZX"], b["ZX_negative_part"], d["term_y_residual"], d["identity_residual"])); print("  X: lmin %.3e, %d negative eigenvalues summing to %.3e, tr %.4e, lmax %.4e;  Z: lmin %.3e (eig rounding %.1e), lmax %.4e, tr %.4e;  |y|_2 %.3e, |A(X)-b|_2 %.3e" % (b["lmin_X"], b["n_negative_X"], b["sum_negative_X"], b["tr_X"], b["lmax_X"], b["lmin_Z"], b["eig_rounding_Z"], b["lmax_Z"], b["tr_Z"], d["norm_y2"], d["norm_rp2"]))' $O/diamond_patch_X-$1_y-$2.json
done
echo "done $(date +%T)"
