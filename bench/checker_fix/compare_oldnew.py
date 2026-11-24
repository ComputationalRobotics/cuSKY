#!/usr/bin/env python3
"""The committed checker (git HEAD 28f7ec0d) against the fixed one (2026-11-23) on the same solutions
(regress_oldnew.sh): per pair, the relative differences of the six errors (node3 and sum), max |DIMACS|, <C,X>, b'y,
||A(X) - b||, lambda_min(X), lambda_min(Z), <X,Z>, and the native-Z errors; and whether any verdict at 1e-4, 1e-6, 1e-8
changes. Fields only in the fixed checker (revision, summation, rounding bounds, free) are listed, not compared.
usage: compare_oldnew.py <oldnew dir> [--out summary.json]"""
import glob, json, os, sys
# node3 (max-abs) values of a check of either revision: explicit keys from 2026-11-24, the top-level ones before
N3 = lambda d: d.get("max_abs_dimacs_node3", d.get("max_abs_dimacs"))
N3V = lambda d: d.get("dimacs_node3", d.get("dimacs"))

D = sys.argv[1]; OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(D, "compare_oldnew.json")
rel = lambda a, b: abs(a - b) / max(abs(a), abs(b), 1e-300)
rows = []
for po in sorted(glob.glob(os.path.join(D, "old", "*.json"))):
    tag = os.path.basename(po)[:-5]; pn = os.path.join(D, "new", tag + ".json")
    o, n = json.load(open(po)), json.load(open(pn)) if os.path.exists(pn) else None
    if n is None: rows.append(dict(tag=tag, error="no new result")); continue
    r = dict(tag=tag, old_valid=o.get("valid"), new_valid=n.get("valid"))
    if not (o.get("valid") and n.get("valid")): rows.append(r); continue
    d = {}
    for key in ("CX", "by", "rp_norm2", "lmin_X", "lmin_Z", "XZ", "max_abs_dimacs", "max_abs_dimacs_brisk_norm"):
        g = N3 if key == "max_abs_dimacs" else (lambda d: d.get(key))      # max_abs_dimacs: the node3 value
        if g(o) is not None and g(n) is not None: d[key] = rel(g(o), g(n))
    for k in range(6):
        d[f"err{k + 1}"] = rel(N3V(o)[k], N3V(n)[k]); d[f"sum_err{k + 1}"] = rel(o["dimacs_brisk_norm"][k], n["dimacs_brisk_norm"][k])
    on, nn = o.get("native_z") or {}, n.get("native_z") or {}
    if on.get("valid") and nn.get("valid"):
        for k in range(6): d[f"native_err{k + 1}"] = rel(N3V(on)[k], N3V(nn)[k])
        d["native_max"] = rel(N3(on), N3(nn))
    elif on.get("valid") != nn.get("valid"): r["native_validity_changed"] = (on.get("valid"), nn.get("valid"))
    flips = []
    for t in (1e-4, 1e-6, 1e-8):
        for key, a, b in (("node3", N3(o), N3(n)), ("sum", o["max_abs_dimacs_brisk_norm"], n["max_abs_dimacs_brisk_norm"]),
                          ("native", N3(on), N3(nn))):
            if a is not None and b is not None and (a <= t) != (b <= t): flips.append(f"{key} {t:.0e}: {a:.3e} -> {b:.3e}")
    r.update(max_rel=max(d.values()), worst=max(d, key=d.get), diffs=d, flips=flips, new_only=sorted(set(n) - set(o)),
             old_E=N3(o), new_E=N3(n), old_rp=o["rp_norm2"], new_rp=n["rp_norm2"],
             seconds_old=o.get("seconds_total"), seconds_new=n.get("seconds_total"))
    rows.append(r)
json.dump(rows, open(OUT, "w"), indent=1)
print(f"{'pair':48s} {'max rel diff':>12s} {'(field)':16s} {'old E':>9s} {'new E':>9s} {'old ||rp||':>10s} {'new ||rp||':>10s} {'s old/new':>11s} flips")
for r in rows:
    if "max_rel" not in r: print(f"{r['tag']:48s} {r}"); continue
    print(f"{r['tag']:48s} {r['max_rel']:12.2e} {r['worst']:16s} {r['old_E']:9.2e} {r['new_E']:9.2e} {r['old_rp']:10.3e} {r['new_rp']:10.3e} "
          f"{(r['seconds_old'] or 0):5.1f}/{(r['seconds_new'] or 0):5.1f} {r['flips'] if r['flips'] else ''}")
