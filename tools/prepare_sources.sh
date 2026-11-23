#!/bin/bash
# Regenerates cuSKY's modified BRISK tree (brisk/) from the pristine release (third_party/brisk-1.6.5):
# the files are copied, then the hooks are applied by the two scripts (exact-text edits that fail loudly
# if the upstream text changed). Hand edits in brisk/ would be overwritten: change the scripts instead.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp -a $ROOT/third_party/brisk-1.6.5/. $ROOT/brisk/
chmod -R u+w $ROOT/brisk
python3 -I $ROOT/tools/apply_gpu_hooks.py $ROOT/third_party/brisk-1.6.5 $ROOT/brisk
python3 -I $ROOT/tools/apply_prof_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_dump_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_asm_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_dense_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_cpu_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_policy_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_direct_hooks.py $ROOT/brisk     # the Direct-IPM experiment: CUSKY_DIRECT_ONLY=1 (off by default)
python3 -I $ROOT/tools/apply_znative_hooks.py $ROOT/brisk    # the Direct-IPM experiment: CUSKY_ZNATIVE=<file> (off by default)
python3 -I $ROOT/tools/apply_zreduced_hooks.py $ROOT/brisk   # 2026-11-20 (build d9): CUSKY_ZREDUCED=<prefix>, the reduced problem and the point on it (off by default)
python3 -I $ROOT/tools/apply_struct_hooks.py $ROOT/brisk     # 2026-11-23 (build d11): the structured Direct IPM, CUSKY_STRUCT=1 / CUSKY_SPGPU=1 (off by default)
echo "prepare_sources: brisk/ = BRISK 1.6.5 + cuSKY hooks"
