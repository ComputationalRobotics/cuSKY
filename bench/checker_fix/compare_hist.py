#!/usr/bin/env python3
"""Old against fixed checker on the historical artifacts (2026-11-23): every check JSON of the old checker in
results/plato75/checks_final (PLATO75 cuSKY S4/S6/S8, cuLoRADS L4/L5/L6/L8) and results/random_pop/checks, against the
fixed checker's JSON of the same solution in results/dimacs_checker_fix_2026-11-23/recheck/. Per cell: max |DIMACS| in
both normalizations (node3 official, BRISK's sum), the six errors, <C,X>, b'y, the verdicts max|DIMACS| <= t for
t = 1e-4, 1e-6, 1e-8 in both normalizations. Writes recheck/compare_hist.{txt,json,csv}."""
import csv, glob, json, math, os, sys
R = os.path.expanduser("~/cuSKY"); O = os.path.join(R, "results/dimacs_checker_fix_2026-11-23/recheck")
SETS = [("plato75", os.path.join(R, "results/plato75/checks_final"), os.path.join(O, "plato75")),
        ("random_pop", os.path.join(R, "results/random_pop/checks"), os.path.join(O, "random_pop/checks"))]
TH = (1e-4, 1e-6, 1e-8)
def rel(a, b):
    if a is None or b is None: return None
    if a == b: return 0.0
    return abs(a - b) / max(abs(a), abs(b), 1e-300)
rows, missing = [], []
for name, old_root, new_root in SETS:
    for po in sorted(glob.glob(os.path.join(old_root, "**", "*.json"), recursive=True)):
        relp = os.path.relpath(po, old_root); pn = os.path.join(new_root, relp)
        if not os.path.exists(pn): missing.append(f"{name}/{relp}"); continue
        a, b = json.load(open(po)), json.load(open(pn))
        if not (a.get("valid") and b.get("valid")):
            rows.append(dict(set=name, cell=relp, valid_old=a.get("valid"), valid_new=b.get("valid"))); continue
        r = dict(set=name, cell=relp, valid_old=True, valid_new=True)
        # node3 under its explicit key from checker revision 2026-11-24 on, under the top-level key before
        g = lambda d, key: d.get("max_abs_dimacs_node3", d["max_abs_dimacs"]) if key == "node3" else d["max_abs_dimacs_brisk_norm"]
        for tag in ("node3", "sum"):
            r[f"{tag}_old"], r[f"{tag}_new"] = g(a, tag), g(b, tag)
            r[f"{tag}_rel"] = rel(g(a, tag), g(b, tag))
            for t in TH: r[f"{tag}_ok_{t:g}_old"], r[f"{tag}_ok_{t:g}_new"] = g(a, tag) <= t, g(b, tag) <= t
        for k in range(6):
            r[f"err{k+1}_node3_rel"] = rel(a.get("dimacs_node3", a["dimacs"])[k], b.get("dimacs_node3", b["dimacs"])[k])
        r["CX_same"] = a["CX"] == b["CX"]; r["by_same"] = a["by"] == b["by"]
        r["CX_rel"] = rel(a["CX"], b["CX"]); r["by_rel"] = rel(a["by"], b["by"])
        rows.append(r)
flips = [(r, tag, t) for r in rows if r.get("valid_new") and r.get("valid_old") for tag in ("node3", "sum") for t in TH if r[f"{tag}_ok_{t:g}_old"] != r[f"{tag}_ok_{t:g}_new"]]
out = []
out.append(f"compared cells: {len(rows)} (missing new: {len(missing)})")
for name, _, _ in SETS:
    rs = [r for r in rows if r["set"] == name]
    v = [r for r in rs if r.get("valid_new") and r.get("valid_old")]
    out.append(f"{name}: {len(rs)} cells, {len(v)} valid in both; validity changed: {sum(1 for r in rs if r.get('valid_new') != r.get('valid_old'))}")
    for tag in ("node3", "sum"):
        rl = sorted((r[f"{tag}_rel"] for r in v), reverse=True)
        same = sum(1 for x in rl if x == 0)
        out.append(f"  max|DIMACS| ({tag}): identical in {same}; relative change > 1e-3 in {sum(1 for x in rl if x > 1e-3)}, > 1e-6 in {sum(1 for x in rl if x > 1e-6)}; largest {rl[0] if rl else 0:.3g}")
    out.append(f"  <C,X> identical in {sum(1 for r in v if r['CX_same'])}, b'y identical in {sum(1 for r in v if r['by_same'])}; largest relative change <C,X> {max((r['CX_rel'] for r in v), default=0):.3g}, b'y {max((r['by_rel'] for r in v), default=0):.3g}")
out.append(f"verdict changes (max|DIMACS| <= t, t in 1e-4/1e-6/1e-8, both normalizations): {len(flips)}")
for r, tag, t in flips:
    out.append(f"  {r['set']}/{r['cell']}: {tag} at {t:g}: {r[f'{tag}_old']:.4g} -> {r[f'{tag}_new']:.4g} ({'now passes' if r[f'{tag}_ok_{t:g}_new'] else 'now fails'})")
big = sorted((r for r in rows if r.get("valid_new") and r.get("valid_old")), key=lambda r: -max(r["node3_rel"], r["sum_rel"]))[:15]
out.append("largest changes of max|DIMACS| (relative):")
for r in big: out.append(f"  {r['set']}/{r['cell']}: node3 {r['node3_old']:.4g} -> {r['node3_new']:.4g} ({r['node3_rel']:.2g}); sum {r['sum_old']:.4g} -> {r['sum_new']:.4g} ({r['sum_rel']:.2g})")
if missing: out.append("missing in the recheck: " + ", ".join(missing[:30]))
txt = "\n".join(out); print(txt)
open(os.path.join(O, "compare_hist.txt"), "w").write(txt + "\n")
json.dump(dict(rows=rows, missing=missing, flips=[dict(set=r["set"], cell=r["cell"], norm=tag, threshold=t, old=r[f"{tag}_old"], new=r[f"{tag}_new"]) for r, tag, t in flips]), open(os.path.join(O, "compare_hist.json"), "w"), indent=1)
keys = sorted({k for r in rows for k in r})
with open(os.path.join(O, "compare_hist.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in rows]
