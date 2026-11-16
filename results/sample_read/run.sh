#!/bin/bash
# gdb stack samples of BRISK's reference while it reads G60_mb.dat-s (1.02 GB): where the 11 s of reading go.
R=$HOME/cuSKY; O=$R/results/sample_read
export OMP_NUM_THREADS=8
F=/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa/G60_mb.dat-s
$R/bin/brisk-ref-b6 $F > $O/G60_mb.log 2>&1 &
P=$!
sleep 0.3
bash $R/tools/stack_sample.sh $P 45 0.3 $O/samples2.txt
kill $P 2>/dev/null; wait
echo done
