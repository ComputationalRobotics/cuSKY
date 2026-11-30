#!/bin/bash
# Regenerates cuSKY's modified BRISK tree (brisk/) from the pristine release (third_party/brisk-1.6.5):
# Copy the release, apply the SeDuMi reader fix and then the cuSKY hooks.
# Keep changes in the patch or hook scripts; brisk/ is regenerated.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cp -a $ROOT/third_party/brisk-1.6.5/. $ROOT/brisk/
chmod -R u+w $ROOT/brisk
patch --batch --fuzz=0 -d "$ROOT/brisk" -p1 < "$ROOT/tools/sedumi_sparse_vectors.patch"
patch --batch --fuzz=0 -d "$ROOT/brisk" -p1 < "$ROOT/tools/presolve_certificates.patch"
python3 -I $ROOT/tools/apply_gpu_hooks.py $ROOT/third_party/brisk-1.6.5 $ROOT/brisk
python3 -I $ROOT/tools/apply_prof_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_dump_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_asm_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_dense_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_cpu_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_policy_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_direct_hooks.py $ROOT/brisk
python3 -I $ROOT/tools/apply_znative_hooks.py $ROOT/brisk    # CUSKY_ZNATIVE=<file> (off by default)
python3 -I $ROOT/tools/apply_zreduced_hooks.py $ROOT/brisk   # 2026-11-20 (build d9): CUSKY_ZREDUCED=<prefix>, the reduced problem and the point on it (off by default)
python3 -I $ROOT/tools/apply_struct_hooks.py $ROOT/brisk     # 2026-11-23 (build d11): the structured Direct IPM, CUSKY_STRUCT=1 / CUSKY_SPGPU=1 (off by default)
patch --batch --fuzz=0 -d "$ROOT/brisk" -p1 < "$ROOT/tools/sdp_default_tol.patch"
patch --batch --fuzz=0 -d "$ROOT/brisk" -p1 < "$ROOT/tools/finite_tolerance.patch"
python3 -I "$ROOT/tools/prune_engines.py" "$ROOT/brisk"
patch --batch --fuzz=0 -d "$ROOT/brisk" -p1 < "$ROOT/tools/direct_release.patch"
cp "$ROOT"/solver/cusky_{m0.inc,slack.inc,sum.h} "$ROOT/brisk/"
echo "Prepared cuSKY direct-IPM sources in brisk/"
