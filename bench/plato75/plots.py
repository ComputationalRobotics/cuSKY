#!/usr/bin/env python3
"""Plots of the cuSKY vs cuLoRADS comparison from <dir>/analysis/plato75_analysis.json and plato75_runs.csv
(analyze.py): performance profiles, time scatter, speed-up distribution, accuracy vs time, GPU memory, SGM10 and
totals, outcomes, families. Writes <dir>/analysis/plots/*.png and *.svg. <dir> = $PLATO75_DIR or results/plato75.
Colours: one fixed hue per solver (cuSKY blue, cuLoRADS orange: a pair that stays distinct under the common colour
vision deficiencies), text in neutral ink, thin marks, no dual axes; every chart also has its table (the CSVs).
usage: plots.py"""
import csv, json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

R = os.environ.get("PLATO75_DIR", os.path.expanduser("~/cuSKY/results/plato75"))
A = os.path.join(R, "analysis"); P = os.path.join(A, "plots"); os.makedirs(P, exist_ok=True)
an = json.load(open(os.path.join(A, "plato75_analysis.json")))
COL = {"cuSKY": "#1f6fd1", "cuLoRADS": "#e07b16"}
INK, INK2, GRID = "#1f2328", "#57606a", "#d0d7de"
PEN = 10800.0
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "figure.dpi": 150, "savefig.bbox": "tight"})
VIEWS = [("A", "A: PLATO-style (defaults)"), ("B", "B: max DIMACS <= 1e-4"), ("C", "C: max DIMACS <= 1e-6"), ("D", "D: max DIMACS <= 1e-8")]
rows = {vk: [] for vk, _ in VIEWS}
for inst in an["instances"]:
    for vk, _ in VIEWS:
        a, b = inst.get(f"{vk}_cusky_time"), inst.get(f"{vk}_culorads_time")
        if a is None or b is None: continue
        rows[vk].append(dict(instance=inst["instance"], family=inst["family"], cs=a, cl=b, csr=inst.get(f"{vk}_cusky_raw_time"),
                             clr=inst.get(f"{vk}_culorads_raw_time"), csf=inst.get(f"{vk}_cusky_flag"), clf=inst.get(f"{vk}_culorads_flag"),
                             cse=inst.get(f"{vk}_cusky_maxerr"), cle=inst.get(f"{vk}_culorads_maxerr"),
                             csm=inst.get(f"{vk}_cusky_gpumem_mib"), clm=inst.get(f"{vk}_culorads_gpumem_mib")))


def save(fig, name):
    for ext in ("png", "svg"): fig.savefig(os.path.join(P, f"{name}.{ext}"))
    plt.close(fig)


def solved(flag, vk):
    return flag in ("", "a") if vk == "A" else flag == "ok"


# 1. performance profiles (Dolan-More): fraction of instances solved within tau x the best time
fig, axs = plt.subplots(2, 2, figsize=(9, 6.4), sharey=True)
for ax, (vk, title) in zip(axs.ravel(), VIEWS):
    rs = rows[vk]; ax.set_title(title, color=INK, fontsize=9, loc="left")
    if not rs: ax.text(0.5, 0.5, "no data", ha="center", transform=ax.transAxes, color=INK2); continue
    rats = {}
    for who, key, fk in (("cuSKY", "cs", "csf"), ("cuLoRADS", "cl", "clf")):
        rat = []
        for r in rs:
            best = min(r["cs"] if solved(r["csf"], vk) else math.inf, r["cl"] if solved(r["clf"], vk) else math.inf)
            mine = r[key] if solved(r[fk], vk) else math.inf
            rat.append(mine / best if math.isfinite(best) and best > 0 else math.inf)
        rats[who] = np.array(rat)
    fin = np.concatenate([x[np.isfinite(x)] for x in rats.values()])
    top = max(3, math.ceil(math.log10(fin.max())) if fin.size else 3)          # the axis reaches the largest finite ratio
    taus = np.logspace(0, top, 600)
    for who, rat in rats.items():
        ax.step(taus, [(rat <= t).mean() for t in taus], where="post", color=COL[who], lw=2, label=who)
    ax.set_xscale("log"); ax.set_ylim(0, 1.02); ax.set_xlabel("time ratio to the faster solver (tau)")
    ax.set_ylabel("fraction of instances")
axs[0, 0].legend(loc="lower right")
fig.suptitle("Performance profiles (an unsolved instance never counts)", color=INK, fontsize=10, x=0.01, ha="left")
fig.tight_layout(); save(fig, "performance_profiles")

# 2. time scatter (counted times: penalties at 10,800 s), one panel per view
fig, axs = plt.subplots(2, 2, figsize=(9, 8.4))
for ax, (vk, title) in zip(axs.ravel(), VIEWS):
    rs = rows[vk]; ax.set_title(title, color=INK, fontsize=9, loc="left")
    if not rs: continue
    groups = {"both solved": ([], "o", INK2, INK2), "only cuSKY solved": ([], "s", COL["cuSKY"], COL["cuSKY"]),
              "only cuLoRADS solved": ([], "D", COL["cuLoRADS"], COL["cuLoRADS"]), "neither solved": ([], "x", INK2, INK2)}
    for r in rs:
        a, b = solved(r["csf"], vk), solved(r["clf"], vk)
        g = "both solved" if a and b else "only cuSKY solved" if a else "only cuLoRADS solved" if b else "neither solved"
        groups[g][0].append((r["cs"], r["cl"]))
    for g, (pts, mk, fc, ec) in groups.items():
        if not pts: continue
        x, y = zip(*pts)
        ax.scatter(x, y, s=22, marker=mk, facecolors=fc if mk not in ("x",) else fc, edgecolors="white" if mk != "x" else None,
                   linewidths=0.6 if mk != "x" else 1.2, label=f"{g} ({len(pts)})", zorder=3)
    lo, hi = 0.1, 2.5e4
    ax.plot([lo, hi], [lo, hi], color=INK2, lw=0.8, ls="--", zorder=1)
    for f in (10, 100):
        ax.plot([lo, hi], [lo * f, hi * f], color=GRID, lw=0.8, ls=":", zorder=1); ax.plot([lo, hi], [lo / f, hi / f], color=GRID, lw=0.8, ls=":", zorder=1)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xlabel("cuSKY time, s (unsolved: 10,800)"); ax.set_ylabel("cuLoRADS time, s (unsolved: 10,800)")
    ax.legend(loc="lower right", fontsize=7.5)
fig.suptitle("Median-run primary times per instance. Above the dashed diagonal: cuSKY faster; below: cuLoRADS faster; dotted: 10x and 100x",
             color=INK, fontsize=9, x=0.01, ha="left")
fig.tight_layout(); save(fig, "time_scatter")

# 3. speed-up distribution, view A, primary raw times of the instances both solvers finished (flags "" or "a")
rep = {i["instance"]: (i.get("A_cusky_reported_raw_time"), i.get("A_culorads_reported_raw_time")) for i in an["instances"]}   # median run by reported time
rs = [r for r in rows["A"] if solved(r["csf"], "A") and solved(r["clf"], "A") and r["csr"] and r["clr"]]
if rs:
    fig, axs = plt.subplots(2, 1, figsize=(9, 7.4))
    for ax, lab, key in ((axs[0], "end-to-end process times (primary)", lambda r: r["clr"] / r["csr"]),
                         (axs[1], "the solvers' own reported times (PLATO lists these)",
                          lambda r: (rep[r["instance"]][1] / rep[r["instance"]][0]) if all(rep[r["instance"]]) else None)):
        rr = sorted([r for r in rs if key(r)], key=key)
        sp = np.array([key(r) for r in rr])
        ax.bar(range(len(sp)), np.log10(sp), width=0.8, color=[COL["cuSKY"] if s > 1 else COL["cuLoRADS"] for s in sp], edgecolor="white", linewidth=0.5)
        ax.axhline(0, color=INK2, lw=0.8)
        ax.set_xticks(range(len(sp))); ax.set_xticklabels([r["instance"][:18] for r in rr], rotation=90, fontsize=5.5)
        yt = [-3, -2, -1, 0, 1, 2, 3]; ax.set_yticks(yt); ax.set_yticklabels([f"{10.0 ** t:g}x" for t in yt])
        ax.set_ylim(min(-1, math.floor(np.log10(sp).min())), max(1, math.ceil(np.log10(sp).max())))
        ax.set_ylabel("cuLoRADS time / cuSKY time")
        ax.set_title(f"View A, {lab}: cuSKY faster on {int((sp > 1).sum())} (blue), cuLoRADS on {int((sp < 1).sum())} (orange); median {float(np.median(sp)):.2f}x",
                     color=INK, fontsize=9, loc="left")
        ax.grid(axis="x", visible=False)
    fig.tight_layout(); save(fig, "speedup_distribution")

# 4. accuracy vs time, one panel per view: every timed run's recomputed max |DIMACS| (official normalization)
runs = list(csv.DictReader(open(os.path.join(A, "plato75_runs.csv"))))
CFG = {"A": ("S8", "L5"), "B": ("S4", "L4"), "C": ("S6", "L6"), "D": ("S8D", "L8")}
fig, axs = plt.subplots(2, 2, figsize=(9, 7.2), sharey=True)
for ax, (vk, title) in zip(axs.ravel(), VIEWS):
    ax.set_title(title, color=INK, fontsize=9, loc="left")
    for who, cfg, mk in (("cuSKY", CFG[vk][0], "o"), ("cuLoRADS", CFG[vk][1], "D")):
        pts = [(float(r["inner_wall_s"]), float(r["max_dimacs_official"])) for r in runs if r["config"] == cfg and r["inner_wall_s"] and r["max_dimacs_official"]]
        if pts:
            x, y = zip(*pts)
            ax.scatter(x, np.maximum(y, 1e-16), s=14, marker=mk, color=COL[who], edgecolors="white", linewidths=0.4, label=f"{who} ({cfg})", alpha=0.9, zorder=3)
    for thr in (1e-4, 1e-6, 1e-8):
        ax.axhline(thr, color=INK2, lw=0.7, ls="--", zorder=1); ax.text(0.12, thr * 1.6, f"{thr:g}", fontsize=7, color=INK2)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.1, 2e4); ax.set_ylim(1e-16, 1e7)
    ax.set_xlabel("time, s"); ax.set_ylabel("recomputed max |DIMACS| (node3)")
    ax.legend(loc="upper right", fontsize=7.5)
fig.tight_layout(); save(fig, "accuracy_vs_time")

# 5. peak GPU memory, view A (whole device in use during the run, minus the base before it)
rs = [r for r in rows["A"] if r["csm"] is not None and r["clm"] is not None]
if rs:
    fig, ax = plt.subplots(figsize=(5.2, 5.0))
    x = np.maximum([r["csm"] for r in rs], 1); y = np.maximum([r["clm"] for r in rs], 1)
    ax.scatter(x, y, s=20, color=INK2, edgecolors="white", linewidths=0.5, zorder=3)
    lo, hi = 1, 2e5
    ax.plot([lo, hi], [lo, hi], color=INK2, lw=0.8, ls="--")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xlabel("cuSKY peak GPU memory, MiB (1 = none: CPU path)"); ax.set_ylabel("cuLoRADS peak GPU memory, MiB")
    ax.axvline(143771, color=GRID, lw=0.8); ax.axhline(143771, color=GRID, lw=0.8)
    ax.text(150000, 1.5, "H200: 143,771 MiB", rotation=90, fontsize=7, color=INK2, va="bottom")
    lab = {"theta123": ("theta123", (-24, 14)), "theta102": ("theta102", (-8, -24)), "AlH_1-Sigma+_STO-6GN14r20g1T2_5": ("AlH", (-6, 24)),
           "neosfbr30e8": ("neosfbr30e8", (10, -16)), "diamond_patch": ("diamond_patch", (-88, -26)), "biomedP": ("biomedP", (-64, 20))}
    for r in rs:
        if r["instance"] in lab:
            name, off = lab[r["instance"]]
            ax.annotate(name, (max(r["csm"], 1), max(r["clm"], 1)), fontsize=6.5, color=INK2, xytext=off,
                        textcoords="offset points", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.5))
    ax.set_title("Peak GPU memory, view A runs", color=INK, fontsize=9, loc="left")
    fig.tight_layout(); save(fig, "gpu_memory")

# 6. SGM10 and summed counted times per view (two panels; one axis each)
vs = [vk for vk, _ in VIEWS if an["views"].get(vk, {}).get("cusky_sgm10") is not None]
if vs:
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4))
    w = 0.38; xs = np.arange(len(vs))
    for ax, key, lab in ((axs[0], "sgm10", "SGM10 of counted times, s"), (axs[1], "sum_counted_s", "sum of counted times, h")):
        for k, who in enumerate(("cusky", "culorads")):
            vals = [an["views"][vk][f"{who}_{key}"] / (3600 if key.startswith("sum") else 1) for vk in vs]
            b = ax.bar(xs + (k - 0.5) * w, vals, width=w - 0.04, color=COL["cuSKY" if who == "cusky" else "cuLoRADS"],
                       label="cuSKY" if who == "cusky" else "cuLoRADS")
            for xi, v in zip(xs + (k - 0.5) * w, vals): ax.text(xi, v * 1.08, f"{v:,.0f}" if v >= 100 else f"{v:.3g}", ha="center", va="bottom", fontsize=7, color=INK)
        ax.set_yscale("log"); ax.set_ylim(top=ax.get_ylim()[1] * 3)
        ax.set_xticks(xs); ax.set_xticklabels([f"view {vk}" for vk in vs]); ax.set_ylabel(lab + " (log scale)"); ax.grid(axis="x", visible=False)
    axs[0].legend(loc="upper left")
    fig.suptitle("Shifted geometric means (shift 10 s) and totals; unsolved = 10,800 s", color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); save(fig, "sgm_and_totals")

# 7. outcomes per view and solver
fig, ax = plt.subplots(figsize=(9, 3.6))
cats = [("solved", "#2f3b45"), ("a (1e-4 < err <= 1e-2)", "#8c959f"), ("f / unsolved", "#c9d1d9"), ("t (time limit)", "#ffffff")]
ylabels, k = [], 0
for vk, title in VIEWS:
    v = an["views"].get(vk, {})
    for who in ("cusky", "culorads"):
        fl = v.get(f"{who}_flags") or {}
        if vk == "A": cnt = [fl.get("", 0), fl.get("a", 0), fl.get("f", 0) + fl.get("m", 0), fl.get("t", 0)]
        else: cnt = [fl.get("ok", 0), 0, fl.get("unsolved", 0), fl.get("t", 0)]
        left = 0
        for (lab, c), n in zip(cats, cnt):
            ax.barh(k, n, left=left, color=c, edgecolor=INK2 if c == "#ffffff" else "white", linewidth=0.6, label=lab if k == 0 else None)
            if n: ax.text(left + n / 2, k, str(n), ha="center", va="center", fontsize=7, color="white" if c == "#2f3b45" else INK)
            left += n
        ylabels.append(f"{vk}  {'cuSKY' if who == 'cusky' else 'cuLoRADS'}"); k += 1
ax.set_yticks(range(k)); ax.set_yticklabels(ylabels); ax.invert_yaxis(); ax.set_xlabel("instances"); ax.grid(axis="y", visible=False)
ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=7.5)
fig.tight_layout(); save(fig, "outcomes")

# 8. families: SGM10 ratio cuLoRADS / cuSKY per family, views A and D (log axis; > 1: cuSKY faster)
fams = sorted(set().union(*[set(an["views"].get(vk, {}).get("families", {}).keys()) for vk, _ in VIEWS]))
if fams:
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(fams) + 1.2))
    for j, (vk, mk) in enumerate((("A", "o"), ("B", "^"), ("C", "s"), ("D", "D"))):
        fv = an["views"].get(vk, {}).get("families", {})
        for i, f in enumerate(fams):
            if f not in fv: continue
            r = fv[f]["culorads_sgm10"] / fv[f]["cusky_sgm10"]
            ax.scatter(r, i + (j - 1.5) * 0.16, marker=mk, s=24, color=COL["cuSKY"] if r > 1 else COL["cuLoRADS"], edgecolors="white", linewidths=0.4,
                       label=f"view {vk}" if i == 0 else None, zorder=3)
    ax.axvline(1, color=INK2, lw=0.8)
    ax.set_yticks(range(len(fams))); ax.set_yticklabels([f"{f} ({an['views']['A']['families'].get(f, {}).get('n', '?')})" for f in fams])
    ax.set_xscale("log"); ax.set_xlabel("SGM10 cuLoRADS / SGM10 cuSKY  (> 1: cuSKY faster, blue; < 1: cuLoRADS faster, orange)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=7.5, ncol=4); ax.invert_yaxis()
    fig.tight_layout(); save(fig, "families")
print("plots:", sorted(os.listdir(P)))

# 9. structure vs relative speed (view A): log10(cuLoRADS time / cuSKY time) against size, and against the rank of
#    cuLoRADS's factors relative to the order of the largest block
stx = an.get("structure", {}).get("instances", [])
if stx:
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.6), sharey=True)
    for ax, key, lab, logx in ((axs[0], "m", "constraints m", True), (axs[1], "psd_max", "largest PSD block order n", True),
                               (axs[2], "culorads_rank_ratio", "cuLoRADS factor rank / n", True)):
        pts = [(s[key], s["log10_ratio"]) for s in stx if s.get(key)]
        if not pts: continue
        x, y = zip(*pts)
        ax.scatter(x, y, s=18, c=[COL["cuSKY"] if v > 0 else COL["cuLoRADS"] for v in y], edgecolors="white", linewidths=0.4, zorder=3)
        ax.axhline(0, color=INK2, lw=0.8)
        if logx: ax.set_xscale("log")
        sp = an["structure"]["spearman"].get(key, {}).get("spearman")
        ax.set_xlabel(lab); ax.set_title(f"Spearman {sp:+.2f}" if sp is not None else "", color=INK, fontsize=9, loc="left")
    yt = [-2, -1, 0, 1, 2, 3]; axs[0].set_yticks(yt); axs[0].set_yticklabels([f"{10.0 ** t:g}x" for t in yt])
    axs[0].set_ylabel("cuLoRADS time / cuSKY time (view A)")
    fig.suptitle("View A primary times of the instances both solvers finished on their own, at any accuracy (blue: cuSKY faster, orange: cuLoRADS faster)",
                 color=INK, fontsize=9, x=0.01, ha="left")
    fig.tight_layout(); save(fig, "structure")
    print("plots: structure")

# 10. which normalization tracks objective accuracy: every timed run of the default configurations (S8, L5); relative
#     objective error against the reference (BRISK 1.6.5 on the same file) vs the recomputed max |DIMACS|
pts = {who: [] for who in ("cuSKY", "cuLoRADS")}
REL = {i["instance"]: i.get("reference_status") == "OPTIMAL" and i.get("reference_agreement") == "agrees <= 1e-6" for i in an["instances"]}
for r in runs:
    if r["config"] not in ("S8", "L5") or not r["obj_rel_err_vs_ref"] or not r["max_dimacs_official"]: continue
    pts["cuSKY" if r["config"] == "S8" else "cuLoRADS"].append((float(r["max_dimacs_official"]), float(r["max_dimacs_sum"]), float(r["obj_rel_err_vs_ref"]),
                                                                REL.get(r["instance"], False)))
if any(pts.values()):
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4), sharey=True)
    for ax, j, lab in ((axs[0], 0, "node3: 1 + max|b_i|, 1 + max|C_ij|"), (axs[1], 1, "sum: 1 + sum|b_i|, 1 + sum|C_ij|")):
        for who, mk in (("cuSKY", "o"), ("cuLoRADS", "D")):
            for rel in (True, False):
                q = [p for p in pts[who] if p[3] == rel]
                if not q: continue
                x = np.maximum([p[j] for p in q], 1e-16); y = np.maximum([p[2] for p in q], 1e-16)
                ax.scatter(x, y, s=14 if rel else 18, marker=mk, facecolors=COL[who] if rel else "none", edgecolors="white" if rel else COL[who],
                           linewidths=0.4 if rel else 0.9, label=f"{who}" + ("" if rel else " (reference not certain)"), zorder=3)
        ax.plot([1e-16, 1e4], [1e-16, 1e4], color=INK2, lw=0.8, ls="--", zorder=1)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(1e-14, 1e4); ax.set_ylim(1e-16, 1e1)
        ax.set_xlabel(f"recomputed max |DIMACS| ({lab})", fontsize=8); ax.set_title(["node3 (official)", "sum (solvers' own)"][j], color=INK, fontsize=9, loc="left")
    axs[0].set_ylabel("relative objective error vs reference (0 drawn at 1e-16)"); axs[0].legend(loc="upper left", fontsize=7.5)
    fig.suptitle("Defaults (S8, L5), every timed run: does a small error measure mean an accurate objective?", color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout(); save(fig, "objective_vs_dimacs")
    print("plots: objective_vs_dimacs")
