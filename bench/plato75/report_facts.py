#!/usr/bin/env python3
"""The facts quoted in docs/RESULTS_PLATO75.md that are not already in tables.md, recomputed from analyze.py's outputs
(<dir>/analysis/plato75_analysis.json, plato75_per_instance.csv, plato75_runs.csv) and the manifest, so that every number
in the report can be traced. Writes <dir>/analysis/report_facts.md. <dir> = $PLATO75_DIR or results/plato75.
usage: report_facts.py"""
import collections, csv, json, math, os, statistics

R = os.environ.get("PLATO75_DIR", os.path.expanduser("~/cuSKY/results/plato75"))
A = os.path.join(R, "analysis")
an = json.load(open(os.path.join(A, "plato75_analysis.json")))
inst = list(csv.DictReader(open(os.path.join(A, "plato75_per_instance.csv"))))
runs = list(csv.DictReader(open(os.path.join(A, "plato75_runs.csv"))))
man = {m["file"]: m for m in json.load(open(os.path.expanduser("~/cuSKY/results/plato75/manifest.json")))}
L = []; w = L.append
num = lambda x: None if x in (None, "", "None") else float(x)


def g(x, nd=3):
    if x is None: return "–"
    if abs(x) >= 1000: return f"{x:,.0f}"
    if abs(x) >= 0.01: return f"{x:.{nd}g}"
    return f"{x:.2e}"


def q(xs, p):
    xs = sorted(xs); k = (len(xs) - 1) * p; f = math.floor(k); c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


# 1. view A flags
w("## View A flags (node3 and sum normalizations)\n")
for side in ("cusky", "culorads"):
    for vk in ("A", "A_sum"):
        fl = collections.defaultdict(list)
        for r in inst:
            f = r.get(f"{vk}_{side}_flag")
            if f: fl[f].append(f"{r['instance']} ({g(num(r.get(f'{vk}_{side}_maxerr')))})")
        w(f"* {side} {vk}: " + "; ".join(f"**{k}** {len(v)}: {', '.join(v)}" for k, v in sorted(fl.items())) if fl else f"* {side} {vk}: no flags")
w("")

# 2. time scopes: start-up and reading outside each solver's own reported time; the container's start
w("## Time outside the solvers' own reported times (view A median runs)\n")
for side in ("cusky", "culorads"):
    d = [num(r[f"A_{side}_raw_time"]) - num(r[f"A_{side}_solver_time"]) for r in inst if num(r[f"A_{side}_raw_time"]) and num(r[f"A_{side}_solver_time"])]
    w(f"* {side}: process wall − reported time: median {g(statistics.median(d))} s, 10th–90th percentile {g(q(d, .1))}–{g(q(d, .9))} s, max {g(max(d))} s (n = {len(d)})")
d = [num(r["A_culorads_outer_wall"]) - num(r["A_culorads_raw_time"]) for r in inst if num(r["A_culorads_outer_wall"]) and num(r["A_culorads_raw_time"])]
w(f"* cuLoRADS: container start (outer wall − process wall): median {g(statistics.median(d))} s, max {g(max(d))} s")
small = [r for r in inst if num(r["A_cusky_raw_time"]) is not None and num(r["A_cusky_raw_time"]) < 10]
w(f"* instances where cuSKY's whole run took < 10 s: {len(small)}; cuLoRADS's minimum process time over all view-A median runs: "
  f"{g(min(num(r['A_culorads_raw_time']) for r in inst if num(r['A_culorads_raw_time'])))} s; minimum reported time: "
  f"{g(min(num(r['A_culorads_solver_time']) for r in inst if num(r['A_culorads_solver_time']) is not None))} s\n")

# 2b. view A speed-ups on the solvers' own reported times (start-up and reading excluded), instances both solved
for vk in ("A", "A_sum"):
    rows = []
    for r in inst:
        fa, fb = r.get(f"{vk}_cusky_flag"), r.get(f"{vk}_culorads_flag")
        ta, tb = num(r.get("A_cusky_reported_raw_time")), num(r.get("A_culorads_reported_raw_time"))   # median run by reported time
        if fa in ("", "a") and fb in ("", "a") and ta and tb: rows.append((tb / ta, r["instance"]))
    rows.sort()
    sp = [x for x, _ in rows]
    w(f"* {vk}, reported times, both solved ({len(sp)}): median cuLoRADS/cuSKY {g(statistics.median(sp))}; cuLoRADS faster on {sum(x < 1 for x in sp)}: "
      + ", ".join(f"{n} {1 / x:.2f}x" for x, n in rows if x < 1))
w("")

# 3. repeat variability (3-run cells): spread of the primary times, and outcome changes between runs
w("## Run-to-run variation (configurations run three times)\n")
byc = collections.defaultdict(list)
for r in runs: byc[(r["config"], r["instance"])].append(r)
THR = {"S8": None, "L5": None, "S4": 1e-4, "L4": 1e-4, "S6": 1e-6, "L6": 1e-6, "S8D": 1e-8, "L8": 1e-8}
for cfg in ("S8", "S8D", "S4", "S6", "L5", "L4", "L6", "L8"):
    sp, changed, ninst = [], [], 0
    for (c, n), rs in byc.items():
        if c != cfg or len(rs) < 3: continue
        ninst += 1
        ts = [num(r["inner_wall_s"]) for r in rs if num(r["inner_wall_s"])]
        if len(ts) == 3: sp.append((max(ts) - min(ts)) / statistics.median(ts))
        thr = THR[cfg] if THR[cfg] else 1e-4
        oks = {(num(r["max_dimacs_official"]) is not None and num(r["max_dimacs_official"]) <= thr) for r in rs}
        if len(oks) > 1: changed.append(n)
    if ninst:
        w(f"* {cfg}: {ninst} instances with 3 runs; (max − min) / median of the times: median {100 * statistics.median(sp):.1f}%, max {100 * max(sp):.0f}%; "
          f"instances whose runs disagree on max |DIMACS| ≤ {THR[cfg] or 1e-4:g}: {len(changed)} {', '.join(sorted(changed))}")
w("")

# 4. dual-scale audit, and cuLoRADS re-optimization rounds
ks = collections.Counter(int(num(r["reopt_rounds"])) for r in runs if r["solver"] == "cuLoRADS" and num(r["reopt_rounds"]) is not None)
w("## cuLoRADS re-optimization rounds (all runs)\n")
w(f"* k distribution: {dict(sorted(ks.items()))}; dual-scale cross-check: {an['audits']['culorads_dual_scale_consistency']}\n")

# 5. objectives on the instances with input or reference questions
w("## Objectives where the input or the reference needed attention\n")
w("| instance | reference (our BRISK 1.6.5, same file) | PLATO BRISK / MOSEK / COPT | view | cuSKY ⟨C,X⟩ | cuSKY max err | cuLoRADS ⟨C,X⟩ | cuLoRADS max err |")
w("|---|---|---|---|---|---|---|---|")
for n in ("hamming_8_3_4", "neu2", "swissroll", "diamond_patch", "inc_1200", "prob_2_4_0", "prob_2_4_1"):
    r = next(x for x in inst if x["instance"] == n); m = man[n]
    ref = f"{m.get('our_brisk_pobj')} ({m.get('our_brisk_status')})"
    pl = f"{m.get('plato_brisk_pobj')} / {m.get('plato_mosek_obj')} / {m.get('plato_copt_obj')}"
    for vk in ("A", "D"):
        w(f"| {n} | {ref if vk == 'A' else ''} | {pl if vk == 'A' else ''} | {vk} | {r.get(f'{vk}_cusky_pobj')} | {g(num(r.get(f'{vk}_cusky_maxerr')))} | "
          f"{r.get(f'{vk}_culorads_pobj')} | {g(num(r.get(f'{vk}_culorads_maxerr')))} |")
w("")

# 6. objective error against the reference, view A median runs, where the reference is OPTIMAL and agrees with MOSEK/COPT
w("## Objective error against the reference (view A median runs; references that are OPTIMAL and agree with PLATO's MOSEK/COPT to 1e-6)\n")
good = [r for r in inst if r["reference_status"] == "OPTIMAL" and r["reference_agreement"] == "agrees <= 1e-6"]
for side in ("cusky", "culorads"):
    es = [num(r[f"A_{side}_objerr"]) for r in good if num(r[f"A_{side}_objerr"]) is not None]
    w(f"* {side}: n = {len(es)}, median {g(statistics.median(es))}, 90th percentile {g(q(es, .9))}, max {g(max(es))}; "
      f"> 1e-6: {sum(e > 1e-6 for e in es)}, > 1e-4: {sum(e > 1e-4 for e in es)}, > 1e-2: {sum(e > 1e-2 for e in es)}")
w(f"* reference agreement classes over the 75: {dict(collections.Counter(r['reference_agreement'] for r in inst))}; reference statuses: {dict(collections.Counter(r['reference_status'] for r in inst))}\n")

# 7. memory
w("## Memory (view A median runs)\n")
for side in ("cusky", "culorads"):
    gm = [num(r[f"A_{side}_gpumem_mib"]) for r in inst if num(r[f"A_{side}_gpumem_mib"]) is not None]
    rs = [num(r[f"A_{side}_rss_kb"]) / 1024 for r in inst if num(r[f"A_{side}_rss_kb"])]
    top = sorted(inst, key=lambda r: -(num(r[f"A_{side}_gpumem_mib"]) or 0))[:5]
    w(f"* {side}: peak GPU memory median {g(statistics.median(gm))} MiB, max {g(max(gm))} MiB; host peak RSS median {g(statistics.median(rs))} MiB, max {g(max(rs))} MiB; "
      f"largest GPU use: " + ", ".join(f"{r['instance']} {g(num(r[f'A_{side}_gpumem_mib']))}" for r in top))
w("")

# 8. GPU-hours (the timed runs' outer walls by solver; the job totals are from sacct and listed in the report)
au = an["audits"]
w("## Runs and GPU time\n")
w(f"* runs per configuration: {au['runs_per_config']}; total {sum(au['runs_per_config'].values())}")
w(f"* GPU-hours by solver (outer wall of all runs): " + ", ".join(f"{k} {v:.2f}" for k, v in au["gpu_hours_by_solver"].items()))
w(f"* nodes: {au['nodes']}; instances complete in all four views: {au['instances_complete_all_views']}")
w(f"* cuSKY determinism mismatches: {len(au['cusky_determinism_mismatches'])}\n")

# 9. families, views A and D
for vk in ("A", "B", "C", "D"):
    v = an["views"][vk]
    w(f"## Families, view {vk}\n")
    w("| family | n | cuSKY SGM₁₀ | cuLoRADS SGM₁₀ | ratio | cuSKY wins | cuLoRADS wins |\n|---|---|---|---|---|---|---|")
    for f, x in sorted(v["families"].items(), key=lambda kv: kv[1]["culorads_sgm10"] / kv[1]["cusky_sgm10"]):
        w(f"| {f} | {x['n']} | {g(x['cusky_sgm10'])} | {g(x['culorads_sgm10'])} | {x['culorads_sgm10'] / x['cusky_sgm10']:.3g} | {x['cusky_wins']} | {x['culorads_wins']} |")
    w("")

# 10. structure (Spearman) and the instances where cuLoRADS is closest
st = an["structure"]
w("## Structure and relative speed (view A, both ended by themselves)\n")
w("* Spearman of log10(cuLoRADS time / cuSKY time) with: " + ", ".join(f"{k} {v['spearman']:+.2f} (n {v['n']})" for k, v in st["spearman"].items() if v["spearman"] is not None))
cl = sorted(st["instances"], key=lambda s: s["log10_ratio"])[:12]
w("* closest 12 (smallest cuLoRADS/cuSKY): " + "; ".join(f"{s['instance']} {10 ** s['log10_ratio']:.2f}× (n {s['psd_max']}, m {s['m']}, rank/n {g(s['culorads_rank_ratio'])})" for s in cl))
far = sorted(st["instances"], key=lambda s: -s["log10_ratio"])[:12]
w("* farthest 12: " + "; ".join(f"{s['instance']} {10 ** s['log10_ratio']:.0f}× (n {s['psd_max']}, m {s['m']}, rank/n {g(s['culorads_rank_ratio'])})" for s in far))
w("")

# 11. cuSKY breakdown
b = an["cusky_breakdown"]
w("## cuSKY time breakdown (S8 first runs, summed)\n")
w("* " + ", ".join(f"{k} {v['seconds']:.0f} s ({100 * v['share']:.1f}%)" for k, v in b["components"].items()))
w("* longest: " + "; ".join(f"{d['instance']} {d['wall']:.1f} s (dense {d.get('dense', 0):.1f}, schur {d.get('schur', 0):.1f}, chol {d.get('chol_solve', 0):.1f}, "
                           f"step {d.get('step', 0):.1f}, mf {d.get('matrix_free_first', 0):.1f}, presolve {d.get('presolve', 0):.1f}, other {d.get('other', 0):.1f})" for d in b["instances"][:10]))
open(os.path.join(A, "report_facts.md"), "w").write("\n".join(L) + "\n")
print(f"report_facts: {os.path.join(A, 'report_facts.md')} ({len(L)} lines)")
