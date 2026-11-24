#!/bin/bash
# Functional test (not a result): BRISK's CPU reference build on one SPOT TrajOpt file with free variables, 600 s limit,
# writing x, y, z (SeDuMi layout), to see the presolve's treatment of K.f and to have a real point for the checker's tests.
set -u
D=$HOME/cuSKY/results/spot_trajopt/functest/brisk_ref; F=$HOME/SPOT_TrajOpt_SeDuMi/PushBox/PushBox_inst01_CS-MF_TS-MF.mat
/usr/bin/time -v -o $D/PushBox01MF.time_v $HOME/cuSKY/bin/brisk-ref $F -threads 8 -v -timelimit 600 -x $D/PushBox01MF.X -y $D/PushBox01MF.y -z $D/PushBox01MF.Zr > $D/PushBox01MF.log 2> $D/PushBox01MF.err
echo "exit $?"
