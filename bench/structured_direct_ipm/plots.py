#!/usr/bin/env python3
"""Plots of the structured Direct-IPM campaign, regenerated from results/structured_direct_ipm/{cells.csv, summary.csv}
and the ablation logs (2026-11-23). Two series throughout: A (the path off, gray) and B (CUSKY_STRUCT=1, crimson).
  plots/plato_qualified.png       PLATO75: qualified cells at 1e-4/1e-6/1e-8, node3 and sum, A against B
  plots/plato_ratio_<tol>.png     PLATO75: time B/A per instance qualified in both arms (node3)
  plots/plato_profile_<tol>.png   PLATO75: performance profiles (qualified-at-tolerance, node3), A and B
  plots/traj_time.png             PushT and PushBox: time against the horizon, A and B, per tolerance (research report only)
  plots/traj_accuracy.png         PushT and PushBox: max |DIMACS| (node3 and sum) against the horizon
usage: plots.py"""
import csv, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = os.path.expanduser("~/cuSKY"); OUT = os.path.join(R, "results/structured_direct_ipm"); P = os.path.join(OUT, "plots")
os.makedirs(P, exist_ok=True)
COL = {"A": "#6b7280", "B": "#a51c30"}
LAB = {"A": "A: structured path off", "B": "B: CUSKY_STRUCT=1"}
TOL = {"S4": "1e-4", "S6": "1e-6", "S8": "1e-8"}
PEN = 10800.0
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e5e7eb", "grid.linewidth": 0.6})


def b(v): return v == "True"
def f(v):
    try: return float(v)
    except (TypeError, ValueError): return None


cells = list(csv.DictReader(open(os.path.join(OUT, "cells.csv"))))
summ = list(csv.DictReader(open(os.path.join(OUT, "summary.csv"))))

# PLATO: qualified counts
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, norm in zip(axes, ("node3", "sum")):
    xs = range(3)
    for k, arm in enumerate("AB"):
        v = [int(next(s for s in summ if s["set"] == "plato" and s["tol"] == t and s["arm"] == arm)[f"qualified_{norm}"]) for t in TOL]
        bars = ax.bar([x + (k - 0.5) * 0.36 for x in xs], v, 0.34, color=COL[arm], label=LAB[arm])
        for bb, val in zip(bars, v): ax.text(bb.get_x() + bb.get_width() / 2, val + 0.8, str(val), ha="center", fontsize=8.5, color="#374151")
    ax.set_xticks(list(xs)); ax.set_xticklabels([f"max |DIMACS| ≤ {t}" for t in TOL.values()]); ax.set_title(f"{norm} normalization", fontsize=10)
    ax.set_ylim(0, 80)
axes[0].set_ylabel("instances qualified (of 75)"); axes[0].legend(frameon=False, fontsize=8.5, loc="lower left")
fig.suptitle("PLATO75: runs that ended normally and passed the independent check", fontsize=11); fig.tight_layout()
fig.savefig(os.path.join(P, "plato_qualified.png"), dpi=160); plt.close(fig)

# PLATO: B/A ratio and profiles
for tol in TOL:
    pa = {c["name"]: c for c in cells if c["set"] == "plato" and c["tol"] == tol and c["arm"] == "A"}
    pb = {c["name"]: c for c in cells if c["set"] == "plato" and c["tol"] == tol and c["arm"] == "B"}
    pts = [(f(pa[n]["time_s"]), f(pb[n]["time_s"]) / f(pa[n]["time_s"])) for n in pa if n in pb and b(pa[n]["qualified_node3"]) and b(pb[n]["qualified_node3"]) and f(pa[n]["time_s"]) and f(pb[n]["time_s"])]
    if pts:
        fig, ax = plt.subplots(figsize=(6, 3.4))
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=16, color=COL["B"])
        ax.axhline(1, color="#374151", lw=0.8); ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlabel("time with the path off (s)"); ax.set_ylabel("time B / time A")
        ax.set_title(f"PLATO75 at {TOL[tol]} (node3): {len(pts)} instances qualified in both arms", fontsize=10)
        fig.tight_layout(); fig.savefig(os.path.join(P, f"plato_ratio_{tol}.png"), dpi=160); plt.close(fig)
    # performance profile: tau -> share of instances solved within tau x the best of the two arms (unqualified: never)
    names = sorted(set(pa) & set(pb))
    best = {}
    for n in names:
        ts = [f(d[n]["time_s"]) for d in (pa, pb) if b(d[n]["qualified_node3"]) and f(d[n]["time_s"])]
        if ts: best[n] = min(ts)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    taus = [10 ** (i / 50) for i in range(0, 151)]
    for arm, d in (("A", pa), ("B", pb)):
        r = [f(d[n]["time_s"]) / best[n] for n in names if n in best and b(d[n]["qualified_node3"]) and f(d[n]["time_s"])]
        ax.step(taus, [sum(1 for x in r if x <= t) / max(len(names), 1) for t in taus], where="post", color=COL[arm], label=LAB[arm], lw=1.6)
    ax.set_xscale("log"); ax.set_ylim(0, 1.02); ax.set_xlabel("τ (time / the faster arm's time)"); ax.set_ylabel("share of the 75 instances")
    ax.set_title(f"PLATO75 performance profile, qualified at {TOL[tol]} (node3)", fontsize=10); ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(P, f"plato_profile_{tol}.png"), dpi=160); plt.close(fig)

# trajectory SDPs (research report only)
traj = [c for c in cells if c["set"] == "traj"]
if traj:
    fams = ["PushT", "PushBox"]
    for what, fn in (("time", "traj_time.png"), ("accuracy", "traj_accuracy.png")):
        fig, axes = plt.subplots(2, 3, figsize=(11, 6), sharex="row")
        for i, fam in enumerate(fams):
            for j, tol in enumerate(TOL):
                ax = axes[i][j]
                for arm in "AB":
                    rows = sorted((c for c in traj if c["name"].startswith(fam + "_") and c["tol"] == tol and c["arm"] == arm), key=lambda c: int(c["name"][-3:]))
                    if what == "time":
                        xs = [int(c["name"][-3:]) for c in rows if b(c["ended_normally"])]; ys = [f(c["time_s"]) for c in rows if b(c["ended_normally"])]
                        ax.plot(xs, ys, "o-", color=COL[arm], label=LAB[arm], ms=4)
                        xf = [int(c["name"][-3:]) for c in rows if not b(c["ended_normally"])]
                        if xf: ax.plot(xf, [3600] * len(xf), "x", color=COL[arm], ms=7)
                        ax.set_yscale("log"); ax.set_ylabel("wall time (s); × = not solved")
                    else:
                        for norm, mk in (("node3", "o-"), ("sum", "s--")):
                            xs = [int(c["name"][-3:]) for c in rows if f(c.get(f"max_{norm}"))]; ys = [f(c[f"max_{norm}"]) for c in rows if f(c.get(f"max_{norm}"))]
                            ax.plot(xs, ys, mk, color=COL[arm], ms=4, label=f"{arm} {norm}")
                        ax.axhline(float(TOL[tol]), color="#374151", lw=0.8); ax.set_yscale("log"); ax.set_ylabel("max |DIMACS|")
                ax.set_title(f"{fam}, {TOL[tol]}", fontsize=10); ax.set_xlabel("horizon N")
        axes[0][0].legend(frameon=False, fontsize=8)
        fig.tight_layout(); fig.savefig(os.path.join(P, fn), dpi=160); plt.close(fig)
print("plots written to", P)
