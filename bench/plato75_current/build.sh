#!/bin/bash
# The 75-instance comparison with cuSKY's current runs: build the inputs (build.py), then the unchanged analysis
# (bench/plato75/analyze.py; view D from S8), its err6 sensitivity, and the comparison with PLATO's published times.
# Writes results/plato75_current/{analysis,err6_in_cone}/.  usage (on a compute node): bash build.sh
set -euo pipefail
R=$HOME/cuSKY; PY=${PY:-$HOME/cusky-bench-env/bin/python3}; O=$R/results/plato75_current
$PY -I $R/bench/plato75_current/build.py
export PLATO75_DIR=$O PLATO75_CHECKS=$O/checks PLATO75_CUSKY_D=S8
mkdir -p $O/analysis $O/err6_in_cone
PLATO75_OUT=$O/analysis $PY $R/bench/plato75/analyze.py > $O/analysis/analyze_stdout.txt
PLATO75_OUT=$O/err6_in_cone PLATO75_ERR6=in_cone $PY $R/bench/plato75/analyze.py > $O/err6_in_cone/analyze_stdout.txt
$PY $R/bench/plato75/plato_page_compare.py > $O/analysis/page_compare_stdout.txt
head -8 $O/analysis/analyze_stdout.txt | cut -c1-240
