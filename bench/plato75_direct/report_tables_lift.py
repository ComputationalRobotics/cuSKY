#!/usr/bin/env python3
"""The tables of docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md, generated from the merged analysis
(results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv, lift_summary.json), so that no number is copied by hand.
Writes <analysis>/report_tables.md (sections B, C, D) and prints it.
usage: report_tables_lift.py [analysis dir]"""
import csv, json, math, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
A = sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, "results/plato75_direct_ipm_psd_lifted/analysis")
CF = ["Direct-default", "Direct-S4", "Direct-S6", "Direct-S8"]
SHORT = {"Direct-default": "default", "Direct-S4": "S4", "Direct-S6": "S6", "Direct-S8": "S8"}


def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def b(x): return x == "True"


def fe(x, d=1):
    x = num(x) if not isinstance(x, (int, float)) else x
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}e}"


def main():
    cells = list(csv.DictReader(open(os.path.join(A, "lift_cells.csv"))))
    S = json.load(open(os.path.join(A, "lift_summary.json")))
    sm = S["summary"]; out = []
    P = out.append
    by = {(c["config"], c["instance"]): c for c in cells}
    fr = sorted({c["instance"] for c in cells if b(c["fr_instance"])}, key=str.lower)
    # ---------------- B: recovery of the 20
    P("### B.1 The 20 facial-reduction instances (all four configurations)\n")
    P("Orders: original → reduced, per lifted block (the reduction is the same in the four configurations). λ_min(Z) is the worst of the four, with its rounding bound (the checker's PSD test is λ_min ≥ −10 × bound). err3 is the node3 dual equality error of the lifted Z (min–max over the four). The residual split is ‖Rd‖_F on the face and off it (Direct-S6; only where the checker could verify the basis independently).\n")
    P("| Instance | Lifted blocks | Other stages | Z recovered | PSD pass | worst λ_min(Z) (bound) | worst λ_min(Z̃) | err3 (node3), min–max | ‖Rd‖ on / off the face (S6) | X polished |")
    P("|---|---|---|---|---|---|---|---|---|---|")
    for inst in fr:
        cc = [by[(cf, inst)] for cf in CF if (cf, inst) in by]
        lb, meth = [], {}
        for c in cc:   # (the blocks are the same in the four configurations; the method can differ: list each, with where)
            if not c["lift_blocks"]: continue
            bl = json.loads(c["lift_blocks"])
            if not lb: lb = bl
            for i, x in enumerate(bl): meth.setdefault(i, {}).setdefault(x["method"].split(" ")[0], []).append(SHORT[c["config"]])
        def mdesc(i, x):
            m = meth.get(i, {x["method"].split(" ")[0]: []})
            if len(m) == 1: return next(iter(m))
            return "; ".join(f"{k} ({', '.join(v)})" for k, v in sorted(m.items(), key=lambda kv: -len(kv[1])))
        desc = "; ".join(f"{x['n_orig']}→{x['n_cur']} {mdesc(i, x)}" + (" (T not orthonormal)" if (x.get("max_abs_TtT_minus_I") or 0) >= 0.5 else "")
                         for i, x in enumerate(lb[:3])) + (f"; +{len(lb) - 3} more" if len(lb) > 3 else "")
        maps = cc[0]["native_maps"] or ""
        st = [n for k, n in (("dual form", "dual form"), ("symmetry reduction:", "symmetry"), ("sign-symmetry", "sign symmetry"), ("free elimination", "free elim."), ("trace-bound", "trace bound")) if k in maps]
        if not lb and "dual form" in maps: desc = "(the dual form's primal: BRISK's own X map)"
        rec = sum(b(c["native_valid"]) for c in cc); psd = sum(c["psd_pass"] == "True" for c in cc)
        w = min(cc, key=lambda c: num(c["lmin_Zn"]) if num(c["lmin_Zn"]) is not None else 1e300)
        lr = [num(c["lmin_Z_reduced"]) for c in cc if num(c["lmin_Z_reduced"]) is not None]
        e3 = [num(c["native_e3"]) for c in cc if num(c["native_e3"]) is not None]
        s6 = by.get(("Direct-S6", inst), {})
        split = f"{fe(s6.get('Rd_on_face_fro'))} / {fe(s6.get('Rd_off_face_fro'))}" if num(s6.get("Rd_on_face_fro")) is not None else "–"
        pol = sum(c["x_polished"] == "True" for c in cc)
        P(f"| {inst} | {desc or '–'} | {', '.join(st) or '–'} | {rec}/4 | {psd}/4 | {fe(w['lmin_Zn'])} ({fe(w['eig_rounding_Zn'], 0)}) | {fe(min(lr)) if lr else '–'} | "
          f"{fe(min(e3)) if e3 else '–'} – {fe(max(e3)) if e3 else '–'} | {split} | {pol}/4 |")
    dp = by.get(("Direct-S6", "diamond_patch"))
    if dp:
        P(f"\n**diamond_patch at Direct-S6.** Z recovered: {dp['native_valid']} (source: {dp['native_source']}, iteration {dp['native_iteration']}); PSD pass {dp['psd_pass']} "
          f"(λ_min {fe(dp['lmin_Zn'])}); max node3 {fe(dp['native_max_node3'])} with this Z, {fe(dp['recon_max_node3'])} with C − A*(y); returned X polished: {dp['x_polished']}. "
          f"The solve is unchanged: {dp['rerun_vs_d4_verify_log']} verification log, X {dp['rerun_vs_d4_X']}, y {dp['rerun_vs_d4_y']} against the previous campaign.\n")
    # ---------------- C: accuracy
    P("### C.1 Qualified instances, per target precision (independent node3 errors; 75 instances)\n")
    P("Each row is the configuration matched to the threshold (as in the previous report). A cell qualifies when its run ended within the limit with a valid solution and its max |node3 error| is at most the threshold.\n")
    P("| Precision (configuration) | New Direct, PSD-lifted Z (primary) | New Direct, C − A*(y) | Previous Direct, native Z | Previous Direct, C − A*(y) | Historical cuSKY, C − A*(y) | cuLoRADS 1.1.0, C − A*(y) | Native/lifted Z available | PSD pass |")
    P("|---|---|---|---|---|---|---|---|---|")
    for t, cf in (("1e-04", "Direct-S4"), ("1e-06", "Direct-S6"), ("1e-08", "Direct-S8")):
        s = sm[cf]
        P(f"| {t.replace('e-0', 'e-')} ({cf}) | **{s[f'solved_native_{t}']}** | {s[f'solved_recon_{t}']} | {s[f'd4_solved_native_{t}']} | {s[f'd4_solved_recon_{t}']} | {s.get('hist_solved', '–')} | {s.get('lor_solved', '–')} | {s['native_available']}/75 | {s['psd_pass']}/{s['native_available']} |")
    s = sm["Direct-default"]
    fn, fr_ = s.get("flags_native", {}), s.get("flags_recon", {})
    fl = lambda d: f"{d.get('', 0)} accurate, {d.get('a', 0)} a, {d.get('f', 0)} f, {d.get('t', 0)} t"
    P(f"| PLATO-style flags (Direct-default) | {fl(fn)} | {fl(fr_)} | – | – | {fl(s.get('flags_hist', {}))} | {fl(s.get('flags_lor', {}))} | {s['native_available']}/75 | {s['psd_pass']}/{s['native_available']} |")
    P("\n### C.2 Every configuration at every threshold (new Direct IPM: PSD-lifted Z / C − A*(y); in brackets the 20 facial-reduction instances)\n")
    P("| Configuration | 1e-4 | 1e-6 | 1e-8 | sum-normalized, PSD-lifted Z: 1e-4 / 1e-6 / 1e-8 |")
    P("|---|---|---|---|---|")
    for cf in CF:
        s = sm[cf]
        P(f"| {cf} | " + " | ".join(f"{s[f'solved_native_{t}']} / {s[f'solved_recon_{t}']} [{s[f'solved_native_{t}_fr20']} / {s[f'solved_recon_{t}_fr20']}]" for t in ("1e-04", "1e-06", "1e-08"))
          + " | " + " / ".join(str(s[f"solved_native_sum_{t}"]) for t in ("1e-04", "1e-06", "1e-08")) + " |")
    D = S["distributions_log10"]
    P("\n### C.3 The six node3 errors: distributions (log10 of |error|; median [75th percentile, max]; cells with a valid Z)\n")
    P("| Configuration | Set | Z | err1 | err2 | err3 | err4 | err5 | err6 | max |")
    P("|---|---|---|---|---|---|---|---|---|---|")
    for cf in CF:
        for lab, nm in (("fr20", "20 FR"), ("other55", "55 others")):
            for kind in ("native", "recon"):
                d = D[cf][lab]
                row = []
                for i in range(1, 7):
                    q = d[f"{kind}_e{i}"]
                    row.append(f"{q['median']:.1f} [{q['p75']:.1f}, {q['max']:.1f}]" if q.get("n") else "–")
                q = d[f"{kind}_max"]
                row.append(f"{q['median']:.1f} [{q['p75']:.1f}, {q['max']:.1f}]" if q.get("n") else "–")
                P(f"| {SHORT[cf]} | {nm} | {'lifted' if kind == 'native' else 'C − A*(y)'} | " + " | ".join(row) + " |")
    P("\n(log10 of 1e-300 marks an exact zero.)\n")
    # residuals and complementarity
    P("### C.4 Dual equality residual and complementarity of the lifted Z\n")
    P("| Configuration | ‖Rd‖_F median [max], 20 FR | ‖Rd‖_F median [max], 55 others | err6 (node3) median [max], 20 FR | same-iterate cells: max \\|⟨X,Z⟩ − ⟨X̃,Z̃⟩\\| / Σ\\|X∘Z\\| | polished cells: median of that ratio | dual-form cells (X reconstructed by BRISK): max of that ratio |")
    P("|---|---|---|---|---|---|---|")
    for cf in CF:
        f_ = [c for c in cells if c["config"] == cf and b(c["native_valid"]) and b(c["fr_instance"])]
        o_ = [c for c in cells if c["config"] == cf and b(c["native_valid"]) and not b(c["fr_instance"])]
        md = lambda xs: (statistics.median(xs), max(xs)) if xs else (None, None)
        a1 = md([num(c["Rd_fro"]) for c in f_ if num(c["Rd_fro"]) is not None]); a2 = md([num(c["Rd_fro"]) for c in o_ if num(c["Rd_fro"]) is not None])
        a3 = md([abs(num(c["native_e6"])) for c in f_ if num(c["native_e6"]) is not None])
        s = sm[cf]
        P(f"| {cf} | {fe(a1[0])} [{fe(a1[1])}] | {fe(a2[0])} [{fe(a2[1])}] | {fe(a3[0])} [{fe(a3[1])}] | {fe(s.get('comp_rel_diff_same_iterate_max'))} ({s.get('comp_same_iterate_n')} cells) | {fe(s.get('comp_rel_diff_polished_median'))} ({s.get('comp_polished_n')} cells) | {fe(s.get('comp_rel_diff_dual_form_max'))} ({s.get('comp_dual_form_n')} cells) |")
    # ---------------- D: performance
    P("\n### D.1 The 81 rerun cells: previous and new timed runs (median wall seconds, iterations)\n")
    P("| Instance | " + " | ".join(f"{SHORT[cf]}: d4 → new s (iters)" for cf in CF) + " | lift s (S6) | lift self-checks s (S6) | peak GPU MiB (S6) | peak RSS GB (S6) |")
    P("|---|---|---|---|---|---|---|---|---|")
    for inst in fr + ["diamond_patch"]:
        row = []
        for cf in CF:
            c = by.get((cf, inst))
            if c and c["cell_source"] == "rerun":
                it = c["iterations"] if c["iterations"] == c["d4_iterations"].split(".")[0] else f"{c['d4_iterations'].split('.')[0]}→{c['iterations']}"
                row.append(f"{num(c['d4_wall_s']):.1f} → {num(c['wall_s']):.1f} ({it})")
            else: row.append("(reused)")
        s6 = by.get(("Direct-S6", inst), {})
        P(f"| {inst} | " + " | ".join(row) + f" | {fe(s6.get('t_lift_s'))} | {fe(s6.get('t_lift_check_s'))} | {s6.get('gpumem_used_mib') or '–'} | {(num(s6.get('max_rss_kb')) or 0) / 1e6:.1f} |")
    P("\n### D.2 SGM₁₀ over the 75 instances (wall seconds; unsolved = 10,800 s)\n")
    P("| View | Unpenalized SGM₁₀, new Direct | New Direct, PSD-lifted Z | New Direct, C − A*(y) | Historical cuSKY | cuLoRADS 1.1.0 |")
    P("|---|---|---|---|---|---|")
    for cf, v in (("Direct-default", "A (PLATO-style)"), ("Direct-S4", "B (1e-4)"), ("Direct-S6", "C (1e-6)"), ("Direct-S8", "D (1e-8)")):
        s = sm[cf]
        P(f"| {v} | {s['sgm_wall_unpenalized']:.1f} s | {s['sgm_native']:.1f} s | {s['sgm_recon']:.1f} s | {s['sgm_hist']:.1f} s | {s['sgm_lor']:.1f} s |")
    P("\n### D.3 Provenance of the 300 cells\n")
    P("| Configuration | cells | rerun (d7) | reused (d4 timed runs) | reused: d7 regression identical to d4 | final verification (d8) identical to its reference | of which the native Z is new | final verification log = timed log | rerun (d7) vs d4: r1 log / verification log / X / y identical |")
    P("|---|---|---|---|---|---|---|---|---|")
    for cf in CF:
        s = sm[cf]; r = s.get("rerun_vs_d4_identical", {})
        P(f"| {cf} | {s['n']} | {s['rerun']} | {s['reused']} | {s['regression_identical']} of {s['reused']} | {s['final_identical']} of {s['n']} | {s['final_Zn']['new']} | {s['verify_equal']} | {r.get('r1_log')} / {r.get('verify_log')} / {r.get('X')} / {r.get('y')} of {r.get('n')} |")
    # ---------------- E.7: the previous native-Z failures, by cause
    P("\n### E.7 The previous experiment's native-Z failures, by cause (each configuration at its own threshold)\n")
    P("| Threshold (configuration) | Previous native-Z failures | ... without a native Z (facial reduction; diamond_patch S6) | ... of these, now qualified with the lifted Z | ... err3 the largest error, C − A*(y) passes | ... err3 the largest error, C − A*(y) fails too | ... a polished X (err6 the largest) | ... numerics | Previous failures with a native Z |")
    P("|---|---|---|---|---|---|---|---|---|")
    for t, cf in (("1e-04", "Direct-S4"), ("1e-06", "Direct-S6"), ("1e-08", "Direct-S8")):
        cc = [c for c in cells if c["config"] == cf]
        F = [c for c in cc if not b(c[f"d4_native_ok_{t}"])]
        Fu = [c for c in F if not b(c["d4_native_valid"])]
        ok = [c for c in Fu if b(c[f"native_ok_{t}"])]
        rest = [c for c in Fu if c not in ok]
        cat = lambda pre: [c for c in rest if c["fail_reason"].startswith(pre)]
        e3p, e3f = cat("dual equality residual (err3 of the native Z the largest; the reconstructed Z passes"), cat("dual equality residual (err3 of the native Z the largest; the reconstructed Z fails")
        pol, numc = cat("complementarity of the polished X"), cat("numerical")
        other = [c for c in rest if c not in e3p + e3f + pol + numc]
        nm = lambda xs: f"{len(xs)}" + (f" ({', '.join(sorted(c['instance'] for c in xs))})" if xs and len(xs) <= 6 else "")
        P(f"| {t.replace('e-0', 'e-')} ({cf}) | {len(F)} | {len(Fu)} | {nm(ok)} | {nm(e3p)} | {nm(e3f)} | {nm(pol)} | {nm(numc)}" + (f" (other: {nm(other)})" if other else "") + f" | {len(F) - len(Fu)} |")
    txt = "\n".join(out) + "\n"
    open(os.path.join(A, "report_tables.md"), "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
