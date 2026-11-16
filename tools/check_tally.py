#!/usr/bin/env python3
"""Tally of the independent DIMACS checks of the H200 campaign (results/plato_h200/check/<variant>/<name>.json):
per variant how many agree with their logs, the largest recomputed error, and the instances where a variant's
recomputed error exceeds BRISK's own (ref) by more than 10x and 1e-8.
usage: check_tally.py [check dir]"""
import glob, json, os, sys
D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/plato_h200/check")
res = {}
for v in sorted(os.listdir(D)):
    if not os.path.isdir(os.path.join(D, v)): continue
    for f in glob.glob(os.path.join(D, v, "*.json")):
        try: r = json.load(open(f))
        except Exception: continue
        res.setdefault(v, {})[os.path.basename(f)[:-5]] = r
for v, rr in res.items():
    ag = sum(1 for r in rr.values() if r.get("agrees_with_log") is True)
    dis = [n for n, r in rr.items() if r.get("agrees_with_log") is False]
    mx = max((r.get("max_abs_Z_from_y", 0) for r in rr.values()), default=0)
    print(f"{v}: {len(rr)} checked, {ag} agree with their logs; disagree: {dis or 'none'}; largest recomputed error {mx:.1e}")
if "ref" in res:
    for v in res:
        if v == "ref": continue
        worse = [(n, r["max_abs_Z_from_y"], res["ref"][n]["max_abs_Z_from_y"]) for n, r in res[v].items()
                 if n in res["ref"] and r.get("max_abs_Z_from_y", 0) > max(10 * res["ref"][n].get("max_abs_Z_from_y", 0), 1e-8)]
        print(f"{v}: recomputed error above 10x ref's and 1e-8: " + (", ".join(f"{n} {a:.1e} (ref {b:.1e})" for n, a, b in worse) or "none"))
