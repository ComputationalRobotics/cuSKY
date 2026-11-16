#!/bin/bash
# Prints the k-th group of n CPUs of this process's allowed set (k from 0), as a taskset list.
# usage: cpuset.sh <n> <k>
n=$1; k=$2
python3 -I -c "
import os; c = sorted(os.sched_getaffinity(0)); n, k = $n, $k
g = c[k*n:(k+1)*n]
print(','.join(map(str, g)) if len(g) == n else '')"
