#!/bin/bash
#SBATCH -p test
#SBATCH -c 12
#SBATCH --mem=48G
#SBATCH -t 00:45:00
#SBATCH -J prob240-datas
#SBATCH -o /n/home00/yukuanwei/cuSKY/results/plato75/generated/prob240_datas-%j.out
# prob_2_4_0: the script's pro.mat stores At as m x N (200 x 160000), which BRISK (and SeDuMi's convention) reject; the
# script's commented-out line writes the SDPA file instead: writesdpa('prob.dat-s',AT,b,c,K). This job runs exactly
# that call on the generated data (MATLAB R2015b, Wolkowicz's writesdpa.m), then BRISK 1.6.5 on the result for the
# iteration-table comparison with PLATO's log.
set -u
source /etc/profile.d/lmod.sh 2>/dev/null
module load ncf/1.0.0-fasrc01 >/dev/null 2>&1; module load matlab/R2015b-ncf >/dev/null 2>&1 || { echo "no R2015b"; exit 2; }
G=$HOME/cuSKY/results/plato75/source/generators; R=$HOME/cuSKY
W=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/prob_2_4/prob_2_4_0
cd $W
if [ ! -e prob.dat-s ]; then
  matlab -nodisplay -nosplash -r "addpath('$G'); load pro.mat; AT = At; writesdpa('prob.dat-s',AT,b,c,K); exit" > writesdpa.log 2>&1
  echo "writesdpa exit $?"; cat writesdpa.log | grep -v "^\s*$" | tail -5
fi
ls -la; sha256sum prob.dat-s
export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 LD_LIBRARY_PATH=$HOME/cuadmm-env/lib:${LD_LIBRARY_PATH:-}
O=$R/results/plato75/generated/fingerprint
$R/bin/brisk-ref-b6 $W/prob.dat-s -threads 12 > $O/prob_2_4_0_dats.log 2> $O/prob_2_4_0_dats.err; echo "brisk exit $?"
echo "-- ours:";  grep -E "^ +[0-9]+ +[-+]|Objective:|Status:|^Problem:" $O/prob_2_4_0_dats.log | cut -c1-110
echo "-- PLATO:"; grep -E "^ +[0-9]+ +[-+]|Objective:|Status:|^Problem:" $R/results/plato75/source/plato_logs/BRISK/prob_2_4_0.bri | cut -c1-110
echo "done $(date -Is)"
