#!/usr/bin/env python3
"""Round 2 on the H200 (results/plato_h200_r2/) against BRISK's reference with the load-affected first runs replaced.

Phase A of round 2 (BRISK's reference, first runs) ran while the node was intermittently loaded: on the 63 instances
with repeats, the first runs were up to 2x the medians, while the candidates' first runs (phase B, later) match theirs.
The instances run once (over 100 s in the CPU campaign) therefore carry inflated reference times. Round 1's reference
(results/plato_h200/, holygpu8a12402, same binary and inputs) agrees with round 2's medians within 2 % on the 63
repeated instances, so its times stand in for the once-run ones. Prints the per-instance table (markdown) and the
totals: sums and shifted geometric means (shift 10 s, as the PLATO page) of every variant against that reference.
usage: combine_ref.py [round-2 summary.csv] [round-1 summary.csv]"""
import csv, math, os, sys
R2 = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/plato_h200_r2/summary.csv")
R1 = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/cuSKY/results/plato_h200/summary.csv")
a = {r["instance"]: r for r in csv.DictReader(open(R1))}
b = {r["instance"]: r for r in csv.DictReader(open(R2))}
f = lambda x: float(x) if x not in ("", None) else None
ST = {"OPTIMAL": "OPT", "SOLVED TO REDUCED ACCURACY": "RED", "NUMERICAL DIFFICULTIES": "ND"}
rows = []
for n, r in b.items():
    once = r.get("ref_runs") == "1" and f(r["ref_time"]) and f(r["ref_time"]) > 50
    ref = f(a[n]["ref_time"]) if once and n in a and f(a[n].get("ref_time")) else f(r["ref_time"])
    rows.append(dict(name=n, ref=ref, ref_src="r1" if once else "r2", ref2=f(r["ref_time"]), b22=f(a.get(n, {}).get("best_time")),
                     best2=f(r["best2_time"]), best2s=f(r["best2s_time"]), mfg=f(r.get("best2_mfg_time")),
                     st=[ST.get(r.get(v + "_status", ""), r.get(v + "_status", "")) for v in ("ref", "best2", "best2s")]))
rows.sort(key=lambda x: -x["ref"])
def sgm(v): return math.exp(sum(math.log(x + 10) for x in v) / len(v)) - 10
print("| instance | ref s | b22 (round 1) s | best2 s | best2s s | best2 vs ref | status (ref, best2, best2s) |")
print("|---|---|---|---|---|---|---|")
for x in rows:
    if x["ref"] < 10: continue
    mark = "*" if x["ref_src"] == "r1" else ""
    print(f"| {x['name']} | {x['ref']:.1f}{mark} | {x['b22']:.1f} | {x['best2']:.1f} | {x['best2s']:.1f} | {x['ref'] / x['best2']:.2f}x | {', '.join(x['st'])} |")
print("\n(* round 1's reference time: round 2's first run was load-affected)\n")
for v in ("ref", "ref2", "b22", "best2", "best2s"):
    vals = [x[v] for x in rows if x[v] is not None]
    if len(vals) != len(rows): print(f"{v}: {len(vals)} of {len(rows)} instances"); continue
    s = sum(vals); g = sgm(vals)
    rs = sum(x["ref"] for x in rows); rg = sgm([x["ref"] for x in rows])
    print(f"{v:7s} sum {s:8.1f} s ({rs / s:.2f}x)   shifted geometric mean {g:6.2f} s ({rg / g:.2f}x)")
