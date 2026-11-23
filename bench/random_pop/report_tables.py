#!/usr/bin/env python3
"""Markdown tables for REPORT_RANDOM_POP.md, generated from results/random_pop/analysis.json (analyze.py) and the manifest,
so that no number of the report is transcribed by hand. Writes results/random_pop/report_tables.md (sections T1..T12) and
report_facts.json (the numbers the report's text quotes).
usage: report_tables.py"""
import json, math, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(R, "bench", "plato75"))
import scoring  # noqa: E402
RES = os.environ.get("RP_RESULTS", os.path.join(R, "results", "random_pop"))
A = json.load(open(os.path.join(RES, "analysis.json")))
MAN = json.load(open(os.path.join(RES, "manifest.json")))
CELLS = A["cells"]
SF = [("cuSKY", "moment", "S"), ("cuSKY", "sos", "S"), ("cuLoRADS", "moment", "L")]
TG = [("4", 1e-4), ("6", 1e-6), ("8", 1e-8)]
NS = sorted({c["n"] for c in CELLS})
LAB = {("cuSKY", "moment"): "cuSKY-M", ("cuSKY", "sos"): "cuSKY-S", ("cuLoRADS", "moment"): "cuLoRADS-M"}
SHORT = {"QUALIFIED": "ok", "NOT_QUALIFIED": "nq", "TIMEOUT": "TO", "NUMERICAL_FAILURE": "num", "OOM": "OOM", "INVALID_OUTPUT": "inv",
         "RESOURCE_INFEASIBLE": "RI", "NOT_RUN": "-", "UNCHECKED": "unchk", "DIRECT_ONLY_STOP": "stop", "VERIFY_MISMATCH": "vmis", "NO_VERIFICATION_RUN": "nover"}
out, facts = [], {}


def cell(sv, fm, n, var, thr):
    for c in CELLS:
        if c["solver"] == sv and c["formulation"] == fm and c["n"] == n and c["variant"] == var and c["target"] == thr: return c
    return None


def ft(x, nd=1):
    if x is None: return "–"
    if x >= 1000: return f"{x:,.0f}"
    if x >= 100: return f"{x:.0f}"
    if x >= 10: return f"{x:.1f}"
    return f"{x:.{nd + 1}f}" if x < 1 else f"{x:.{nd}f}"


def fe(x):
    return "–" if x is None else f"{x:.1e}"


def tc(c):
    """time cell: measured wall time, the outcome, the error"""
    if c is None: return "–"
    if not c["attempted"]: return SHORT.get(c["outcome"], c["outcome"])
    s = ft(c.get("primary_wall_s"))
    tag = SHORT.get(c["outcome"], c["outcome"])
    return f"{s} {'✓' if c.get('qualified') else tag} ({fe(c.get('max_err'))})"


def h(t): out.append(f"\n### {t}\n")


# T1 coverage and success summary
h("T1. Coverage and success per solver, formulation and target (all 18 instances of the formulation; raw + scaled)")
out.append("| solver, formulation | target | planned | not attempted (resource) | attempted | verified (node3 ≤ target) | solver-reported success | of which not verified | time-outs | numerical failures | invalid output | not qualified (finished) | SGM₁₀ over attempted (s) | total wall over attempted (s) | median wall of verified (s) | largest n verified |")
out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for sv, fm, pre in SF:
    for tk, thr in TG:
        s = next(x for x in A["summary"] if x["subset"] == "all planned" and x["solver"] == sv and x["formulation"] == fm and x["target"] == thr and x["variant"] == "all")
        out.append(f"| {LAB[(sv, fm)]} | {pre}{tk} = {thr:.0e} | {s['planned']} | {s['resource_excluded']} | {s['attempted']} | **{s['qualified']}** | {s['solver_success']} | {s['solver_success_not_qualified']} | "
                   f"{s['timeouts']} | {s['numerical_failures']} | {s['invalid_output']} | {s['not_qualified']} | {ft(s['sgm10_s'])} | {ft(s['total_wall_s'])} | {ft(s['median_wall_qualified_s'])} | {s['max_n_qualified'] or '–'} |")
        facts[f"T1|{LAB[(sv, fm)]}|{tk}"] = s

# T1b raw vs scaled split
h("T1b. Verified successes and SGM₁₀ by variant (attempted cells only; 9 instances per variant)")
out.append("| solver, formulation | target | raw: attempted / verified | raw SGM₁₀ (s) | scaled: attempted / verified | scaled SGM₁₀ (s) | raw largest n verified | scaled largest n verified |")
out.append("|---|---|---|---|---|---|---|---|")
for sv, fm, pre in SF:
    for tk, thr in TG:
        r = next(x for x in A["summary"] if x["subset"] == "all planned" and x["solver"] == sv and x["formulation"] == fm and x["target"] == thr and x["variant"] == "raw")
        s = next(x for x in A["summary"] if x["subset"] == "all planned" and x["solver"] == sv and x["formulation"] == fm and x["target"] == thr and x["variant"] == "scaled")
        out.append(f"| {LAB[(sv, fm)]} | {thr:.0e} | {r['attempted']} / **{r['qualified']}** | {ft(r['sgm10_s'])} | {s['attempted']} / **{s['qualified']}** | {ft(s['sgm10_s'])} | {r['max_n_qualified'] or '–'} | {s['max_n_qualified'] or '–'} |")
        facts[f"T1b|{LAB[(sv, fm)]}|{tk}"] = dict(raw=r, scaled=s)

# T2 per-instance tables (one per target)
for tk, thr in TG:
    h(f"T2-{tk}. Every configuration at target {thr:.0e}: wall time (s), outcome, max node3 error")
    out.append("| n | variant | m moment / SOS | cuSKY-M | cuSKY-S | cuLoRADS-M |")
    out.append("|---|---|---|---|---|---|")
    for n in NS:
        for var in ("raw", "scaled"):
            cm, cs, cl = cell("cuSKY", "moment", n, var, thr), cell("cuSKY", "sos", n, var, thr), cell("cuLoRADS", "moment", n, var, thr)
            out.append(f"| {n} | {var} | {cm['m']:,} / {cs['m']:,} | {tc(cm)} | {tc(cs)} | {tc(cl)} |")
out.append("\nLegend: ✓ verified (independent node3 max error ≤ target); nq finished but not verified; TO time-out; num numerical failure; "
           "inv invalid or missing output; RI resource-infeasible (not attempted, no time, no penalty); errors in parentheses are max |err_i| "
           "of the representative run (Z := C − A*(y)). Wall time: end to end (cuLoRADS: the process inside the container).")

# T3 common subsets: SGM and speedups
h("T3. Common feasible subsets: SGM₁₀ (s; unsolved = 10,800 s) and verified counts")
out.append("| comparison | target | instances | solver | verified | SGM₁₀ (s) | SGM ratio (vs fastest) |")
out.append("|---|---|---|---|---|---|---|")
for gname in ("cuSKY-moment vs cuLoRADS-moment", "cuSKY-moment vs cuSKY-SOS", "cuSKY-SOS vs cuLoRADS-moment", "all three"):
    for tk, thr in TG:
        rows = [x for x in A["summary"] if x["subset"] == f"common: {gname}" and x["target"] == thr and x["variant"] == "all"]
        if not rows or not rows[0]["planned"]: continue
        best = min(x["sgm10_s"] for x in rows if x["sgm10_s"] is not None)
        for x in rows:
            out.append(f"| {gname} | {thr:.0e} | {x['planned']} | {LAB[(x['solver'], x['formulation'])]} | {x['qualified']} | {ft(x['sgm10_s'])} | {x['sgm10_s'] / best:.2f} |")
            facts[f"T3|{gname}|{tk}|{LAB[(x['solver'], x['formulation'])]}"] = x

# T4 cuSKY moment vs SOS
h("T4. cuSKY: moment SDP vs SOS SDP of the same relaxation")
out.append("| n | variant | target | m moment | m SOS | moment: wall (s), iters, GPU GiB | SOS: wall (s), iters, GPU GiB | time ratio moment / SOS | both verified |")
out.append("|---|---|---|---|---|---|---|---|---|")
ratios = {}
for n in NS:
    for var in ("raw", "scaled"):
        for tk, thr in TG:
            a, b = cell("cuSKY", "moment", n, var, thr), cell("cuSKY", "sos", n, var, thr)
            if not (a["attempted"] or b["attempted"]): continue
            g = lambda c: (f"{ft(c.get('primary_wall_s'))}, {c.get('iterations') or '–'}, {(c.get('gpumem_used_mib') or 0) / 1024:.1f}" if c["attempted"] else SHORT[c["outcome"]])
            both = a.get("qualified") and b.get("qualified")
            r = a["primary_wall_s"] / b["primary_wall_s"] if a["attempted"] and b["attempted"] else None
            if both: ratios.setdefault(tk, []).append(r)
            out.append(f"| {n} | {var} | {thr:.0e} | {a['m']:,} | {b['m']:,} | {g(a)} | {g(b)} | {('%.2f' % r) if r else '–'} | {'yes' if both else 'no'} |")
facts["T4_ratio_moment_over_sos"] = {tk: dict(n=len(v), geomean=math.exp(sum(math.log(x) for x in v) / len(v)), min=min(v), max=max(v)) for tk, v in ratios.items() if v}

# T5 cuSKY vs cuLoRADS (moment)
h("T5. cuSKY vs cuLoRADS on the same moment SDP and target")
out.append("| n | variant | target | cuSKY-M wall (s), E | cuLoRADS-M wall (s), E, own status | cuLoRADS / cuSKY time | both verified |")
out.append("|---|---|---|---|---|---|---|")
sp = {}
for n in NS:
    for var in ("raw", "scaled"):
        for tk, thr in TG:
            a, b = cell("cuSKY", "moment", n, var, thr), cell("cuLoRADS", "moment", n, var, thr)
            if not b["attempted"]: continue
            both = a.get("qualified") and b.get("qualified")
            r = b["primary_wall_s"] / a["primary_wall_s"] if a["attempted"] else None
            if both: sp.setdefault(tk, []).append(r)
            out.append(f"| {n} | {var} | {thr:.0e} | {(ft(a['primary_wall_s']) + ', ' + fe(a.get('max_err'))) if a['attempted'] else SHORT[a['outcome']]} | "
                       f"{ft(b['primary_wall_s'])}, {fe(b.get('max_err'))}, {b.get('status')} | {('%.1f' % r) if r else '–'} | {'yes' if both else 'no'} |")
facts["T5_speedup_culorads_over_cusky"] = {tk: dict(n=len(v), geomean=math.exp(sum(math.log(x) for x in v) / len(v)), min=min(v), max=max(v)) for tk, v in sp.items() if v}

# T6 raw vs scaled
h("T6. Raw vs scaled polynomial: same solver, formulation, n and target")
out.append("| solver, formulation | n | target | raw: wall (s), outcome, E | scaled: wall (s), outcome, E |")
out.append("|---|---|---|---|---|")
for sv, fm, pre in SF:
    for n in NS:
        for tk, thr in TG:
            a, b = cell(sv, fm, n, "raw", thr), cell(sv, fm, n, "scaled", thr)
            if not (a["attempted"] or b["attempted"]): continue
            g = lambda c: (f"{ft(c['primary_wall_s'])}, {SHORT[c['outcome']]}, {fe(c.get('max_err'))}" if c["attempted"] else SHORT[c["outcome"]])
            out.append(f"| {LAB[(sv, fm)]} | {n} | {thr:.0e} | {g(a)} | {g(b)} |")

# T7 precision vs cost
h("T7. Cost of precision: wall time (s) and iterations at 1e-4 / 1e-6 / 1e-8 (verified cells marked ✓)")
out.append("| solver, formulation | n | variant | wall 1e-4 | wall 1e-6 | wall 1e-8 | iterations 1e-4 / 1e-6 / 1e-8 | ratio 1e-6 / 1e-4 | ratio 1e-8 / 1e-6 |")
out.append("|---|---|---|---|---|---|---|---|---|")
pr = {}
for sv, fm, pre in SF:
    for n in NS:
        for var in ("raw", "scaled"):
            cc = [cell(sv, fm, n, var, thr) for _, thr in TG]
            if not any(c["attempted"] for c in cc): continue
            w = [(ft(c["primary_wall_s"]) + (" ✓" if c.get("qualified") else "")) if c["attempted"] else SHORT[c["outcome"]] for c in cc]
            it = " / ".join(str(c.get("iterations") or "–") if c["attempted"] else "–" for c in cc)
            def rr(a, b):
                if a.get("qualified") and b.get("qualified"):
                    v = b["primary_wall_s"] / a["primary_wall_s"]; pr.setdefault((LAB[(sv, fm)], a["target"]), []).append(v); return f"{v:.2f}"
                return "–"
            out.append(f"| {LAB[(sv, fm)]} | {n} | {var} | {w[0]} | {w[1]} | {w[2]} | {it} | {rr(cc[0], cc[1])} | {rr(cc[1], cc[2])} |")
facts["T7_precision_ratios"] = {f"{k[0]}|{k[1]:.0e}": dict(n=len(v), geomean=math.exp(sum(math.log(x) for x in v) / len(v)), min=min(v), max=max(v)) for k, v in pr.items()}

# T7b where the extra time of higher precision goes (cuSKY): iterations, factorizations (failed = regularization ladder), polish
h("T7b. cuSKY: iterations, FP64 factorizations (failed ones restarted with a larger shift) and polishing time per target (n >= 15)")
out.append("| formulation | n | variant | iterations 1e-4 / 1e-6 / 1e-8 | factorizations (failed) 1e-4 / 1e-6 / 1e-8 | polish s 1e-4 / 1e-6 / 1e-8 | wall s 1e-4 / 1e-6 / 1e-8 |")
out.append("|---|---|---|---|---|---|---|")
for fm in ("moment", "sos"):
    for n in NS:
        if n < 15: continue
        for var in ("raw", "scaled"):
            cc = [cell("cuSKY", fm, n, var, thr) for _, thr in TG]
            if not all(c["attempted"] for c in cc): continue
            f = lambda k, fmt="{}": " / ".join(fmt.format(c.get(k)) if c.get(k) is not None else "–" for c in cc)
            fc = " / ".join(f"{c.get('fp64_cholesky')} ({c.get('fp64_cholesky_failed')})" if c.get("fp64_cholesky") is not None else "CPU" for c in cc)
            out.append(f"| {fm} | {n} | {var} | {f('iterations')} | {fc} | {f('polish_s', '{:.1f}')} | {' / '.join(ft(c['primary_wall_s']) for c in cc)} |")

# T8 tightness and rank
h("T8. Tightness and rank at target 1e-8, per instance (the most accurate verified cell of each instance and variant)")
out.append("| n | variant | best cell | E | f_SDP (raw scale) | f_local (raw) | (f_local − f_SDP) / (1 + abs f_local) | f(x̂) (raw) | (f(x̂) − f_SDP) / (1 + abs f(x̂)) | λ₂/λ₁ | rank (λ > 1e-6 λ₁) | local search hits |")
out.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
mrow = {(r["n"], r["variant"], r["form"]): r for r in MAN["rows"]}
tight = []
for n in NS:
    for var in ("raw", "scaled"):
        cands = [c for c in CELLS if c["n"] == n and c["variant"] == var and c["target"] == 1e-8 and c.get("qualified") and c.get("f_sdp_raw") is not None]
        if not cands:
            out.append(f"| {n} | {var} | none verified at 1e-8 | | | {mrow[(n, 'raw', 'moment')]['f_local']:.10g} | | | | | | {mrow[(n, var, 'moment')]['local_hits']}/{mrow[(n, var, 'moment')]['local_starts']} |"); continue
        b = min(cands, key=lambda c: c["max_err"])
        tight.append(dict(n=n, variant=var, cell=f"{LAB[(b['solver'], b['formulation'])]}", E=b["max_err"], gap=b.get("gap_rel_local"), gap_xhat=b.get("gap_rel_xhat"), ratio21=b.get("ratio21")))
        out.append(f"| {n} | {var} | {LAB[(b['solver'], b['formulation'])]} | {fe(b['max_err'])} | {b['f_sdp_raw']:.10g} | {b['f_local_raw']:.10g} | {b['gap_rel_local']:.1e} | "
                   f"{(b.get('f_raw_at_x_hat') or float('nan')):.10g} | {fe(b.get('gap_rel_xhat'))} | {fe(b.get('ratio21'))} | {b.get('rank_1e-06', '–')} | {mrow[(n, var, b['formulation'])]['local_hits']}/{mrow[(n, var, b['formulation'])]['local_starts']} |")
facts["T8_tight"] = tight

# T9 memory
h("T9. Memory: Schur complement estimate, measured peaks, classes")
out.append("| n | form | m | 8 m² (GB) | share of H200 | cuSKY class | cuSKY peak GPU (GiB, max over targets) | cuSKY peak RSS (GiB) | cuLoRADS peak GPU (GiB) | cuLoRADS peak RSS (GiB) |")
out.append("|---|---|---|---|---|---|---|---|---|---|")
for n in NS:
    for fm in ("moment", "sos"):
        r = mrow[(n, "raw", fm)]
        def pk(sv, key):
            v = [c.get(key) for c in CELLS if c["solver"] == sv and c["formulation"] == fm and c["n"] == n and c["attempted"] and c.get(key) is not None]
            return (max(v) / 1024) if v else None
        lp = pk("cuLoRADS", "gpumem_used_mib") if fm == "moment" else None
        lr = pk("cuLoRADS", "max_rss_mib") if fm == "moment" else None
        cls = next((c["resource_class"] for c in CELLS if c["solver"] == "cuSKY" and c["formulation"] == fm and c["n"] == n), r["cusky_class"])
        out.append(f"| {n} | {fm} | {r['m']:,} | {r['schur_8m2_gb']:,.1f} | {100 * r['cusky_schur_fraction_of_device']:.1f}% | {cls} | {ft(pk('cuSKY', 'gpumem_used_mib'))} | "
                   f"{ft(pk('cuSKY', 'max_rss_mib'))} | {ft(lp) if fm == 'moment' else 'not planned'} | {ft(lr) if fm == 'moment' else ''} |")

# T10 native Z diagnostic
h("T10. cuSKY native (PSD-lifted) Z, a separate diagnostic (never used for qualification)")
out.append("| formulation | target | cells with a check | native Z valid | verified with Z := C − A*(y) | verified with the native Z | median native E / reconstructed E |")
out.append("|---|---|---|---|---|---|---|")
for fm in ("moment", "sos"):
    for tk, thr in TG:
        cc = [c for c in CELLS if c["solver"] == "cuSKY" and c["formulation"] == fm and c["target"] == thr and c["attempted"] and c.get("check_valid")]
        nv = [c for c in cc if c.get("native_valid")]
        nq = sum(1 for c in nv if c.get("native_max_err") is not None and c["native_max_err"] <= thr)
        rat = [c["native_max_err"] / c["max_err"] for c in nv if c.get("max_err")]
        out.append(f"| {fm} | {thr:.0e} | {len(cc)} | {len(nv)} | {sum(bool(c.get('qualified')) for c in cc)} | {nq} | {statistics.median(rat):.2f} |" if rat else
                   f"| {fm} | {thr:.0e} | {len(cc)} | {len(nv)} | {sum(bool(c.get('qualified')) for c in cc)} | {nq} | – |")

# T11 failures
h("T11. Every attempted configuration that was not verified")
out.append("| solver, formulation | n | variant | target | outcome | solver status | E (node3) | solver's own printed errors | wall (s) | runs verified / runs | note |")
out.append("|---|---|---|---|---|---|---|---|---|---|---|")
for c in sorted(CELLS, key=lambda c: (c["solver"], c["formulation"], c["n"], c["variant"], -c["target"])):
    if not c["attempted"] or c.get("qualified"): continue
    pe = c.get("log_errors_sumnorm")
    pes = ", ".join(fe(x) for x in pe) if isinstance(pe, list) else "–"
    note = []
    if c.get("reopt_rounds"): note.append(f"{c['reopt_rounds']} re-optimizations")
    if c.get("gpu_asm_fallback"): note.append("GPU assembly fell back to CPU")
    if c.get("check_reason"): note.append(c["check_reason"])
    out.append(f"| {LAB[(c['solver'], c['formulation'])]} | {c['n']} | {c['variant']} | {c['target']:.0e} | {c['outcome']} | {c.get('status')} | {fe(c.get('max_err'))} | {pes} | "
               f"{ft(c['primary_wall_s'])} | {c.get('qualified_runs')}/{c.get('n_runs')} | {'; '.join(note)} |")

# T12 solver-reported vs independent
h("T12. Solver-reported success against the independent check (attempted cells)")
out.append("| solver, formulation | target | reported success & verified | reported success, not verified | no reported success, verified | neither |")
out.append("|---|---|---|---|---|---|")
for sv, fm, pre in SF:
    for tk, thr in TG:
        cc = [c for c in CELLS if c["solver"] == sv and c["formulation"] == fm and c["target"] == thr and c["attempted"]]
        a = sum(bool(c.get("solver_success")) and bool(c.get("qualified")) for c in cc); b = sum(bool(c.get("solver_success")) and not c.get("qualified") for c in cc)
        cq = sum((not c.get("solver_success")) and bool(c.get("qualified")) for c in cc); d = len(cc) - a - b - cq
        out.append(f"| {LAB[(sv, fm)]} | {thr:.0e} | {a} | {b} | {cq} | {d} |")

# T13 sensitivity: the sum normalization (BRISK's and cuLoRADS's own printed measures)
h("T13. Sensitivity (not the primary result): verified counts if the six errors are normalized by sums, 1 + Σ|b_i| and 1 + Σ|C_ij| (the normalization both solvers' stopping tests and printed errors use)")
out.append("| solver, formulation | target | attempted | verified, node3 (primary) | verified, sum-normalized | difference |")
out.append("|---|---|---|---|---|---|")
for sv, fm, pre in SF:
    for tk, thr in TG:
        cc = [c for c in CELLS if c["solver"] == sv and c["formulation"] == fm and c["target"] == thr and c["attempted"]]
        def qs(c):
            return bool(c.get("check_valid")) and c.get("max_err_sumnorm") is not None and c["max_err_sumnorm"] <= thr and not c.get("time_limit_hit") and not c.get("outer_killed")
        q1 = sum(bool(c.get("qualified")) for c in cc); q2 = sum(qs(c) for c in cc)
        out.append(f"| {LAB[(sv, fm)]} | {thr:.0e} | {len(cc)} | {q1} | {q2} | {q2 - q1:+d} |")
out.append("\nSum-normalized counts use the representative run of each cell (one run; the two-of-three rule is applied only to the primary measure).")

# T14 timing sensitivity rerun (separate from the primary results)
import glob
rows = []
for f in sorted(glob.glob(os.path.join(RES, "sensitivity_rerun", "runs", "rows", "*", "*.tsv"))):
    for ln in open(f):
        t = ln.rstrip("\n").split("\t")
        if len(t) >= 7: rows.append(dict(job=t[0], node=t[1], config=t[2], name=t[3], primary=float(t[4]) if t[4] else None, rerun=float(t[5]) if t[5] else None, log=t[6]))
if rows:
    h("T14. Timing sensitivity (not the primary result): each cuSKY timed configuration run once more on another H200 at another time; cuSKY is deterministic, so the logs must match and only the wall time may differ")
    same = sum(r["log"].startswith("identical") for r in rows)
    rat = [r["rerun"] / r["primary"] for r in rows if r["primary"] and r["rerun"]]
    out.append(f"{len(rows)} reruns; logs identical to the primary run's: {same} of {len(rows)}. Wall-time ratio rerun / primary: median {statistics.median(rat):.2f}, "
               f"geometric mean {math.exp(sum(math.log(x) for x in rat) / len(rat)):.2f}, min {min(rat):.2f}, max {max(rat):.2f}.\n")
    out.append("| config | file | primary wall (s), node | rerun wall (s), node | rerun / primary | log |")
    out.append("|---|---|---|---|---|---|")
    pn = {(c["config"], c["stem"]): c for c in CELLS}
    for r in sorted(rows, key=lambda r: -(abs(math.log(r["rerun"] / r["primary"])) if r["primary"] and r["rerun"] else 0)):
        c = pn.get((r["config"], r["name"]), {})
        flag = " **" if r["primary"] and r["rerun"] and (r["rerun"] / r["primary"] > 1.5 or r["rerun"] / r["primary"] < 1 / 1.5) else ""
        out.append(f"| {r['config']} | {r['name']} | {ft(r['primary'])}, {(c.get('node') or '?').split('.')[0]} | {ft(r['rerun'])}, {r['node']} | {r['rerun'] / r['primary']:.2f}{flag} | {r['log'][:12]} |")
    facts["T14"] = dict(n=len(rows), identical=same, median=statistics.median(rat), min=min(rat), max=max(rat),
                        outliers=[(r["config"], r["name"], r["primary"], r["rerun"]) for r in rows if r["primary"] and r["rerun"] and (r["rerun"] / r["primary"] > 1.5 or r["rerun"] / r["primary"] < 1 / 1.5)])

open(os.path.join(RES, "report_tables.md"), "w").write("\n".join(out) + "\n")
json.dump(facts, open(os.path.join(RES, "report_facts.json"), "w"), indent=1, default=str)
print(f"report_tables: {len(out)} lines -> {os.path.join(RES, 'report_tables.md')}")
