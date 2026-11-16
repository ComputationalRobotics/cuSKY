#!/usr/bin/env python3
"""Markdown tables of the comparison (<dir>/analysis/tables.md) from plato75_analysis.json (analyze.py): the summary
table, the views, the 75-row table, the largest margins, families, special instances, one-solver-only lists, faster but
less accurate, and the audits. <dir> = $PLATO75_DIR or results/plato75. usage: make_tables.py"""
import json, os

R = os.environ.get("PLATO75_DIR", os.path.expanduser("~/cuSKY/results/plato75"))
A = os.path.join(R, "analysis")
an = json.load(open(os.path.join(A, "plato75_analysis.json")))
V = an["views"]; L = []
w = L.append


def f(x, nd=3):
    if x is None: return "–"
    if isinstance(x, (int,)) and not isinstance(x, bool): return f"{x:,}"
    if isinstance(x, float):
        if x == 0: return "0"
        if abs(x) >= 1000: return f"{x:,.0f}"
        if abs(x) >= 1: return f"{x:.{nd}g}"
        return f"{x:.2e}" if abs(x) < 1e-2 else f"{x:.{nd}g}"
    return str(x)


def win(a, b, lower=True):
    if a is None or b is None: return "–"
    if a == b: return "tie"
    return ("cuSKY" if a < b else "cuLoRADS") if lower else ("cuSKY" if a > b else "cuLoRADS")


def t(x):
    return "–" if x is None else ("10,800 (unsolved)" if x >= 10800 else f"{x:.1f}")


# --- the summary table (the brief's rows)
a, b, c, d = (V.get(k, {}) for k in "ABCD")
w("## Summary\n")
w("| Metric | cuSKY | cuLoRADS | Winner |\n|---|---|---|---|")
w(f"| PLATO-style SGM₁₀ (view A, primary times, node3 errors), s | {f(a.get('cusky_sgm10'))} | {f(a.get('culorads_sgm10'))} | {win(a.get('cusky_sgm10'), a.get('culorads_sgm10'))} |")
w(f"| PLATO-style SGM₁₀ (view A, sum-normalized errors), s | {f(V.get('A_sum', {}).get('cusky_sgm10'))} | {f(V.get('A_sum', {}).get('culorads_sgm10'))} | {win(V.get('A_sum', {}).get('cusky_sgm10'), V.get('A_sum', {}).get('culorads_sgm10'))} |")
w(f"| PLATO-style SGM₁₀ (view A, solver-reported times as PLATO lists), s | {f(a.get('cusky_sgm10_reported'))} | {f(a.get('culorads_sgm10_reported'))} | {win(a.get('cusky_sgm10_reported'), a.get('culorads_sgm10_reported'))} |")
w(f"| Total wall-clock time, defaults (view A, sum of primary times, no penalties), h | {f((a.get('cusky_sum_raw_s') or 0) / 3600)} | {f((a.get('culorads_sum_raw_s') or 0) / 3600)} | {win(a.get('cusky_sum_raw_s'), a.get('culorads_sum_raw_s'))} |")
for k, lab in (("B", "1e-4"), ("C", "1e-6"), ("D", "1e-8")):
    v = V.get(k, {}); n = v.get("instances_with_both")
    w(f"| Solved at {lab} (view {k}, of {n}) | {f(v.get('cusky_solved'))} | {f(v.get('culorads_solved'))} | {win(v.get('cusky_solved'), v.get('culorads_solved'), lower=False)} |")
ms = a.get("median_speedup_cusky_over_culorads")
w(f"| Median per-instance speed-up (view A, instances both finished: {a.get('speedup_instances')}) | {f(ms)}× (cuLoRADS time / cuSKY time) | | {'cuSKY' if ms and ms > 1 else 'cuLoRADS' if ms else '–'} |")
rs_ = a.get("reported_median_speedup_cusky_over_culorads")
w(f"| Median per-instance speed-up on the solvers' reported times (view A, both solved: {a.get('reported_speedup_instances')}; cuLoRADS faster on {len(a.get('reported_culorads_faster') or [])}) | {f(rs_)}× | | {'cuSKY' if rs_ and rs_ > 1 else 'cuLoRADS' if rs_ else '–'} |")
w(f"| Peak GPU memory, max over instances (view A), MiB | {f(a.get('cusky_gpumem_max_mib'))} | {f(a.get('culorads_gpumem_max_mib'))} | {win(a.get('cusky_gpumem_max_mib'), a.get('culorads_gpumem_max_mib'))} |")
w(f"| Peak GPU memory, median over instances (view A), MiB | {f(a.get('cusky_gpumem_median_mib'))} | {f(a.get('culorads_gpumem_median_mib'))} | {win(a.get('cusky_gpumem_median_mib'), a.get('culorads_gpumem_median_mib'))} |")
fa, fb = a.get("cusky_flags", {}), a.get("culorads_flags", {})
w(f"| Time-outs / failures (view A: t / f) | {fa.get('t', 0)} / {fa.get('f', 0)} | {fb.get('t', 0)} / {fb.get('f', 0)} | {win(fa.get('t', 0) + fa.get('f', 0), fb.get('t', 0) + fb.get('f', 0))} |")
w(f"| Inaccurate, flag a (1e-4 < max error ≤ 1e-2; view A) | {fa.get('a', 0)} | {fb.get('a', 0)} | {win(fa.get('a', 0), fb.get('a', 0))} |\n")

# --- views
w("## The views\n")
w("Primary times: each solver process's end-to-end wall time (reading the input and start-up included). Reported times: the solvers' own (PLATO lists these; cuSKY's excludes reading the input, cuLoRADS's also excludes its start-up, GPU transfer and final evaluation).\n")
w("| view | normalization | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio (1 = faster) | SGM₁₀ on reported times, cuSKY / cuLoRADS (ratio) | cuSKY solved / flags | cuLoRADS solved / flags | cuSKY sum of counted times, h | cuLoRADS sum of counted times, h |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
for k, v in V.items():
    if v.get("cusky_sgm10") is None: w(f"| {k} {v.get('title')} | {v.get('normalization')} | {v.get('instances_with_both')} | – | – | – | – | – | – | – | – |"); continue
    rat = v["sgm_ratio"]
    sv = lambda side: (f"{v.get(side + '_solved')}" if v.get("threshold") else ", ".join(f"{kk or 'ok'}: {vv}" for kk, vv in sorted(v.get(side + "_flags", {}).items())))
    rr = v.get("sgm_ratio_reported") or {}
    rep = f"{f(v.get('cusky_sgm10_reported'))} / {f(v.get('culorads_sgm10_reported'))} ({rr.get('cuLoRADS', 0) / rr.get('cuSKY', 1):.3g})" if rr else "–"
    w(f"| {k}: {v['title']} | {v['normalization']} | {v['instances_with_both']} | {f(v['cusky_sgm10'])} | {f(v['culorads_sgm10'])} | cuSKY {rat['cuSKY']:.3g}, cuLoRADS {rat['cuLoRADS']:.3g} | {rep} | {sv('cusky')} | {sv('culorads')} | {f(v['cusky_sum_counted_s'] / 3600)} | {f(v['culorads_sum_counted_s'] / 3600)} |")
if a.get("sgm_ratio_reported"):
    w(f"\nView A, other timings: solver-reported times (PLATO lists these): cuSKY {f(a['cusky_sgm10_reported'])}, cuLoRADS {f(a['culorads_sgm10_reported'])} s; "
      f"outer wall time incl. the container's start: cuSKY {f(a['cusky_sgm10_outer'])}, cuLoRADS {f(a['culorads_sgm10_outer'])} s; "
      f"time-outs counted as 3,600 s: cuSKY {f(a['cusky_sgm10_timeout3600'])}, cuLoRADS {f(a['culorads_sgm10_timeout3600'])} s.\n")

# --- 75 rows
w("## Per instance\n")
w("Primary times in seconds of the median run (end to end). View A: the time, then the flag (a: 1e-4 < max error ≤ 1e-2); f (max error > 1e-2 or "
  "failed) and t (time limit) count 10,800 s, and the run's own time is given in parentheses. Views B–D: ✓ and the time when the median run's "
  "recomputed max |DIMACS| meets the threshold; otherwise ✗ and that error, or t (time limit). Errors use node3's normalization. "
  "m = constraints, n = order of the largest PSD block.\n")
w("| instance | family | m | n | A cuSKY | A cuLoRADS | A err cuSKY | A err cuLoRADS | B cuSKY | B cuLoRADS | C cuSKY | C cuLoRADS | D cuSKY | D cuLoRADS |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def cell_a(r, side):
    fl, raw = r.get(f"A_{side}_flag") or "", r.get(f"A_{side}_raw_time")
    if fl in ("f", "t"): return f"{fl} ({raw:.1f})" if raw is not None else fl
    return "–" if raw is None else f"{raw:.1f}" + (" a" if fl == "a" else "")


def cell_v(r, k, side):
    fl, raw, e = r.get(f"{k}_{side}_flag"), r.get(f"{k}_{side}_raw_time"), r.get(f"{k}_{side}_maxerr")
    if fl == "ok": return f"✓ {raw:.1f}"
    if fl == "t": return "t"
    return "–" if fl is None else f"✗ {f(e)}"


for r in an["instances"]:
    w(f"| {r['instance']} | {r['family']} | {f(r.get('m'))} | {f(r.get('psd_max'))} | {cell_a(r, 'cusky')} | {cell_a(r, 'culorads')} | "
      f"{f(r.get('A_cusky_maxerr'))} | {f(r.get('A_culorads_maxerr'))} | " + " | ".join(cell_v(r, k, s) for k in "BCD" for s in ("cusky", "culorads")) + " |")
w("")

# --- margins, families, only-one-solved, faster-but-less-accurate
for k in ("A", "B", "C", "D"):
    v = V.get(k, {})
    if not v.get("cusky_sgm10"): continue
    w(f"## View {k}: {v['title']}\n")
    w("Largest margins (ratio of counted times; penalties included):\n")
    w("| cuSKY ahead | ratio | cuLoRADS ahead | ratio |\n|---|---|---|---|")
    ta, tb = v.get("top10_cusky_margin", []), v.get("top10_culorads_margin", [])
    for i in range(max(len(ta), len(tb))):
        x = ta[i] if i < len(ta) else None; y = tb[i] if i < len(tb) else None
        w(f"| {x['instance'] if x else ''} | {f(x['ratio']) + '×' if x else ''} | {y['instance'] if y else ''} | {f(y['ratio']) + '×' if y else ''} |")
    ta, tb = v.get("top10_cusky_margin_both_solved", []), v.get("top10_culorads_margin_both_solved", [])
    w(f"\nLargest margins where both solved ({v.get('speedup_instances')} instances; ratio of the median runs' primary times, no penalty):\n")
    if ta or tb:
        w("| cuSKY ahead | ratio | cuLoRADS ahead | ratio |\n|---|---|---|---|")
        for i in range(max(len(ta), len(tb))):
            x = ta[i] if i < len(ta) else None; y = tb[i] if i < len(tb) else None
            w(f"| {x['instance'] if x else ''} | {f(x['ratio']) + '×' if x else ''} | {y['instance'] if y else ''} | {f(y['ratio']) + '×' if y else ''} |")
    else:
        w("none")
    w("\nFamilies (SGM₁₀ of counted times; wins = instances where the solver's counted time is lower):\n")
    w("| family | instances | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | cuSKY wins | cuLoRADS wins |\n|---|---|---|---|---|---|")
    for fam, x in v.get("families", {}).items():
        w(f"| {fam} | {x['n']} | {f(x['cusky_sgm10'])} | {f(x['culorads_sgm10'])} | {x['cusky_wins']} | {x['culorads_wins']} |")
    w(f"\nSolved by cuSKY only ({len(v.get('only_cusky_solved', []))}): {', '.join(v.get('only_cusky_solved', [])) or 'none'}  ")
    w(f"Solved by cuLoRADS only ({len(v.get('only_culorads_solved', []))}): {', '.join(v.get('only_culorads_solved', [])) or 'none'}  ")
    w(f"Solved by neither ({len(v.get('neither_solved', []))}): {', '.join(v.get('neither_solved', [])) or 'none'}\n")
    fl = v.get("faster_but_less_accurate", [])
    if fl:
        w("Faster but markedly less accurate (both finished; the faster run's error ≥ 10× the slower's and > 1e-6):\n")
        w("| instance | faster | time ratio | error of the faster | error of the slower |\n|---|---|---|---|---|")
        for x in fl: w(f"| {x['instance']} | {x['faster']} | {f(x['time_ratio'])}× | {f(x['err_faster'])} | {f(x['err_slower'])} |")
        w("")

# --- special instances
w("## Instances singled out in the brief\n")
w("| instance | view | cuSKY time | cuSKY err | cuSKY flag | cuLoRADS time | cuLoRADS err | cuLoRADS flag | cuLoRADS re-opt rounds |\n|---|---|---|---|---|---|---|---|---|")
for n, vs in an.get("special", {}).items():
    for k, x in vs.items():
        cs, cl = x.get("cusky") or {}, x.get("culorads") or {}
        w(f"| {n} | {k} | {t(cs.get('time'))} | {f(cs.get('err'))} | {cs.get('flag', '–') or '(none)'} | {t(cl.get('time'))} | {f(cl.get('err'))} | {cl.get('flag', '–') or '(none)'} | {cl.get('reopt_rounds', '–')} |")
w("")

# --- audits
au = an.get("audits", {})
w("## Audits\n")
w(f"* Runs per configuration: {au.get('runs_per_config')}")
w(f"* GPU-hours by solver (sum of the outer wall times of all runs, cuSKY's verification runs included; warm-ups and job set-up excluded): " + ", ".join(f"{k} {v:.2f}" for k, v in (au.get('gpu_hours_by_solver') or {}).items()))
w(f"* Nodes: {au.get('nodes')}")
w(f"* cuSKY determinism mismatches (iterations, status, objective must agree across runs, and S8D with S8): {len(au.get('cusky_determinism_mismatches', []))}")
for x in au.get("cusky_determinism_mismatches", [])[:20]: w(f"  * {x['instance']} {x['configs']}: {x['signatures']}")
w(f"* cuLoRADS dual-scale cross-check (b'y of the saved dual / the log's dual objective = the factor 10^j removed, 0 <= j <= k re-optimization rounds; True = consistent): {au.get('culorads_dual_scale_consistency')}")
w(f"* Instances with results in all four views: {au.get('instances_complete_all_views')} of {len(an['instances'])}")
open(os.path.join(A, "tables.md"), "w").write("\n".join(L) + "\n")
print(f"tables: {os.path.join(A, 'tables.md')} ({len(L)} lines)")

# --- keep the report's appendix (the 75-row table) in sync: everything after the marker line in docs/RESULTS_PLATO75.md
#     is replaced by the per-instance section above (only when the marker is present)
DOC = os.path.expanduser("~/cuSKY/docs/RESULTS_PLATO75.md")
MARK = "<!-- per-instance table: generated by bench/plato75/make_tables.py; do not edit below -->"
if os.path.exists(DOC) and R == os.path.expanduser("~/cuSKY/results/plato75"):
    doc = open(DOC).read()
    if MARK in doc:
        i, j = L.index("## Per instance\n"), next(k for k, x in enumerate(L) if x.startswith("## View A"))
        block = "\n".join(L[i + 1:j]).strip() + "\n"
        open(DOC, "w").write(doc[:doc.index(MARK) + len(MARK)] + "\n\n" + block)
        print(f"tables: per-instance table written into {DOC}")
