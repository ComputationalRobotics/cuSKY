#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PLATO75_DIR=${PLATO75_DIR:-results/plato75_release}
if [[ $PLATO75_DIR == results/plato75_refresh || $PLATO75_DIR == results/plato75_release ]]; then
    export PLATO75_REF_DIR=results/plato75_paired PLATO75_CUSKY_DEFAULT=S4
fi
export PLATO75_CHECKS=$PLATO75_DIR/checks PLATO75_CUSKY_D=S8D
for report in analysis err6_in_cone; do
    mkdir -p "$PLATO75_DIR/$report"
    mode=always
    if [[ $report == err6_in_cone ]]; then mode=in_cone; fi
    PLATO75_OUT="$PLATO75_DIR/$report" PLATO75_ERR6=$mode "${PY:-python3}" bench/plato75/analyze.py
done
"${PY:-python3}" bench/plato75/plato_page_compare.py
