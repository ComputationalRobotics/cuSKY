#!/usr/bin/env python3
"""The campaign's instance queue (bench/plato75/queue.txt: "position|instance|canonical input"), longest expected
cost first so the jobs that share the queue finish together. Expected cost of an instance = 3 x cuSKY's time in the
final 73-instance campaign (cand8 median; 60 s when absent) + 4 x min(PLATO's cuLoRADS time on the B200, 3,600 s)
(a failure "f" or time-out "t" on the page counts 3,600 s). Only the ORDER uses these estimates.
usage: make_queue.py"""
import csv, json, os, re
R = os.path.expanduser("~/cuSKY")
man = json.load(open(os.path.join(R, "results/plato75/manifest.json")))
pi = {r["file"]: r for r in csv.DictReader(open("/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/analysis/per_instance.csv"))}
cs = {}
p = os.path.join(R, "results/plato_h200_final/summary_final.csv")
for r in csv.DictReader(open(p)):
    if r["accuracy"].startswith("1e-8"): cs[r["instance"]] = float(r["cand_time"])
rows = []
for m in man:
    n = m["file"]
    lr = (pi.get(n) or {}).get("page_cuLoRADS", "") if n in pi else ("1" if n.startswith("prob_2_4") else "")
    mt = re.match(r"^(\d+(?:\.\d+)?)", lr or "")
    tl = min(float(mt.group(1)), 3600.0) if mt else 3600.0
    rows.append((3 * cs.get(n, 60.0) + 4 * tl, n, m["input"]))
rows.sort(reverse=True)
with open(os.path.join(R, "bench/plato75/queue.txt"), "w") as f:
    for k, (c, n, inp) in enumerate(rows):
        f.write(f"{k}|{n}|{inp}\n")
print(f"{len(rows)} instances; expected total {sum(c for c, _, _ in rows) / 3600:.1f} h (estimate for ordering only)")
for c, n, _ in rows[:8]: print(f"  {n}: {c:.0f} s")
