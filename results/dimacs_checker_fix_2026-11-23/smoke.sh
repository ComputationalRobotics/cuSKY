#!/bin/bash
set -u
R=$HOME/cuSKY; PY=$HOME/cusky-bench-env/bin/python3; C=$R/tools/dimacs_check.py; O=$R/results/dimacs_checker_fix_2026-11-23/smoke; mkdir -p $O
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
S=/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_direct_psd_lifted_final/Direct-S8/verify
$PY -I $C /n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical/neu1.dat-s --brisk $S/neu1 --native-z $S/neu1.Zn --out $O/neu1.json; echo "exit $?"
$PY -I -c "import json; d=json.load(open('$O/neu1.json')); nz=d['native_z']; print('reduced_check' in nz, (nz.get('reduced_check') or {}).get('valid'), (nz.get('basis_check') or {}).get('applicable'), (nz.get('basis_check') or {}).get('valid'))"
d=$(ls -d /n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions/L8/r1/randpop_n10_s1_moment)
$PY -I $C $HOME/cuadmm-data/random_pop/mat/randpop_n10_s1_moment.mat --culorads $d/randpop_n10_s1_moment.out.mat --dual-sign 1 --culorads-log $R/results/random_pop/runs/L8/r1/randpop_n10_s1_moment.log --out $O/rp_L8.json; echo "exit $?"
F=$R/results/spot_trajopt/functest/brisk_ref
/usr/bin/time -f "%e s %M KB" $PY -I $C $HOME/SPOT_TrajOpt_SeDuMi/PushBox/PushBox_inst01_CS-MF_TS-MF.mat --brisk $F/PushBox01MF --out $O/pushbox01mf_brisk_ref.json; echo "exit $?"
$PY -I -c "import json; d=json.load(open('$O/pushbox01mf_brisk_ref.json')); print(d['problem_summary']); print('free', d.get('free'))"
