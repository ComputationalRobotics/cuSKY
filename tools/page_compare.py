#!/usr/bin/env python3
"""Rough placement of the H200 campaign's candidate on the PLATO page (other machines: indicative only).
usage: page_compare.py results/plato_h200/summary.csv"""
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
faster = []; within2 = []; slower = []
for r in rows:
    try: b = float(r["best_time"]); pb = float(r["page_best_time"]); code = r["page_best_code"]
    except Exception: continue
    if r["best_status"] not in ("OPTIMAL", "SOLVED TO REDUCED ACCURACY"): continue
    (faster if b < pb else within2 if b < 2 * pb else slower).append((r["instance"], b, code, pb))
print(f"candidate (H200 node, accurate result) faster than the page's fastest accurate code: {len(faster)}; within 2x: {len(within2)}; slower: {len(slower)} (of {len(faster)+len(within2)+len(slower)})")
print("slower by more than 2x, largest page gap first:")
for n, b, c, pb in sorted(slower, key=lambda x: -x[1] / x[3])[:14]: print(f"  {n:34s} {b:7.1f} s  vs {c} {pb:.0f} s")
