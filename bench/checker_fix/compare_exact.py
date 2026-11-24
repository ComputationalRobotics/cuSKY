#!/usr/bin/env python3
"""The fixed checker (tools/dimacs_check.py, 2026-11-23) against the independent exact recheck of 2026-11-20
(bench/plato75_reduced/exact_recheck.py): PLATO75 d8, 300 cells on the problem as read, and the 80 reduced problems.
Per quantity the largest relative difference and the cells beyond 1e-9 relative (and an absolute floor of 1e-15 of the
quantity's scale); verdict changes at 1e-4 / 1e-6 / 1e-8 between the two. The trace-bound instances' reduced err1/err2
(the exact recheck applied the trace-row variant there) and the reconstructed err4 (the recheck took lambda_min of the old
checker's double Zr) are compared but listed separately.
usage: compare_exact.py <fixed-checker results dir> [--out summary.json]"""
import csv, json, os, sys

R = os.path.expanduser("~/cuSKY"); D = sys.argv[1]
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(D, "compare_exact.json")
lift = list(csv.DictReader(open(os.path.join(R, "results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv"))))
THR = {"Direct-default": 1e-8, "Direct-S4": 1e-4, "Direct-S6": 1e-6, "Direct-S8": 1e-8}
jl = lambda p: json.load(open(p)) if os.path.exists(p) else None
rel = lambda a, b: abs(a - b) / max(abs(a), abs(b), 1e-300)
stats, worst, flips, missing = {}, {}, [], []


def note(key, a, b, cell, floor=0.0):
    d = rel(a, b) if max(abs(a), abs(b)) > floor else 0.0
    s = stats.setdefault(key, dict(n=0, max_rel=0.0, cell=None, beyond_1e9=0))
    s["n"] += 1
    if d > s["max_rel"]: s.update(max_rel=d, cell=cell)
    if d > 1e-9: s["beyond_1e9"] += 1; worst.setdefault(key, []).append((d, cell, a, b))


tb = {"e_moment_quadknap_17_100_0.5_2_2", "fap09", "spar060-020-1_LS"}
for r in lift:
    cfg, inst = r["config"], r["instance"]; fr = r.get("fr_instance") in ("True", "true", "1")
    pairs = [("orig", os.path.join(D, "plato75_d8", cfg, inst + ".json"),
              os.path.join(R, "results/plato75_reduced_z/checks" if fr else "results/plato75_reduced_z/checks_nonfr", cfg, inst + ".orig.exact.json"))]
    if fr: pairs.append(("red", os.path.join(D, "plato75_reduced", cfg, inst + ".json"), os.path.join(R, "results/plato75_reduced_z/checks", cfg, inst + ".red.exact.json")))
    for kind, pn, pe in pairs:
        n, e = jl(pn), jl(pe); cell = f"{kind} {cfg} {inst}"
        if not n or not e or not n.get("valid"): missing.append(cell); continue
        sc = 1.0 + abs(e["CX_exact"]) + abs(e["by_exact"])
        note("CX", n["CX"], e["CX_exact"], cell, 1e-15 * sc); note("by", n["by"], e["by_exact"], cell, 1e-15 * sc)
        note("rp_norm2", n["rp_norm2"], e["rp_norm2_exact"], cell, 1e-300)
        lit = kind == "red" and inst in tb                 # trace-row variant in the exact recheck: err1/err2 differ by design
        for conv, nv, ev in (("native", (lambda z: z.get("dimacs_node3", z.get("dimacs")))(n.get("native_z") or {}), (e.get("native_z") or {}).get("dimacs")),
                             ("recon", n.get("dimacs_node3", n["dimacs"]), e["recon"]["dimacs"])):
            if nv is None or ev is None:
                if (n.get("native_z") or {}).get("valid") != (e.get("native_z") is not None): missing.append(cell + " " + conv)
                continue
            for k in range(6):
                key = f"{conv}_err{k + 1}" + ("_tbrow" if lit and k < 2 else "") + ("_lminZr" if conv == "recon" and k == 3 else "")
                note(key, nv[k], ev[k], cell, 1e-16)
            if not lit:
                t = THR[cfg]; En, Ee = max(abs(v) for v in nv), max(abs(v) for v in ev)
                if (En <= t) != (Ee <= t): flips.append(dict(cell=cell, conv=conv, fixed=En, exact=Ee, threshold=t))
summary = dict(stats=stats, flips=flips, missing=missing,
               worst={k: sorted(v, reverse=True)[:5] for k, v in worst.items()})
json.dump(summary, open(OUT, "w"), indent=1)
print(f"{'quantity':24s} {'cells':>5s} {'max rel diff':>12s} {'> 1e-9':>7s}  cell")
for k in sorted(stats):
    s = stats[k]; print(f"{k:24s} {s['n']:5d} {s['max_rel']:12.2e} {s['beyond_1e9']:7d}  {s['cell'] or ''}")
print(f"verdict changes (fixed vs exact, max |DIMACS| at the cell's threshold): {len(flips)}"); [print("  ", f) for f in flips]
print(f"missing or invalid: {len(missing)}"); [print("  ", m) for m in missing[:20]]
