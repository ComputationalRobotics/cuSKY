#!/usr/bin/env python3
"""Figures of the random-POP benchmark (bench/random_pop) from results/random_pop/analysis.json (analyze.py): PNG + PDF
into results/random_pop/plots/. Measured values only: attempted-but-unsolved cells are drawn as open 'x' markers at their
measured time (never at a penalty), cells not attempted (RESOURCE_INFEASIBLE) as a shaded band with a label, missing
data are absent. Colors: the validated categorical slots 1-3 (dataviz reference palette, light surface; all-pairs
CVD Delta E >= 9.2): cuSKY-moment blue, cuSKY-SOS orange, cuLoRADS-moment aqua; every series also has its own marker
(secondary encoding) and a legend; raw = filled markers / solid lines, scaled = open markers / thinner lines.
usage: plots.py   (environment: RP_RESULTS, RP_OUT)"""
import json, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
RES = os.environ.get("RP_RESULTS", os.path.join(R, "results", "random_pop"))
OUT = os.path.join(os.environ.get("RP_OUT", RES), "plots")
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
SERIES = {("cuSKY", "moment"): dict(color="#2a78d6", marker="o", label="cuSKY, moment SDP"),
          ("cuSKY", "sos"): dict(color="#eb6834", marker="s", label="cuSKY, SOS SDP"),
          ("cuLoRADS", "moment"): dict(color="#1baf7a", marker="^", label="cuLoRADS, moment SDP")}
TARGETS = [(1e-4, "1e-4 (S4 / L4)"), (1e-6, "1e-6 (S6 / L6)"), (1e-8, "1e-8 (S8 / L8)")]
NS = [10, 15, 20, 25, 30, 35, 40, 50, 60]
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK, "axes.linewidth": 0.8,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "grid.linestyle": "-",
                     "axes.facecolor": SURF, "figure.facecolor": "white", "legend.frameon": False, "axes.titlesize": 9.5, "axes.titleweight": "bold",
                     "savefig.dpi": 200, "lines.linewidth": 1.6})


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), bbox_inches="tight")
    plt.close(fig)


def cells_of(A, solver, form, target=None, variant=None):
    return [c for c in A["cells"] if c["solver"] == solver and c["formulation"] == form and (target is None or c["target"] == target)
            and (variant is None or c["variant"] == variant)]


def mk(solver, form, variant, ok=True):
    s = SERIES[(solver, form)]
    if not ok:
        return dict(marker="x", color=s["color"], markersize=6, linestyle="none", markeredgewidth=1.4)
    return dict(marker=s["marker"], color=s["color"], markersize=5.5 if variant == "raw" else 5.0,
                markerfacecolor=s["color"] if variant == "raw" else "white", markeredgecolor=s["color"], markeredgewidth=1.2)


def excluded_band(ax, solver, form, A):
    """shade the n range where the solver-form was not attempted (RESOURCE_INFEASIBLE)"""
    ex = sorted({c["n"] for c in cells_of(A, solver, form) if c["outcome"] == "RESOURCE_INFEASIBLE"})
    return ex


def fig_runtime_vs_n(A):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True)
    for ax, (thr, tl) in zip(axes, TARGETS):
        for (sv, fm), st in SERIES.items():
            for var, ls, lw in (("raw", "-", 1.6), ("scaled", "--", 1.1)):
                cc = sorted(cells_of(A, sv, fm, thr, var), key=lambda c: c["n"])
                xs = [c["n"] for c in cc]; ys = [c["primary_wall_s"] if c.get("qualified") else float("nan") for c in cc]
                ax.plot(xs, ys, linestyle=ls, linewidth=lw, color=st["color"], **{k: v for k, v in mk(sv, fm, var).items() if k != "color"})
                fx = [c["n"] for c in cc if c["attempted"] and not c.get("qualified")]; fy = [c["primary_wall_s"] for c in cc if c["attempted"] and not c.get("qualified")]
                if fx: ax.plot(fx, fy, **mk(sv, fm, var, ok=False))
        ax.axhline(3600, color=MUTED, linewidth=0.8); ax.text(10, 3600 * 1.15, "3,600 s limit", color=INK2, fontsize=7.5)
        ax.set_yscale("log"); ax.set_xlabel("polynomial dimension n"); ax.set_title(f"target {tl}")
        ax.set_xticks(NS)
    axes[0].set_ylabel("end-to-end wall time (s)")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"]) for st in SERIES.values()]
    handles += [Line2D([], [], color=INK2, marker="o", linestyle="-", label="raw (filled, solid)"),
                Line2D([], [], color=INK2, marker="o", markerfacecolor="white", linestyle="--", linewidth=1.1, label="scaled (open, dashed)"),
                Line2D([], [], color=INK2, marker="x", linestyle="none", label="attempted, not qualified (measured time)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.13), fontsize=8)
    fig.suptitle("Time to an independently verified solution (node3 max error <= target); cuSKY not attempted where its Schur complement exceeds the H200", fontsize=9, color=INK)
    save(fig, "runtime_vs_n")


def fig_success(A):
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    groups = [(sv, fm) for (sv, fm) in SERIES]
    width = 0.12; x0 = 0
    xt, xl = [], []
    for ti, (thr, tl) in enumerate(TARGETS):
        for gi, (sv, fm) in enumerate(groups):
            for vi, var in enumerate(("raw", "scaled")):
                cc = cells_of(A, sv, fm, thr, var)
                q = sum(bool(c.get("qualified")) for c in cc); att = sum(c["attempted"] for c in cc)
                ss = sum(bool(c.get("solver_success")) for c in cc if c["attempted"])
                x = ti * 1.0 + (gi * 2 + vi) * (width + 0.015) - 0.43
                st = SERIES[(sv, fm)]
                ax.bar(x, att, width, color="none", edgecolor=st["color"], linewidth=0.9)
                ax.bar(x, q, width, color=st["color"] if var == "raw" else "white", edgecolor=st["color"], linewidth=0.9,
                       hatch=None if var == "raw" else "////")
                ax.plot([x - width / 2, x + width / 2], [ss, ss], color=INK, linewidth=1.0)
        xt.append(ti * 1.0 - 0.43 + 2.5 * (width + 0.015)); xl.append(tl)
    ax.set_xticks(xt); ax.set_xticklabels(xl); ax.set_ylabel("instances (of 9 per variant)")
    ax.set_ylim(0, 9.8); ax.set_yticks(range(0, 10)); ax.grid(axis="x", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=st["color"], label=st["label"]) for st in SERIES.values()]
    handles += [plt.Rectangle((0, 0), 1, 1, facecolor="white", edgecolor=INK2, hatch="////", label="scaled (hatched)"),
                plt.Rectangle((0, 0), 1, 1, facecolor="none", edgecolor=INK2, label="outline: attempted"),
                Line2D([], [], color=INK, linewidth=1.0, label="tick: solver-reported success"),
                plt.Rectangle((0, 0), 1, 1, facecolor="none", edgecolor="none", label="9 minus outline: not attempted (resource-infeasible)")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=7.5)
    ax.set_title("Independently verified successes per target (filled height), attempts (outline), solver-reported successes (tick)")
    save(fig, "success_by_precision")


def paired(ax, A, pairs, title, xlabel, ylabel):
    lo, hi = 1e9, 0
    for (sv, fm, var_a), (sv2, fm2, var_b), st in pairs:
        for thr, _ in TARGETS:
            ca = {c["n"]: c for c in cells_of(A, sv, fm, thr, var_a)}; cb = {c["n"]: c for c in cells_of(A, sv2, fm2, thr, var_b)}
            for n in sorted(set(ca) & set(cb)):
                a, b = ca[n], cb[n]
                if not (a["attempted"] and b["attempted"]): continue
                both = a.get("qualified") and b.get("qualified")
                x, y = a["primary_wall_s"], b["primary_wall_s"]
                lo, hi = min(lo, x, y), max(hi, x, y)
                mrk = {1e-4: "o", 1e-6: "s", 1e-8: "D"}[thr]
                ax.plot(x, y, marker=mrk if both else "x", color=st, markerfacecolor=st if both else "none", markersize=5.5, linestyle="none")
                if both and n >= 25: ax.annotate(f"n={n}", (x, y), textcoords="offset points", xytext=(4, -3), fontsize=6.5, color=INK2)
    if hi > 0:
        lo, hi = lo / 2, hi * 2
        ax.plot([lo, hi], [lo, hi], color=MUTED, linewidth=0.8); ax.text(lo * 1.3, lo * 1.0, "equal time", rotation=0, fontsize=7, color=INK2)
        ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel(xlabel); ax.set_ylabel(ylabel); ax.set_title(title)


def target_legend(fig_or_ax):
    h = [Line2D([], [], marker=m, color=INK2, linestyle="none", label=l) for m, l in (("o", "target 1e-4"), ("s", "target 1e-6"), ("D", "target 1e-8"))]
    h.append(Line2D([], [], marker="x", color=INK2, linestyle="none", label="at least one side not qualified"))
    return h


def fig_raw_vs_scaled(A):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4))
    for ax, (key, st) in zip(axes, SERIES.items()):
        paired(ax, A, [((key[0], key[1], "raw"), (key[0], key[1], "scaled"), st["color"])], st["label"], "raw polynomial: wall time (s)", "scaled polynomial: wall time (s)")
    axes[0].legend(handles=target_legend(axes[0]), fontsize=7, loc="upper left")
    fig.suptitle("Raw vs scaled (alpha^-4 f(alpha z)): the same POP, the same solver; below the diagonal = scaling is faster", fontsize=9)
    save(fig, "raw_vs_scaled_runtime")


def fig_moment_vs_sos(A):
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.6))
    paired(axes[0], A, [(("cuSKY", "moment", "raw"), ("cuSKY", "sos", "raw"), SERIES[("cuSKY", "sos")]["color"])], "cuSKY, raw", "moment SDP: wall time (s)", "SOS SDP: wall time (s)")
    paired(axes[1], A, [(("cuSKY", "moment", "scaled"), ("cuSKY", "sos", "scaled"), SERIES[("cuSKY", "sos")]["color"])], "cuSKY, scaled", "moment SDP: wall time (s)", "SOS SDP: wall time (s)")
    axes[0].legend(handles=target_legend(axes[0]), fontsize=7, loc="upper left")
    fig.suptitle("cuSKY on the two formulations of the same relaxation (below the diagonal = SOS faster)", fontsize=9)
    save(fig, "cusky_moment_vs_sos_runtime")


def fig_cusky_vs_culorads(A):
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.6))
    for ax, var in zip(axes, ("raw", "scaled")):
        paired(ax, A, [(("cuSKY", "moment", var), ("cuLoRADS", "moment", var), SERIES[("cuLoRADS", "moment")]["color"])],
               f"moment SDP, {var}", "cuSKY: wall time (s)", "cuLoRADS: wall time (s)")
    axes[0].legend(handles=target_legend(axes[0]), fontsize=7, loc="upper left")
    fig.suptitle("cuSKY vs cuLoRADS on the same moment SDP, same target (above the diagonal = cuSKY faster)", fontsize=9)
    save(fig, "cusky_vs_culorads_runtime")


def fig_error_vs_n(A):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True)
    for ax, (thr, tl) in zip(axes, TARGETS):
        for (sv, fm), st in SERIES.items():
            for var in ("raw", "scaled"):
                cc = sorted([c for c in cells_of(A, sv, fm, thr, var) if c["attempted"] and c.get("max_err") is not None], key=lambda c: c["n"])
                ax.plot([c["n"] for c in cc], [max(c["max_err"], 1e-16) for c in cc], linestyle="-" if var == "raw" else "--",
                        linewidth=1.2 if var == "raw" else 0.9, **mk(sv, fm, var))
        ax.axhline(thr, color=INK2, linewidth=0.9); ax.text(10, thr * 1.6, "target", fontsize=7.5, color=INK2)
        ax.set_yscale("log"); ax.set_xlabel("polynomial dimension n"); ax.set_title(f"target {tl}"); ax.set_xticks(NS)
    axes[0].set_ylabel("max |node3 DIMACS error|, Z = C - A*(y)")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"]) for st in SERIES.values()]
    handles += [Line2D([], [], color=INK2, marker="o", linestyle="-", label="raw"), Line2D([], [], color=INK2, marker="o", markerfacecolor="white", linestyle="--", label="scaled")]
    fig.legend(handles=handles, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.08), fontsize=8)
    fig.suptitle("Independently computed accuracy of every attempted configuration (the representative run)", fontsize=9)
    save(fig, "max_error_vs_n")


def fig_gpu_memory(A):
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    man = json.load(open(os.path.join(RES, "manifest.json")))
    dev_gib = man["device_mib"] / 1024
    for (sv, fm), st in SERIES.items():
        for var in ("raw", "scaled"):
            cc = sorted([c for c in cells_of(A, sv, fm, None, var) if c["attempted"] and c.get("gpumem_used_mib") is not None], key=lambda c: c["n"])
            by_n = {}
            for c in cc:
                if c["gpumem_used_mib"] > 10: by_n[c["n"]] = max(by_n.get(c["n"], 0), c["gpumem_used_mib"] / 1024)
            ax.plot(list(by_n), list(by_n.values()), linestyle="-" if var == "raw" else "--", linewidth=1.2, **mk(sv, fm, var))
    for fm, col in (("moment", SERIES[("cuSKY", "moment")]["color"]), ("sos", SERIES[("cuSKY", "sos")]["color"])):
        rr = sorted([r for r in man["rows"] if r["form"] == fm and r["variant"] == "raw"], key=lambda r: r["n"])
        ax.plot([r["n"] for r in rr], [r["schur_8m2_gib"] for r in rr], color=col, linewidth=0.9, linestyle=":", marker=None)
    ax.axhline(dev_gib, color=INK, linewidth=0.9); ax.text(10.3, dev_gib * 1.12, f"H200 device memory {dev_gib:.0f} GiB", fontsize=7.5, color=INK)
    ax.set_yscale("log"); ax.set_ylim(0.1, 2e4); ax.set_xticks(NS); ax.set_xlabel("polynomial dimension n"); ax.set_ylabel("GiB")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"] + ": measured peak") for st in SERIES.values()]
    handles += [Line2D([], [], color=INK2, linestyle=":", label="8 m^2 bytes: the dense Schur complement alone (cuSKY moment / SOS)")]
    ax.legend(handles=handles, fontsize=7, loc="upper left")
    ax.text(10.2, 0.13, "n = 10: cuSKY keeps the Schur complement (order 1,000-1,211) on the host: no GPU memory", fontsize=7, color=INK2)
    ax.set_title("Peak GPU memory (nvidia-smi, device used minus base; max over targets) and the Schur estimate")
    save(fig, "gpu_memory_vs_n")


def fig_bounds(A):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
    ax = axes[0]
    for (sv, fm), st in SERIES.items():
        for var in ("raw", "scaled"):
            cc = sorted([c for c in cells_of(A, sv, fm, 1e-8, var) if c.get("gap_rel_local") is not None and c.get("check_valid")], key=lambda c: c["n"])
            xs = [c["n"] for c in cc]; ys = [max(abs(c["gap_rel_local"]), 1e-16) if c.get("qualified") else float("nan") for c in cc]
            ax.plot(xs, ys, linestyle="-" if var == "raw" else "--", linewidth=1.1, **mk(sv, fm, var, ok=True))
            for c in cc:
                if not c.get("qualified"): ax.plot(c["n"], min(max(abs(c["gap_rel_local"]), 1e-16), 1e1), **mk(sv, fm, var, ok=False))
    ax.set_yscale("log"); ax.set_xticks(NS); ax.set_xlabel("polynomial dimension n")
    ax.set_ylabel("|f_local - f_SDP| / (1 + |f_local|)")
    ax.set_title("Target 1e-8: SDP bound against the local upper bound")
    ax.text(10, 3e-12, "x: not verified at 1e-8 (values clipped at 10)", fontsize=7, color=INK2)
    ax = axes[1]
    for (sv, fm), st in SERIES.items():
        for var in ("raw", "scaled"):
            cc = sorted([c for c in cells_of(A, sv, fm, 1e-8, var) if c.get("ratio21") is not None and c.get("check_valid")], key=lambda c: c["n"])
            ax.plot([c["n"] for c in cc], [max(abs(c["ratio21"]), 1e-18) if c.get("qualified") else float("nan") for c in cc], linestyle="-" if var == "raw" else "--", linewidth=1.1, **mk(sv, fm, var))
            for c in cc:
                if not c.get("qualified"): ax.plot(c["n"], max(abs(c["ratio21"]), 1e-18), **mk(sv, fm, var, ok=False))
    ax.set_yscale("log"); ax.set_xticks(NS); ax.set_xlabel("polynomial dimension n"); ax.set_ylabel("lambda_2 / lambda_1 of the moment matrix")
    ax.set_title("Target 1e-8: rank one of the moment matrix")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"]) for st in SERIES.values()]
    handles += [Line2D([], [], color=INK2, marker="o", linestyle="-", label="raw"), Line2D([], [], color=INK2, marker="o", markerfacecolor="white", linestyle="--", label="scaled"),
                Line2D([], [], color=INK2, marker="x", linestyle="none", label="run not qualified at 1e-8")]
    fig.legend(handles=handles, loc="lower center", ncol=6, bbox_to_anchor=(0.5, -0.08), fontsize=7.5)
    save(fig, "bound_vs_local")
    # absolute values: f_SDP and f_local per n (raw scale), from the most accurate qualified cell of each n
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    best = {}
    for c in A["cells"]:
        if c.get("qualified") and c.get("f_sdp_raw") is not None:
            k = c["n"]
            if k not in best or c["max_err"] < best[k]["max_err"]: best[k] = c
    ns = sorted(best)
    if ns:
        ax.plot(ns, [-best[n]["f_local_raw"] for n in ns], color=INK, marker="o", markerfacecolor="white", linestyle="-", linewidth=1.0, label="-f_local (best of 300 local searches)")
        ax.plot(ns, [-best[n]["f_sdp_raw"] for n in ns], color=SERIES[("cuSKY", "moment")]["color"], marker="s", linestyle="none", markersize=4.5, label="-f_SDP (most accurate qualified run)")
        ax.set_yscale("log"); ax.set_xticks(NS); ax.set_xlabel("polynomial dimension n"); ax.set_ylabel("-f (raw scale)")
        ax.legend(fontsize=7.5, loc="upper left")
        ax.set_title("SDP lower bound and local upper bound (the two coincide on this scale)")
    save(fig, "bound_vs_local_values")


def fig_profiles(A):
    keys = [k for k in A["profiles"] if k.startswith("cuSKY-moment vs cuLoRADS-moment|") or k.startswith("all three|")]
    if not keys: return
    fig, axes = plt.subplots(2, 3, figsize=(12.0, 6.6), sharey=True)
    for row, gname in enumerate(("cuSKY-moment vs cuLoRADS-moment", "all three")):
        for col, tk in enumerate(("4", "6", "8")):
            ax = axes[row][col]; p = A["profiles"].get(f"{gname}|{tk}")
            if not p: ax.set_visible(False); continue
            for lab, ys in p["profile"].items():
                sv, fm = lab.split("-", 1)
                st = SERIES[(sv, fm)]
                ax.step(p["taus"], ys, where="post", color=st["color"], linewidth=1.4)
                ax.plot(p["taus"], ys, linestyle="none", marker=st["marker"], color=st["color"], markersize=4)
            ax.set_xscale("log"); ax.set_ylim(-0.03, 1.03); ax.set_xlabel("tau (time / best time)")
            short = {"cuSKY-moment vs cuLoRADS-moment": "cuSKY-M vs cuLoRADS-M", "all three": "all three"}[gname]
            ax.set_title(f"{short}, 1e-{tk} ({len(p['instances'])} instances)", fontsize=8.5)
        axes[row][0].set_ylabel("fraction solved within tau x best")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"]) for st in SERIES.values()]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.03), fontsize=8)
    fig.suptitle("Performance profiles on the common feasible instances (unsolved = never within tau)", fontsize=9)
    save(fig, "performance_profiles")


def fig_precision_cost(A):
    """time at 1e-6 and 1e-8 relative to 1e-4, per solver-form and n (both qualified)"""
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4), sharey=True)
    for ax, (a, b, tl) in zip(axes, ((1e-4, 1e-6, "1e-4 -> 1e-6"), (1e-6, 1e-8, "1e-6 -> 1e-8"))):
        for (sv, fm), st in SERIES.items():
            for var in ("raw", "scaled"):
                ca = {c["n"]: c for c in cells_of(A, sv, fm, a, var)}; cb = {c["n"]: c for c in cells_of(A, sv, fm, b, var)}
                ns = [n for n in sorted(set(ca) & set(cb)) if ca[n].get("qualified") and cb[n].get("qualified")]
                ax.plot(ns, [cb[n]["primary_wall_s"] / ca[n]["primary_wall_s"] for n in ns], linestyle="-" if var == "raw" else "--", linewidth=1.1, **mk(sv, fm, var))
        ax.axhline(1, color=MUTED, linewidth=0.8); ax.set_yscale("log"); ax.set_xticks(NS); ax.set_xlabel("polynomial dimension n")
        ax.set_title(f"wall-time ratio {tl} (both qualified)")
    axes[0].set_ylabel("time ratio")
    handles = [Line2D([], [], color=st["color"], marker=st["marker"], label=st["label"]) for st in SERIES.values()]
    fig.legend(handles=handles, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.1), fontsize=8)
    save(fig, "precision_cost")


def main():
    A = json.load(open(os.path.join(RES, "analysis.json")))
    for f in (fig_runtime_vs_n, fig_success, fig_raw_vs_scaled, fig_moment_vs_sos, fig_cusky_vs_culorads, fig_error_vs_n, fig_gpu_memory,
              fig_bounds, fig_profiles, fig_precision_cost):
        f(A)
    print("plots:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
