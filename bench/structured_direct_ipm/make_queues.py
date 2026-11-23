#!/usr/bin/env python3
"""The queues of the structured Direct-IPM A/B campaign (2026-11-23): one item per (instance, tolerance), naming both
arms ("A_S8,B_S8|name|input"); the arms' order alternates from item to item (A first on even items, B first on odd
ones), so neither arm always reads its input cold. Items are ordered by the instance's earlier Direct-IPM wall time at
the same tolerance (results/plato75_direct_ipm_native_z/runs/runs.tsv, Direct-S4/S6/S8, longest first) so that the
long cells start first; the trajectory SDPs (never run at S4/S6 before) by size, largest first.
Writes queue_plato.txt, queue_traj.txt, queue_pilot.txt next to this script."""
import csv, os, collections
R = os.path.expanduser("~/cuSKY"); B = os.path.join(R, "bench/structured_direct_ipm")
CANON = "/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical"
SD = "/n/netscratch/hankyang_lab/Lab/yukuanwei/spot_horizons_sdp"
man = list(csv.DictReader(open(os.path.join(R, "results/plato75/manifest.csv"))))
names = [r["file"] for r in man]
assert len(names) == 75, len(names)
def inp(n):
    for ext in (".dat-s", ".mat"):
        p = os.path.join(CANON, n + ext)
        if os.path.exists(p): return p
    raise SystemExit(f"no input for {n}")
wall = collections.defaultdict(float)
for r in csv.DictReader(open(os.path.join(R, "results/plato75_direct_ipm_native_z/runs/runs.tsv")), delimiter="\t"):
    if r["config"] in ("Direct-S4", "Direct-S6", "Direct-S8"):
        try: wall[(r["config"][-2:], r["instance"])] = max(wall[(r["config"][-2:], r["instance"])], float(r["wall_s"]))
        except ValueError: pass
items = []
for tol in ("S4", "S6", "S8"):
    for n in names: items.append((wall.get((tol, n), 0.0), tol, n, inp(n)))
items.sort(key=lambda t: (-t[0], t[1], t[2]))
def line(k, tol, n, p): return (f"A_{tol},B_{tol}" if k % 2 == 0 else f"B_{tol},A_{tol}") + f"|{n}|{p}"
with open(os.path.join(B, "queue_plato.txt"), "w") as f:
    for k, (w, tol, n, p) in enumerate(items): f.write(line(k, tol, n, p) + "\n")
traj = [("PushT", v) for v in (80, 50, 20, 10, 5)] + [("PushBox", v) for v in (300, 200, 100, 50, 20)]
titems = []
for fam, v in traj:
    for tol in ("S8", "S6", "S4"): titems.append((tol, f"{fam}_N{v:03d}", os.path.join(SD, fam, f"{fam}_N{v:03d}.mat")))
titems.sort(key=lambda t: (-int(t[1][-3:]) * (3 if t[1].startswith("PushT") else 1), t[0]))
with open(os.path.join(B, "queue_traj.txt"), "w") as f:
    for k, (tol, n, p) in enumerate(titems): f.write(line(k, tol, n, p) + "\n")
print(f"queue_plato.txt: {len(items)} items; queue_traj.txt: {len(titems)} items; plato items with no earlier time: {sum(1 for t in items if t[0] == 0)}")
