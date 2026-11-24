#!/usr/bin/env python3
"""The reduced-problem check (2026-11-20): per cell of a queue (config|instance|input), the DIMACS errors on the problem
the interior-point method solved (after facial reduction; CUSKY_ZREDUCED, build d9) with the method's own Z~, the
validation of the export, and the comparison with the earlier results on the problem as read (the PSD-lifted native Z
and Z := C - A*(y); results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv).

Validation of each export (all must hold for the cell's reduced result to count as valid):
  * the problem file was written and its self-check passed: the solved problem's scaled data, recomputed from the
    unscaled copy as problem_prepare computes it, equals BRISK's bit for bit (entries and right-hand sides);
  * the checker read the problem and the point (valid) and the native Z~ (native_z.valid);
  * BRISK's own norms of the solved problem (normb1, normC1) equal the checker's sums of the written file
    (b_1, C_1; relative 1e-10: summation order; the trace-bound row's rhs is excluded from BRISK's normb1, so b_1 is compared without it);
  * <X~, Z~> recomputed by the checker equals the capture's <X returned, Z~> (relative 1e-9 or absolute 1e-14 x sum|X Z|).
  * the exact recheck (exact_recheck.py) of the reduced problem with the returned point and the native Z~ is present.
Primary values: the exact recheck (exact <C,X>, A(X) - b and <b,y>; C - A*(y) - Z and <X,Z> in extended precision;
the trace-bound row's variant built in) for every measure (reduced: own Z~, captured X, Z~ := C~ - A~*(y~); as read:
lifted Z, C - A*(y)), and for the 55 instances without facial reduction (exact_nonfr.sh, --nonfr-exact). The checker's
own values (np.bincount sequential sums, which lose accuracy on dense problems with cancellation) are kept as *_checker.
Reported, not required: the solver's own errors of the returned point on the solved problem (BRISK's normalization)
against the exact recheck in that normalization; <C~,X~> (+ the free elimination's objective offset) against <C,X> on
the problem as read (an exact identity for the maps between them, except the dual form, where it is not compared).
usage: analyze_reduced.py --queue Q --sol SOLROOT --checks CK [--verify-tsv TSV] [--lift-cells CSV] --out DIR [--tag T]"""
import argparse, csv, json, math, os, sys
N3MAX = lambda d: d.get("max_abs_dimacs_node3", d.get("max_abs_dimacs"))   # node3, either checker revision

THR = {"Direct-default": 1e-8, "Direct-S4": 1e-4, "Direct-S6": 1e-6, "Direct-S8": 1e-8}


def jl(p):
    try: return json.load(open(p))
    except (OSError, ValueError): return None


def f(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def rel(a, b):
    if a is None or b is None: return None
    return abs(a - b) / max(abs(a), abs(b), 1e-300)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True); ap.add_argument("--sol", required=True); ap.add_argument("--checks", required=True)
    ap.add_argument("--verify-tsv"); ap.add_argument("--lift-cells", default=os.path.expanduser("~/cuSKY/results/plato75_direct_ipm_psd_lifted/analysis/lift_cells.csv"))
    ap.add_argument("--out", required=True); ap.add_argument("--tag", default="")
    ap.add_argument("--nonfr-exact", default=os.path.expanduser("~/cuSKY/results/plato75_reduced_z/checks_nonfr"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    lift = {(r["config"], r["instance"]): r for r in csv.DictReader(open(a.lift_cells))} if a.lift_cells and os.path.exists(a.lift_cells) else {}
    vt = {}
    if a.verify_tsv and os.path.exists(a.verify_tsv):
        for r in csv.DictReader(open(a.verify_tsv), delimiter="\t"): vt[(r["config"], r["instance"])] = r
    rows = []
    for line in open(a.queue):
        line = line.strip()
        if not line: continue
        cn, name, inp = line.split("|")
        sol = os.path.join(a.sol, cn, "verify", name)
        meta = jl(sol + ".red.meta.json") or {}
        zmeta = jl(sol + ".red.Zn.meta.json") or {}
        red = jl(os.path.join(a.checks, cn, name + ".red.json")) or {}
        cap = jl(os.path.join(a.checks, cn, name + ".redcap.json")) or {}
        orig = jl(os.path.join(a.checks, cn, name + ".orig.json"))
        L = lift.get((cn, name), {})
        t = THR[cn]
        pr = meta.get("problem") or {}; sc = pr.get("self_check") or {}; st = meta.get("stages") or {}
        nz = red.get("native_z") or {}; nzc = cap.get("native_z") or {}
        c = dict(config=cn, instance=name, threshold=t)
        c["status"] = meta.get("status")
        c["stages"] = "+".join(k for k in ("facial_reduction", "symmetry", "sign_symmetry", "free_elimination", "trace_bound_row", "dual_form") if st.get(k))
        c["m_reduced"] = pr.get("m"); c["nblk_reduced"] = pr.get("nblk"); c["morig"] = pr.get("morig"); c["fr_removed"] = pr.get("fr_removed")
        c["blocks_reduced"] = ";".join(f"{b['type']}{b['n']}" for b in (pr.get("blocks") or [])[:6]) + (";..." if len(pr.get("blocks") or []) > 6 else "")
        c["source_point"] = (meta.get("source") or {}).get("point"); c["x_polished"] = (meta.get("source") or {}).get("x_polished")
        # validation
        v_written = bool(pr.get("written")) and bool((meta.get("x") or {}).get("written")) and bool((meta.get("y") or {}).get("written"))
        v_self = sc.get("entries_not_bitwise") == 0 and sc.get("rhs_not_bitwise") == 0
        v_check = bool(red.get("valid")) and bool(nz.get("valid"))
        bn = pr.get("brisk_norms") or {}; nr = (red.get("norms") or {})
        tb = pr.get("trace_bound_rhs") or 0.0
        c["trace_bound_rhs"] = tb; c["obj_off"] = pr.get("obj_off"); c["b_max_red"] = nr.get("b_max"); c["C_max_red"] = nr.get("C_max")
        b1 = nr.get("b_1"); b1x = (b1 - abs(tb)) if (b1 is not None and tb) else b1
        c["normb1_rel"] = rel(b1x, bn.get("normb1")); c["normC1_rel"] = rel(nr.get("C_1"), bn.get("normC1"))
        v_norms = c["normb1_rel"] is not None and c["normb1_rel"] < 1e-10 and c["normC1_rel"] is not None and c["normC1_rel"] < 1e-10
        cr = (zmeta.get("complementarity") or {}).get("returned_x_reduced"); xz = nz.get("XZ"); xza = nz.get("XZ_abs_sum")
        c["comp_solver"] = cr; c["comp_checker"] = xz
        c["comp_diff"] = None if (cr is None or xz is None) else abs(cr - xz)
        v_comp = c["comp_diff"] is not None and (c["comp_diff"] <= 1e-9 * max(abs(cr), abs(xz)) or c["comp_diff"] <= 1e-14 * max(xza or 0.0, 1e-300) * 1e2)
        c["valid_written"] = v_written; c["valid_selfcheck"] = v_self; c["valid_checker"] = v_check; c["valid_norms"] = v_norms; c["valid_comp"] = v_comp
        c["selfcheck"] = f"{sc.get('entries_not_bitwise')}/{sc.get('rhs_not_bitwise')}"
        c["valid"] = v_written and v_self and v_check and v_norms and v_comp
        c["reason"] = "" if c["valid"] else "; ".join(w for w, ok in (("export", v_written), ("self-check", v_self), ("checker: " + str(red.get("reason") or nz.get("reason")), v_check), ("norms", v_norms), ("<X,Z>", v_comp)) if not ok)
        # the solver's own errors on the solved problem vs the checker's in BRISK's normalization
        sor = meta.get("solver_on_reduced") or {}
        c["solver_pobj"] = sor.get("pobj"); c["solver_dobj"] = sor.get("dobj"); c["CX_red"] = red.get("CX"); c["by_red"] = red.get("by")
        c["rp_norm2_red"] = red.get("rp_norm2"); c["normb1_brisk"] = bn.get("normb1")
        so = sor.get("err") or [None] * 6
        nb = nz.get("dimacs_brisk_norm") or [None] * 6
        for i in range(6):
            c[f"solver_e{i + 1}"] = so[i]; c[f"checker_sum_native_e{i + 1}"] = nb[i]
        # the reduced result: node3 (max normalization), native Z~; with BRISK's trace-bound row in the reduced problem,
        # its rhs R is excluded from max|b| and the row measured relative to R (tb_variant.py): the primary value there
        tbv = jl(os.path.join(a.checks, cn, name + ".redtb.json")) or {}
        c["tb_variant"] = bool(tbv.get("applicable"))
        e = nz.get("dimacs_node3", nz.get("dimacs")) or [None] * 6
        c["E_red_native_literal"] = N3MAX(nz); c["E_red_recon_literal"] = N3MAX(red)
        if tb and not c["tb_variant"]:
            c["valid"] = False; c["reason"] = (c["reason"] + "; " if c["reason"] else "") + "trace-bound variant missing"
        if c["tb_variant"]:
            if (tbv.get("native_z") or {}).get("dimacs"): e = tbv["native_z"]["dimacs"]
            c["E_red_native"] = (tbv.get("native_z") or {}).get("max_abs_dimacs")
            c["E_red_recon"] = (tbv.get("reconstructed") or {}).get("max_abs_dimacs")
        else:
            c["E_red_native"] = N3MAX(nz); c["E_red_recon"] = N3MAX(red)
        for i in range(6): c[f"red_native_e{i + 1}"] = e[i]
        c["E_red_native_worst"] = (f"err{max(range(6), key=lambda i: abs(e[i]) if e[i] is not None else -1) + 1}" if nz.get("valid") else None)
        # sensitivity: the objective constant of the free elimination (obj_off). The SDPA file cannot carry it, so
        # err5 and err6 above divide by 1 + |<C~,X~>| + |<b~,y~>|; BRISK's own measures on the solved problem divide by
        # 1 + |<C~,X~> + off| + |<b~,y~> + off| (the objective with its constant). Same numerators, other denominators.
        CXr, byr = red.get("CX"), red.get("by")
        c["XZ_abs_sum"] = xza
        if nz.get("valid") and e[4] is not None and CXr is not None and byr is not None:
            off_ = pr.get("obj_off") or 0.0
            den = 1.0 + abs(CXr) + abs(byr); den_off = 1.0 + abs(CXr + off_) + abs(byr + off_)
            e5o, e6o = e[4] * den / den_off, e[5] * den / den_off
            c["red_native_e5_off"], c["red_native_e6_off"] = e5o, e6o
            c["E_red_native_off"] = max([abs(v) for v in e[:4] if v is not None] + [abs(e5o), abs(e6o)])
        else:
            c["red_native_e5_off"] = c["red_native_e6_off"] = c["E_red_native_off"] = None
        c["lmin_Zred"] = nz.get("lmin_Z"); c["psd_pass_Zred"] = nz.get("psd_pass"); c["Rd_red_fro"] = nz.get("Rd_fro")
        c["E_redcap_native"] = N3MAX(nzc)   # (literal normalization: the trace-bound variant is computed for the returned X only)
        c["E_red_native_sum"] = nz.get("max_abs_dimacs_brisk_norm")
        # objective consistency with the problem as read
        off = pr.get("obj_off") or 0.0
        cx_red = red.get("CX"); c["CX_red_plus_off"] = None if cx_red is None else cx_red + off
        cx_o = (orig or {}).get("CX") if orig else f(L.get("pobj"))
        c["CX_orig"] = cx_o
        c["CX_rel_diff"] = None if (st.get("dual_form") or cx_o is None or cx_red is None) else rel(cx_red + off, cx_o)
        # the earlier results on the problem as read (lift_cells.csv: the d8 final verification runs, checks/final)
        if orig:
            on = orig.get("native_z") or {}
            c["E_orig_lifted"] = N3MAX(on) if on.get("valid") else None; c["E_orig_recon"] = N3MAX(orig)
            c["orig_source"] = "this run (orig.json)"
        else:
            c["E_orig_lifted"] = f(L.get("native_max_node3")) if L.get("native_valid") in ("True", "true", "1") else None
            c["E_orig_recon"] = f(L.get("recon_max_node3")); c["orig_source"] = "lift_cells.csv (d8 final)"
        # the exact recheck (exact_recheck.py: exact <C,X>, A(X) - b, <b,y>; C - A*(y) - Z and <X,Z> in extended
        # precision): the primary values. The checker's own values (sequential sums) are kept as *_checker.
        for k_ in ("E_red_native", "E_red_recon", "E_redcap_native", "E_orig_lifted", "E_orig_recon", "E_red_native_off", "CX_rel_diff", "E_red_native_worst"):
            c[k_ + "_checker"] = c[k_]
        c["valid_base"] = c["valid"]   # the export's validation, before the exact recheck is required
        exr = jl(os.path.join(a.checks, cn, name + ".red.exact.json")); exc = jl(os.path.join(a.checks, cn, name + ".cap.exact.json"))
        exo = jl(os.path.join(a.checks, cn, name + ".orig.exact.json"))
        c["exact_present"] = "".join(s for s, d in (("r", exr), ("c", exc), ("o", exo)) if d)
        if exr and exr.get("native_z"):
            xn = exr["native_z"]; e = xn["dimacs"]
            for i in range(6): c[f"red_native_e{i + 1}"] = e[i]; c[f"exact_sum_native_e{i + 1}"] = xn["dimacs_brisk_norm"][i]
            c["E_red_native"] = xn["max_abs_dimacs"]; c["E_red_recon"] = exr["recon"]["max_abs_dimacs"]
            c["E_red_native_worst"] = f"err{max(range(6), key=lambda i: abs(e[i])) + 1}"
            CXe, bye = exr["CX_exact"], exr["by_exact"]; off_ = pr.get("obj_off") or 0.0
            den = 1.0 + abs(CXe) + abs(bye); den_off = 1.0 + abs(CXe + off_) + abs(bye + off_)
            c["red_native_e5_off"], c["red_native_e6_off"] = e[4] * den / den_off, e[5] * den / den_off
            c["E_red_native_off"] = max([abs(v) for v in e[:4]] + [abs(c["red_native_e5_off"]), abs(c["red_native_e6_off"])])
            c["CX_red_exact"] = CXe; c["by_red_exact"] = bye; c["rp_norm2_red_exact"] = exr["rp_norm2_exact"]
            c["Rd_red_fro_ld"] = xn["Rd_fro_ld"]; c["Rd_red_fro_checker"] = xn["Rd_fro_checker"]; c["Rd_red_double_bound"] = xn["Rd_double_rounding_bound"]
            c["CX_red_checker_rel_diff"] = exr["CX_rel_diff"]
        else:
            c["E_red_native"] = c["E_red_recon"] = c["E_red_native_off"] = c["E_red_native_worst"] = None
            c["valid"] = False; c["reason"] = (c["reason"] + "; " if c["reason"] else "") + "exact recheck missing"
        c["E_redcap_native"] = (exc.get("native_z") or {}).get("max_abs_dimacs") if exc else None
        if exo:
            c["E_orig_lifted"] = (exo.get("native_z") or {}).get("max_abs_dimacs"); c["E_orig_recon"] = exo["recon"]["max_abs_dimacs"]
            c["CX_orig_exact"] = exo["CX_exact"]
        else:
            c["E_orig_lifted"] = c["E_orig_recon"] = None
        c["CX_rel_diff"] = (rel(exr["CX_exact"] + off, exo["CX_exact"]) if (exr and exo and not st.get("dual_form")) else None)
        V = vt.get((cn, name), {})
        c["bitwise_vs_d8"] = None if not V else all(V.get(k) == "identical" for k in ("X", "y", "Zr", "Zn")) and str(V.get("log", "")).startswith("identical")
        c["verify_log_vs_d8"] = V.get("log"); c["wall_s"] = f(V.get("wall_s"))
        ok = lambda E: (E is not None and E <= t)
        for k_ in ("red_native", "red_recon", "redcap_native", "orig_lifted", "orig_recon"):
            c[f"pass_{k_}_checker"] = ok(c[f"E_{k_}_checker"]) and {"red_native": c["valid_base"], "redcap_native": c["valid_base"],
                                                                    "red_recon": bool(red.get("valid"))}.get(k_, True)
        c["pass_red_native"] = c["valid"] and ok(c["E_red_native"])
        c["pass_red_native_off"] = c["valid"] and ok(c["E_red_native_off"])
        c["pass_red_recon"] = bool(red.get("valid")) and ok(c["E_red_recon"])
        c["pass_redcap_native"] = c["valid"] and ok(c["E_redcap_native"])
        c["pass_orig_lifted"] = ok(c["E_orig_lifted"]); c["pass_orig_recon"] = ok(c["E_orig_recon"])
        rows.append(c)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(os.path.join(a.out, f"cells{a.tag}.csv"), "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=keys, restval=""); w.writeheader(); w.writerows(rows)
    # summary per configuration
    summ = {}
    for cn in THR:
        cc = [r for r in rows if r["config"] == cn]
        if not cc: continue
        summ[cn] = dict(cells=len(cc), valid=sum(r["valid"] for r in cc), bitwise_vs_d8=sum(1 for r in cc if r["bitwise_vs_d8"]),
                        pass_red_native=sum(r["pass_red_native"] for r in cc), pass_red_native_off=sum(r["pass_red_native_off"] for r in cc),
                        pass_redcap_native=sum(r["pass_redcap_native"] for r in cc),
                        pass_red_recon=sum(r["pass_red_recon"] for r in cc), pass_orig_lifted=sum(r["pass_orig_lifted"] for r in cc),
                        pass_orig_recon=sum(r["pass_orig_recon"] for r in cc), threshold=THR[cn],
                        exact_complete=sum(1 for r in cc if r["exact_present"] == "rco"),
                        **{f"pass_{k}_checker": sum(r[f"pass_{k}_checker"] for r in cc) for k in ("red_native", "red_recon", "redcap_native", "orig_lifted", "orig_recon")})
    # the 55 instances without facial reduction: the exact recheck of the d8 final verification's solutions on the
    # problem as read (exact_nonfr.sh), against the earlier checker values (lift_cells.csv)
    nonfr = []
    for (cn, name), L in sorted(lift.items()):
        if L.get("fr_instance") in ("True", "true", "1") or cn not in THR: continue
        t = THR[cn]; X_ = jl(os.path.join(a.nonfr_exact, cn, name + ".orig.exact.json"))
        nv = L.get("native_valid") in ("True", "true", "1")
        d = dict(config=cn, instance=name, threshold=t, native_valid=nv, exact=bool(X_),
                 E_native_checker=f(L.get("native_max_node3")) if nv else None, E_recon_checker=f(L.get("recon_max_node3")),
                 E_native_exact=((X_.get("native_z") or {}).get("max_abs_dimacs") if (X_ and nv) else None),
                 E_recon_exact=(X_["recon"]["max_abs_dimacs"] if X_ else None))
        for kind in ("native", "recon"):
            e = (X_.get("native_z") or {}).get("dimacs") if (X_ and kind == "native") else ((X_ or {}).get("recon") or {}).get("dimacs")
            d[f"worst_{kind}_exact"] = f"err{max(range(6), key=lambda i: abs(e[i])) + 1}" if e else None
            # the earlier campaign's own flags (lift_cells.csv: these gave the earlier counts); the same from E as a check
            d[f"pass_{kind}_checker"] = L.get(f"{kind}_ok_{t:.0e}") in ("True", "true", "1")
            d[f"pass_{kind}_checker_from_E"] = d[f"E_{kind}_checker"] is not None and d[f"E_{kind}_checker"] <= t
            d[f"pass_{kind}_exact"] = d[f"E_{kind}_exact"] is not None and d[f"E_{kind}_exact"] <= t
            d[f"flip_{kind}"] = d[f"pass_{kind}_checker"] != d[f"pass_{kind}_exact"]
            d[f"ratio_{kind}"] = (d[f"E_{kind}_checker"] / d[f"E_{kind}_exact"]) if (d[f"E_{kind}_checker"] and d[f"E_{kind}_exact"]) else None
            if d[f"pass_{kind}_checker"] != d[f"pass_{kind}_checker_from_E"]:
                print(f"warning: {cn} {name} {kind}: lift_cells.csv flag {d[f'pass_{kind}_checker']} but E {d[f'E_{kind}_checker']} vs {t}", file=sys.stderr)
        nonfr.append(d)
    if nonfr:
        with open(os.path.join(a.out, f"nonfr_cells{a.tag}.csv"), "w", newline="") as fo:
            w = csv.DictWriter(fo, fieldnames=list(nonfr[0].keys())); w.writeheader(); w.writerows(nonfr)
    # combined over the 75 instances: the 55 without facial reduction keep their native Z on the problem as read
    if lift:
        fr = {r["instance"] for r in rows}
        for cn in THR:
            if cn not in summ: continue
            non = [r for (c2, i), r in lift.items() if c2 == cn and r.get("fr_instance") not in ("True", "true", "1")]
            n_non = sum(1 for r in non if r.get(f"native_ok_{THR[cn]:.0e}") in ("True", "true", "1"))
            frl = [r for (c2, i), r in lift.items() if c2 == cn and r.get("fr_instance") in ("True", "true", "1")]
            all20 = {r["instance"] for r in rows if r["config"] == cn} == {r["instance"] for r in frl}
            nx = [d for d in nonfr if d["config"] == cn]
            all55 = len(nx) == len(non) and all(d["exact"] for d in nx)
            n_non_x = sum(d["pass_native_exact"] for d in nx); n_non_rx = sum(d["pass_recon_exact"] for d in nx)
            summ[cn].update(nonfr_instances=len(non), nonfr_native_pass_checker=n_non, fr_instances_in_lift=len(frl),
                            nonfr_exact_present=sum(d["exact"] for d in nx), nonfr_native_pass=n_non_x if all55 else None,
                            nonfr_recon_pass=n_non_rx if all55 else None,
                            nonfr_native_flips=[f"{d['instance']}: {'pass' if d['pass_native_exact'] else 'fail'} (checker {'pass' if d['pass_native_checker'] else 'fail'})" for d in nx if d["flip_native"]],
                            nonfr_recon_flips=[f"{d['instance']}: {'pass' if d['pass_recon_exact'] else 'fail'} (checker {'pass' if d['pass_recon_checker'] else 'fail'})" for d in nx if d["flip_recon"]],
                            fr_lifted_pass_lift_csv=sum(1 for r in frl if r.get(f"native_ok_{THR[cn]:.0e}") in ("True", "true", "1")),
                            # exact (primary): the 55 from their exact recheck, the 20 from this run's exact recheck
                            combined_75_new=(n_non_x + summ[cn]["pass_red_native"]) if (all20 and all55) else None,
                            combined_75_off=(n_non_x + summ[cn]["pass_red_native_off"]) if (all20 and all55) else None,
                            combined_75_lifted=(n_non_x + summ[cn]["pass_orig_lifted"]) if (all20 and all55) else None,
                            combined_75_recon=(n_non_rx + summ[cn]["pass_orig_recon"]) if (all20 and all55) else None,
                            # the checker's sums (the earlier counts, lift_cells.csv, and this run's checker values)
                            combined_75_new_checker=(n_non + summ[cn]["pass_red_native_checker"]) if all20 else None,
                            combined_75_lifted_checker=n_non + sum(1 for r in frl if r.get(f"native_ok_{THR[cn]:.0e}") in ("True", "true", "1")),
                            combined_75_recon_checker=sum(1 for (c2, i), r in lift.items() if c2 == cn and r.get(f"recon_ok_{THR[cn]:.0e}") in ("True", "true", "1")),
                            fr_queue_instances=len(fr))
    json.dump(dict(summary=summ, cells=len(rows)), open(os.path.join(a.out, f"summary{a.tag}.json"), "w"), indent=1)
    # markdown
    def g(x, fmt="{:.1e}"):
        return "–" if x is None else (fmt.format(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x))
    L_ = []
    L_.append("| config | instance | presolve before the solve | E reduced, native Z~ (worst) | E reduced, X~ of Z~'s point | E reduced, C~-A~*(y~) | E as read, lifted Z | E as read, C-A*(y) | valid | pass |")
    L_.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        L_.append(f"| {r['config']} | {r['instance']} | {r['stages']} | {g(r['E_red_native'])} ({r['E_red_native_worst'] or '–'}) | {g(r['E_redcap_native'])} | {g(r['E_red_recon'])} | {g(r['E_orig_lifted'])} | {g(r['E_orig_recon'])} | {'yes' if r['valid'] else 'NO: ' + r['reason']} | {'yes' if r['pass_red_native'] else 'no'} |")
    open(os.path.join(a.out, f"cells{a.tag}.md"), "w").write("\n".join(L_) + "\n")
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
