#!/usr/bin/env python3
"""Compare two directories of DIMACS checks (tools/dimacs_check.py JSON), e.g. the incremental checks/ written during the
campaign (several checker versions) against checks_final/ (one checker version, every solution re-checked).
For every JSON present in either directory: present in both, valid in both, and the recomputed quantities equal to a
relative tolerance (max |DIMACS| in both normalizations, <C,X>, b'y, the dual-scale factor 10^j).
usage: compare_checks.py <dir_a> <dir_b> [rtol]"""
import json, math, os, sys

a_dir, b_dir = sys.argv[1], sys.argv[2]
rtol = float(sys.argv[3]) if len(sys.argv) > 3 else 1e-9
KEYS = ("max_abs_dimacs_node3", "max_abs_dimacs_brisk_norm", "CX", "by")


def files(d):
    out = {}
    for cfg in sorted(os.listdir(d)):
        p = os.path.join(d, cfg)
        if not os.path.isdir(p): continue
        for f in os.listdir(p):
            if f.endswith(".json"): out[f"{cfg}/{f}"] = os.path.join(p, f)
    return out


def close(x, y):
    if x is None or y is None: return x is None and y is None
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        if math.isnan(x) or math.isnan(y): return math.isnan(x) and math.isnan(y)
        return abs(x - y) <= rtol * max(1.0, abs(x), abs(y))
    return x == y


fa, fb = files(a_dir), files(b_dir)
only_a, only_b = sorted(set(fa) - set(fb)), sorted(set(fb) - set(fa))
diff, same = [], 0
for k in sorted(set(fa) & set(fb)):
    ja, jb = json.load(open(fa[k])), json.load(open(fb[k]))
    bad = []
    if ja.get("valid") != jb.get("valid"): bad.append(("valid", ja.get("valid"), jb.get("valid")))
    for key in KEYS:
        # node3 under its explicit key (checker revision 2026-11-24 on) or the earlier top-level key
        ga = lambda j: j.get(key, j.get("max_abs_dimacs")) if key == "max_abs_dimacs_node3" else j.get(key)
        if not close(ga(ja), ga(jb)): bad.append((key, ga(ja), ga(jb)))
    fa_, fb_ = (ja.get("dual_scale") or {}).get("factor"), (jb.get("dual_scale") or {}).get("factor")   # older versions record no j
    if fa_ != fb_: bad.append(("dual_scale.factor", fa_, fb_))
    if bad: diff.append((k, bad))
    else: same += 1
print(f"{a_dir}: {len(fa)} checks; {b_dir}: {len(fb)} checks; in both: {len(set(fa) & set(fb))}; identical (rtol {rtol:g}): {same}; differing: {len(diff)}")
print(f"only in {a_dir}: {len(only_a)} {only_a[:20]}")
print(f"only in {b_dir}: {len(only_b)} {only_b[:20]}")
for k, bad in diff[:50]:
    print("DIFF", k, "; ".join(f"{n}: {x!r} vs {y!r}" for n, x, y in bad))
