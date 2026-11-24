#!/usr/bin/env python3
"""The merged 75-instance analysis of the PSD-lifted native-Z experiment (2026-11-18): 300 (configuration, instance)
cells, exactly one per pair. The timed runs of a cell come from one source:
  * rerun: the 20 facial-reduction instances in all four configurations and diamond_patch at Direct-S6 (81 cells): the
    new campaign (results/plato75_direct_ipm_psd_lifted/runs: timed runs r1..r3, build d7);
  * reused: the other 219 cells: the Direct-IPM campaign's timed runs (results/plato75_direct_ipm_native_z/runs, build
    d4), reused only after their verification runs were repeated with the new builds and found identical (d7:
    regression55/; the final build d8: verify_final/; log, X, y, C - A'y and the native Z bitwise; the brief's test 12).
The verification solution of every cell (X, y, the PSD-lifted Z) is the final build's (verify_final/, build d8), each
compared with its reference (d4 for the reused cells, the d7 rerun for the rerun cells), and checked by this checker
(checks/final/). A cell whose final run differs from its reference is flagged and listed.
Qualification as in analyze_direct.py (node3 errors of the independent checker; ended within the limit; no direct-only
stop), with the native Z now the PSD-lifted one where facial reduction applies. Historical cuSKY and cuLoRADS cells:
results/plato75/analysis/plato75_per_instance.csv (reconstructed Z), as before.
Writes <out>/lift_cells.csv, lift_runs.csv, lift_summary.json, lift_tables.md, *.png.
usage: analyze_lift.py   (environment PLATO75L_OUT to write elsewhere)"""
import csv, json, math, os, re, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(R, "bench", "plato75"))
import analyze_direct as AD   # noqa: E402
import scoring                # noqa: E402

L = os.path.join(R, "results/plato75_direct_ipm_psd_lifted")
D4_RUNS = os.path.join(R, "results/plato75_direct_ipm_native_z/runs")
D4_CELLS = os.path.join(R, "results/plato75_direct_ipm_native_z/analysis/direct_cells.csv")
NEW_RUNS = os.path.join(L, "runs"); REG = os.path.join(L, "regression55"); VER = os.path.join(L, "verify_final")
CHK = os.path.join(L, "checks/final")
OUT = os.environ.get("PLATO75L_OUT", os.path.join(L, "analysis"))
FR20 = ("G40_mb G48_mb G60_mb G60mc biomedP cancer_100 e_moment_quadknap_17_100_0.5_2_2 e_moment_stable_17_0.5_2_2 fap09 foot hand "
        "inc_1200 neu1 neu2 neu3 neu3g spar060-020-1_LS swissroll taha1b tiger_texture").split()
CONFIGS = AD.CONFIGS; THR = AD.THR
CHECKER = os.path.join(R, "tools/dimacs_check.py")


def jload(p):
    try: return json.load(open(p))
    except (OSError, ValueError): return None


def parse(runs_dir, cfg, rep, inst):
    AD.RUNS = runs_dir
    r = AD.parse_run(cfg, rep, inst)
    if r is not None:
        meta = AD.read(os.path.join(runs_dir, cfg, rep, inst + ".meta")) or ""
        m = re.search(r"job (\S+)", meta); r["job"] = m.group(1) if m else None
        m = re.search(r"cusky-(d\d+)", meta); r["build"] = m.group(1) if m else None
        r["source_dir"] = os.path.relpath(runs_dir, R)
    return r


def is_rerun(cfg, inst):
    return inst in FR20 or (inst == "diamond_patch" and cfg == "Direct-S6")


def main():
    insts = [ln.split("|")[1] for ln in open(os.path.join(HERE, "queue.txt")) if ln.strip()]
    assert len(insts) == 75 and len(set(insts)) == 75
    os.makedirs(OUT, exist_ok=True)
    H = {r["instance"]: r for r in csv.DictReader(open(os.path.join(AD.HIST, "analysis", "plato75_per_instance.csv")))}
    D4 = {(r["config"], r["instance"]): r for r in csv.DictReader(open(D4_CELLS))}
    CMP = {}
    if os.path.exists(os.path.join(NEW_RUNS, "compare_d4.tsv")):
        for r in csv.DictReader(open(os.path.join(NEW_RUNS, "compare_d4.tsv")), delimiter="\t"): CMP[(r["config"], r["instance"])] = r
    REGT, FIN = {}, {}
    if os.path.exists(os.path.join(REG, "verify.tsv")):
        for r in csv.DictReader(open(os.path.join(REG, "verify.tsv")), delimiter="\t"): REGT[(r["config"], r["instance"])] = r
    if os.path.exists(os.path.join(VER, "verify.tsv")):
        for r in csv.DictReader(open(os.path.join(VER, "verify.tsv")), delimiter="\t"): FIN[(r["config"], r["instance"])] = r
    VIEW = {"Direct-default": "A", "Direct-S4": "B", "Direct-S6": "C", "Direct-S8": "D"}
    runs, cells, problems = [], [], []
    for cfg, hcs, hcl, _ in CONFIGS:
        for inst in insts:
            rerun = is_rerun(cfg, inst)
            tdir = NEW_RUNS if rerun else D4_RUNS
            rr = [x for x in (parse(tdir, cfg, rep, inst) for rep in ("r1", "r2", "r3")) if x]
            for x in rr: x["cell_source"] = "rerun" if rerun else "reused"
            runs += rr
            if not rr: problems.append(f"{cfg} {inst}: no timed run in {os.path.relpath(tdir, R)}"); continue
            med = sorted(rr, key=lambda x: x["wall_s"] or 1e9)[len(rr) // 2] if len(rr) == 3 else rr[0]
            vdir = VER
            ver = parse(vdir, cfg, "verify", inst)
            chk = jload(os.path.join(CHK, cfg, inst + ".json")) or {}
            fin = FIN.get((cfg, inst))
            fin_ok = bool(fin and fin["log"].startswith("identical") and fin["X"] == fin["y"] == fin["Zr"] == "identical"
                          and (fin["Zn"] == "identical" or (rerun and fin["Zn"] == "new")))
            if not fin_ok: problems.append(f"{cfg} {inst}: final verification run not identical to its reference ({fin})")
            nz = chk.get("native_z") or {}; m = nz.get("metadata") or {}
            rc = nz.get("reduced_check") or {}; bc = nz.get("basis_check") or {}
            reg = REGT.get((cfg, inst)) if not rerun else None
            cmpd4 = CMP.get((cfg, inst)) if rerun else None
            reg_ok = None if rerun else bool(reg and reg["log"].startswith("identical") and reg["X"] == reg["y"] == reg["Zr"] == reg["Zn"] == "identical")
            if not rerun and not reg_ok: problems.append(f"{cfg} {inst}: regression run not identical to d4 ({reg})")
            d4 = D4.get((cfg, inst), {})
            ne = nz.get("dimacs_node3", nz.get("dimacs")) or [None] * 6; nb = nz.get("dimacs_brisk_norm") or [None] * 6
            re_ = chk.get("dimacs_node3", chk.get("dimacs")) or [None] * 6; rb = chk.get("dimacs_brisk_norm") or [None] * 6
            lc = m.get("lift_counts") or {}
            c = dict(config=cfg, instance=inst, cell_source="rerun" if rerun else "reused", fr_instance=inst in FR20,
                     timed_build=med.get("build"), timed_jobs=";".join(sorted({str(x.get("job")) for x in rr})), verify_build=(ver or {}).get("build"),
                     verify_job=(ver or {}).get("job"), verify_dir=(ver or {}).get("source_dir"),
                     regression_identical=reg_ok, regression_log=(reg or {}).get("log"),
                     final_reference=("d7 rerun" if rerun else "d4 campaign"), final_identical=fin_ok, final_vs_ref_log=(fin or {}).get("log"),
                     final_vs_ref_X=(fin or {}).get("X"), final_vs_ref_y=(fin or {}).get("y"), final_vs_ref_Zr=(fin or {}).get("Zr"), final_vs_ref_Zn=(fin or {}).get("Zn"),
                     rerun_vs_d4_r1_log=(cmpd4 or {}).get("r1_log"), rerun_vs_d4_verify_log=(cmpd4 or {}).get("verify_log"),
                     rerun_vs_d4_X=(cmpd4 or {}).get("X"), rerun_vs_d4_y=(cmpd4 or {}).get("y"), rerun_vs_d4_Zr=(cmpd4 or {}).get("Zr"),
                     runs=len(rr), wall_s=med["wall_s"], solver_time_s=med["solver_time_s"], exit=med["exit"], status=med["status"],
                     iterations=med["iterations"], engine=med["engine"], direct_ipm_audit=all(x["direct_ipm_audit"] for x in rr),
                     direct_stop=med["direct_stop"], forbidden=med["forbidden"], presolve=med["presolve"],
                     cpu_fallback=any(x["cpu_fallback"] for x in rr), time_limit_hit=med["time_limit_hit"],
                     gpumem_used_mib=med.get("gpumem_used_mib"), max_rss_kb=med["max_rss_kb"],
                     verify_log_equal=AD.same_log(os.path.join(tdir, cfg, "r1", inst + ".log"), os.path.join(vdir, cfg, "verify", inst + ".log")),
                     verify_wall_s=(ver or {}).get("wall_s"), verify_rss_kb=(ver or {}).get("max_rss_kb"), verify_gpumem_used_mib=(ver or {}).get("gpumem_used_mib"),
                     d4_wall_s=AD.num(d4.get("wall_s")), d4_iterations=AD.num(d4.get("iterations")), d4_status=d4.get("status"),
                     d4_native_valid=d4.get("native_valid"), d4_native_max_node3=AD.num(d4.get("native_max_node3")), d4_recon_max_node3=AD.num(d4.get("recon_max_node3")),
                     check_valid=chk.get("valid"), recon_max_node3=chk.get("max_abs_dimacs_node3", chk.get("max_abs_dimacs")), recon_max_sum=chk.get("max_abs_dimacs_brisk_norm"),
                     native_valid=nz.get("valid"), native_reason=nz.get("reason", ""), z_kind=m.get("z_kind"),
                     native_max_node3=nz.get("max_abs_dimacs_node3", nz.get("max_abs_dimacs")), native_max_sum=nz.get("max_abs_dimacs_brisk_norm"),
                     psd_pass=nz.get("psd_pass"), lmin_Zn=nz.get("lmin_Z"), eig_rounding_Zn=nz.get("eig_rounding_Z"), lmax_abs_Zn=nz.get("lmax_abs_Z"),
                     psd_margin_over_rounding=nz.get("psd_margin_over_rounding"), lmin_Zr=chk.get("lmin_Z"),
                     lmin_Z_reduced=rc.get("lmin_Z_reduced"), psd_pass_reduced=rc.get("psd_pass_reduced"),
                     comp_captured_reduced=rc.get("comp_captured_reduced"), comp_returned_original=nz.get("XZ"), XZ_abs_sum=nz.get("XZ_abs_sum"),
                     comp_rel_diff=(abs(nz["XZ"] - rc["comp_captured_reduced"]) / max(nz.get("XZ_abs_sum") or 0.0, 1e-300)
                                    if nz.get("valid") and rc.get("comp_captured_reduced") is not None else None),
                     x_native=m.get("x_native"), x_polished=m.get("x_polished"), x_z_same_iterate=m.get("x_z_same_iterate"),
                     native_source=(m.get("source") or {}).get("point"), native_iteration=(m.get("source") or {}).get("iteration"), native_maps=m.get("maps"),
                     lifted="PSD-preserving lift" in (m.get("maps") or ""), lift_factor=lc.get("factor"), lift_congruence=lc.get("congruence"),
                     lift_lp_selection=lc.get("lp_selection"), lift_removed=lc.get("removed"), lift_identity_blocks=lc.get("identity"),
                     lift_blocks=json.dumps([{k: b.get(k) for k in ("block", "type", "n_orig", "n_cur", "method", "max_abs_TtT_minus_I")} for b in m.get("lift_blocks", [])]) if m.get("lift_blocks") else "",
                     t_lift_s=m.get("t_lift_s"), t_lift_check_s=m.get("t_lift_check_s"), lift_identity_residual=m.get("lift_identity_residual"),
                     orientation_residual=m.get("orientation_residual"), trace_bound_multiplier=m.get("trace_bound_multiplier"),
                     postsolve_problem_is_file=m.get("postsolve_problem_is_file"), basis_check_applicable=bc.get("applicable"),
                     **{f"basis_{k}": v for k, v in (bc.get("worst") or {}).items()},
                     **{k: v for k, v in (bc.get("residual_split_lifted_blocks") or {}).items()},
                     Rd_fro=nz.get("Rd_fro"), Rd_over_1_plus_Cmax=nz.get("Rd_over_1_plus_Cmax"), Rd_rel_to_Zr_fro=nz.get("Rd_rel_to_Zr_fro"),
                     solver_dinf=(ver or {}).get("solver_dinf"), pobj=chk.get("CX"), dobj=chk.get("by"),
                     **{f"native_e{i + 1}": ne[i] for i in range(6)}, **{f"native_sum_e{i + 1}": nb[i] for i in range(6)},
                     **{f"recon_e{i + 1}": re_[i] for i in range(6)}, **{f"recon_sum_e{i + 1}": rb[i] for i in range(6)})
            for t in THR:   # the previous campaign's qualification of the same cell (its native Z: unavailable on the 20)
                c[f"d4_native_ok_{t:.0e}"] = d4.get(f"native_ok_{t:.0e}") == "True"; c[f"d4_recon_ok_{t:.0e}"] = d4.get(f"recon_ok_{t:.0e}") == "True"
            ended = bool(chk.get("valid")) and not c["time_limit_hit"] and not c["direct_stop"]
            for t in THR:
                c[f"native_ok_{t:.0e}"] = scoring.qualified(c["native_max_node3"] if c["native_valid"] else None, t, ended)
                c[f"recon_ok_{t:.0e}"] = scoring.qualified(c["recon_max_node3"], t, ended)
                c[f"native_sum_ok_{t:.0e}"] = scoring.qualified(c["native_max_sum"] if c["native_valid"] else None, t, ended)
                c[f"recon_sum_ok_{t:.0e}"] = scoring.qualified(c["recon_max_sum"], t, ended)
            h = H.get(inst); v = VIEW[cfg]
            for tag, sv in (("hist", "cusky"), ("lor", "culorads")):
                if h:
                    c[f"{tag}_time"] = AD.num(h[f"{v}_{sv}_time"]); c[f"{tag}_wall_s"] = AD.num(h[f"{v}_{sv}_raw_time"])
                    c[f"{tag}_flag"] = h[f"{v}_{sv}_flag"]; c[f"{tag}_max_node3"] = AD.num(h[f"{v}_{sv}_maxerr"]); c[f"{tag}_status"] = h[f"{v}_{sv}_status"]
                    c[f"{tag}_ok"] = h[f"{v}_{sv}_flag"] in (("", "a") if v == "A" else ("ok",))
            thr_c = {"Direct-default": 1e-8, "Direct-S4": 1e-4, "Direct-S6": 1e-6, "Direct-S8": 1e-8}[cfg]; tk = f"{thr_c:.0e}"
            if c[f"native_ok_{tk}"]: c["fail_reason"] = ""
            elif c["time_limit_hit"]: c["fail_reason"] = "time limit"
            elif c["direct_stop"]: c["fail_reason"] = "direct-only stop: " + c["direct_stop"]
            elif not c["check_valid"]: c["fail_reason"] = "no valid solution"
            elif not c["native_valid"]: c["fail_reason"] = "native Z unavailable" + (" (reconstructed passes)" if c[f"recon_ok_{tk}"] else "")
            elif c["native_e3"] is not None and c["native_max_node3"] is not None and c["native_e3"] >= c["native_max_node3"]:
                c["fail_reason"] = "dual equality residual (err3 of the native Z the largest; " + ("the reconstructed Z passes)" if c[f"recon_ok_{tk}"] else "the reconstructed Z fails too)")
            elif c["native_e6"] is not None and c["native_max_node3"] is not None and abs(c["native_e6"]) >= c["native_max_node3"] and c["x_polished"]:
                c["fail_reason"] = "complementarity of the polished X with the iterate's Z (err6 the largest" + ("; the reconstructed Z passes)" if c[f"recon_ok_{tk}"] else ")")
            elif c[f"native_sum_ok_{tk}"]: c["fail_reason"] = "stopping normalization (sum-normalized errors pass, node3 does not)"
            elif c["status"] and ("NUMERICAL" in c["status"] or "REDUCED" in c["status"]): c["fail_reason"] = "numerical: " + c["status"][:40]
            else: c["fail_reason"] = "accuracy (node3 and sum both above the threshold)"
            cells.append(c)
    assert len(cells) == len({(c["config"], c["instance"]) for c in cells}), "duplicate cells"
    keys = sorted({k for r in runs for k in r}); kc = []
    for c in cells:
        for k in c:
            if k not in kc: kc.append(k)
    with open(os.path.join(OUT, "lift_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in runs]
    with open(os.path.join(OUT, "lift_cells.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kc); w.writeheader(); [w.writerow(c) for c in cells]
    # ---- summaries
    q = lambda xs: dict(n=len(xs), min=min(xs), p25=statistics.quantiles(xs, n=4)[0] if len(xs) > 1 else xs[0], median=statistics.median(xs),
                        p75=statistics.quantiles(xs, n=4)[2] if len(xs) > 1 else xs[0], max=max(xs)) if xs else dict(n=0)
    summ, dist = {}, {}
    for cfg, hcs, hcl, thr in CONFIGS:
        cc = [c for c in cells if c["config"] == cfg]
        s = dict(n=len(cc), rerun=sum(c["cell_source"] == "rerun" for c in cc), reused=sum(c["cell_source"] == "reused" for c in cc),
                 regression_identical=sum(c["regression_identical"] is True for c in cc), audit_ok=sum(bool(c["direct_ipm_audit"]) for c in cc),
                 final_identical=sum(c["final_identical"] is True for c in cc),
                 final_Zn=dict(identical=sum(c["final_vs_ref_Zn"] == "identical" for c in cc), differ=sum(c["final_vs_ref_Zn"] == "differ" for c in cc),
                               new=sum(c["final_vs_ref_Zn"] == "new" for c in cc)),
                 stops=sum(bool(c["direct_stop"]) for c in cc), timeouts=sum(bool(c["time_limit_hit"]) for c in cc),
                 native_available=sum(bool(c["native_valid"]) for c in cc), native_available_fr20=sum(bool(c["native_valid"]) for c in cc if c["fr_instance"]),
                 psd_pass=sum(c["psd_pass"] is True for c in cc), psd_pass_fr20=sum(c["psd_pass"] is True for c in cc if c["fr_instance"]),
                 lifted=sum(bool(c["lifted"]) for c in cc), verify_equal=sum(c["verify_log_equal"] is True for c in cc),
                 cpu_fallback=sum(bool(c["cpu_fallback"]) for c in cc), x_polished=sum(c["x_polished"] is True for c in cc))
        for t in THR:
            for kind in ("native", "recon", "native_sum", "recon_sum"):
                s[f"solved_{kind}_{t:.0e}"] = sum(bool(c[f"{kind}_ok_{t:.0e}"]) for c in cc)
            s[f"solved_native_{t:.0e}_fr20"] = sum(bool(c[f"native_ok_{t:.0e}"]) for c in cc if c["fr_instance"])
            s[f"d4_solved_native_{t:.0e}"] = sum(bool(c[f"d4_native_ok_{t:.0e}"]) for c in cc)
            s[f"d4_solved_recon_{t:.0e}"] = sum(bool(c[f"d4_recon_ok_{t:.0e}"]) for c in cc)
            s[f"newly_qualified_native_{t:.0e}"] = sorted(c["instance"] for c in cc if c[f"native_ok_{t:.0e}"] and not c[f"d4_native_ok_{t:.0e}"])
            s[f"lost_native_{t:.0e}"] = sorted(c["instance"] for c in cc if c[f"d4_native_ok_{t:.0e}"] and not c[f"native_ok_{t:.0e}"])
            s[f"solved_recon_{t:.0e}_fr20"] = sum(bool(c[f"recon_ok_{t:.0e}"]) for c in cc if c["fr_instance"])
            s[f"hist_ok_{t:.0e}"] = sum(1 for c in cc if c.get("hist_max_node3") is not None and c.get("hist_flag") not in ("f", "m", "t") and c["hist_max_node3"] <= t)
            s[f"lor_ok_{t:.0e}"] = sum(1 for c in cc if c.get("lor_max_node3") is not None and c.get("lor_flag") not in ("f", "m", "t") and c["lor_max_node3"] <= t)
        both = [c for c in cc if c.get("hist_wall_s") is not None and c.get("lor_wall_s") is not None and c["wall_s"] is not None]
        if thr:
            tk = f"{thr:.0e}"
            s["sgm_native"] = scoring.sgm([scoring.qualified_time(c["wall_s"], c[f"native_ok_{tk}"]) for c in both])
            s["sgm_recon"] = scoring.sgm([scoring.qualified_time(c["wall_s"], c[f"recon_ok_{tk}"]) for c in both])
            s["sgm_hist"] = scoring.sgm([c["hist_time"] for c in both]); s["sgm_lor"] = scoring.sgm([c["lor_time"] for c in both])
            s["hist_solved"] = sum(bool(c["hist_ok"]) for c in both); s["lor_solved"] = sum(bool(c["lor_ok"]) for c in both); s["sgm_n"] = len(both)
        else:
            f_n = [scoring.plato_flag(c["native_max_node3"] if c["native_valid"] else None, failed=not c["check_valid"] or bool(c["direct_stop"]), timed_out=c["time_limit_hit"]) for c in both]
            f_r = [scoring.plato_flag(c["recon_max_node3"], failed=not c["check_valid"] or bool(c["direct_stop"]), timed_out=c["time_limit_hit"]) for c in both]
            s["sgm_native"] = scoring.sgm([scoring.plato_time(c["wall_s"], f) for c, f in zip(both, f_n)])
            s["sgm_recon"] = scoring.sgm([scoring.plato_time(c["wall_s"], f) for c, f in zip(both, f_r)])
            s["sgm_hist"] = scoring.sgm([c["hist_time"] for c in both]); s["sgm_lor"] = scoring.sgm([c["lor_time"] for c in both])
            s["flags_native"] = {k: f_n.count(k) for k in ("", "a", "f", "t")}; s["flags_recon"] = {k: f_r.count(k) for k in ("", "a", "f", "t")}
            s["flags_hist"] = {k: [c["hist_flag"] for c in both].count(k) for k in ("", "a", "f", "t")}
            s["flags_lor"] = {k: [c["lor_flag"] for c in both].count(k) for k in ("", "a", "f", "t")}; s["sgm_n"] = len(both)
        s["sgm_wall_unpenalized"] = scoring.sgm([c["wall_s"] for c in cc if c["wall_s"] is not None])
        rr_ = [c for c in cc if c["cell_source"] == "rerun" and c["wall_s"] and c["d4_wall_s"]]
        s["rerun_wall_ratio_new_over_d4_median"] = statistics.median([c["wall_s"] / c["d4_wall_s"] for c in rr_]) if rr_ else None
        s["rerun_iterations_equal_d4"] = sum(1 for c in rr_ if c["iterations"] == c["d4_iterations"])
        rc_ = [c for c in cc if c["cell_source"] == "rerun"]
        s["rerun_vs_d4_identical"] = dict(r1_log=sum(1 for c in rc_ if (c["rerun_vs_d4_r1_log"] or "").startswith("identical")),
                                          verify_log=sum(1 for c in rc_ if (c["rerun_vs_d4_verify_log"] or "").startswith("identical")),
                                          X=sum(1 for c in rc_ if c["rerun_vs_d4_X"] == "identical"), y=sum(1 for c in rc_ if c["rerun_vs_d4_y"] == "identical"),
                                          Zr=sum(1 for c in rc_ if c["rerun_vs_d4_Zr"] == "identical"), n=len(rc_))
        nodual = lambda c: "dual form" not in (c["native_maps"] or "")   # (the dual form: the original X is BRISK's reconstruction from y)
        same = [c for c in cc if c["native_valid"] and c["x_native"] and not c["x_polished"] and c["comp_rel_diff"] is not None and nodual(c)]
        pol = [c for c in cc if c["native_valid"] and c["x_polished"] and c["comp_rel_diff"] is not None and nodual(c)]
        dfc = [c for c in cc if c["native_valid"] and c["comp_rel_diff"] is not None and not nodual(c)]
        s["comp_rel_diff_dual_form_max"] = max([c["comp_rel_diff"] for c in dfc] or [None], key=lambda v: -1 if v is None else v); s["comp_dual_form_n"] = len(dfc)
        s["comp_rel_diff_same_iterate_max"] = max([c["comp_rel_diff"] for c in same] or [None], key=lambda v: -1 if v is None else v); s["comp_same_iterate_n"] = len(same)
        s["comp_rel_diff_polished_median"] = statistics.median([c["comp_rel_diff"] for c in pol]) if pol else None; s["comp_polished_n"] = len(pol)
        s["t_lift_total_s"] = sum(c["t_lift_s"] or 0 for c in cc); s["t_lift_max_s"] = max([c["t_lift_s"] or 0 for c in cc] or [0])
        s["t_lift_check_total_s"] = sum(c["t_lift_check_s"] or 0 for c in cc)
        summ[cfg] = s
        # distributions (log10 of |error|; zeros floored at 1e-300) over the cells with a valid native Z / a valid check
        dd = {}
        for lab, sel in (("all", cc), ("fr20", [c for c in cc if c["fr_instance"]]), ("other55", [c for c in cc if not c["fr_instance"]])):
            nv = [c for c in sel if c["native_valid"]]; rv = [c for c in sel if c["check_valid"]]
            lg = lambda v: math.log10(max(abs(v), 1e-300))
            dd[lab] = {**{f"native_e{i}": q([lg(c[f"native_e{i}"]) for c in nv if c[f"native_e{i}"] is not None]) for i in range(1, 7)},
                       **{f"recon_e{i}": q([lg(c[f"recon_e{i}"]) for c in rv if c[f"recon_e{i}"] is not None]) for i in range(1, 7)},
                       "native_max": q([lg(c["native_max_node3"]) for c in nv]), "recon_max": q([lg(c["recon_max_node3"]) for c in rv]),
                       "Rd_fro": q([lg(c["Rd_fro"]) for c in nv if c["Rd_fro"] is not None])}
        dist[cfg] = dd
    lifted = [c for c in cells if c["lifted"]]
    extra = dict(problems=problems, n_cells=len(cells), n_instances=len({c["instance"] for c in cells}),
                 fr20_native_available=sum(1 for c in cells if c["fr_instance"] and c["native_valid"]),
                 fr20_psd_pass=sum(1 for c in cells if c["fr_instance"] and c["psd_pass"] is True),
                 diamond_patch_S6=[{k: c[k] for k in ("native_valid", "native_source", "x_polished", "psd_pass", "native_max_node3", "recon_max_node3", "wall_s", "d4_wall_s", "iterations", "d4_iterations")}
                                   for c in cells if c["instance"] == "diamond_patch" and c["config"] == "Direct-S6"],
                 lift_identity_residual_max=max([c["lift_identity_residual"] for c in lifted if c["lift_identity_residual"] is not None] or [None], key=lambda v: -1 if v is None else v),
                 orientation_residual_max=max([c["orientation_residual"] for c in lifted if c["orientation_residual"] is not None] or [None], key=lambda v: -1 if v is None else v),
                 psd_fail_cells=[(c["config"], c["instance"], c["lmin_Zn"], c["eig_rounding_Zn"]) for c in cells if c["native_valid"] and c["psd_pass"] is not True],
                 native_unavailable=[(c["config"], c["instance"], c["native_reason"]) for c in cells if not c["native_valid"]],
                 fail_reasons={cfg: {k: sum(1 for c in cells if c["config"] == cfg and c["fail_reason"].split(":")[0] == k) for k in sorted({c["fail_reason"].split(":")[0] for c in cells if c["config"] == cfg and c["fail_reason"]})} for cfg, *_ in CONFIGS})
    json.dump(dict(cells_csv=os.path.relpath(os.path.join(OUT, "lift_cells.csv"), R), summary=summ, distributions_log10=dist, extra=extra,
                   checker_sha256=AD_sha(CHECKER)), open(os.path.join(OUT, "lift_summary.json"), "w"), indent=1, default=str)
    tables(cells)
    plots(cells)
    print(json.dumps(summ, indent=1, default=str)[:4000]); print(json.dumps(extra, indent=1, default=str)[:3000])


def AD_sha(p):
    import hashlib
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def tables(cells):
    fe = lambda x: f"{x:.1e}" if isinstance(x, (int, float)) and x is not None else "-"
    with open(os.path.join(OUT, "lift_tables.md"), "w") as f:
        f.write("# Per-cell table (300 cells)\n\n| config | instance | source | wall s | d4 wall s | iters | status | native Z | PSD | lmin Z | err3 native | max native node3 | max recon node3 | hist | cuLoRADS |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for c in cells:
            f.write(f"| {c['config']} | {c['instance']} | {c['cell_source']} | {c['wall_s']:.1f} | {fe(c['d4_wall_s'])} | {c['iterations']} | {(c['status'] or c['direct_stop'] or '-')[:30]} | "
                    f"{('lifted' if c['lifted'] else 'yes') if c['native_valid'] else 'no'} | {c['psd_pass']} | {fe(c['lmin_Zn'])} | {fe(c['native_e3'])} | "
                    f"{fe(c['native_max_node3'])} | {fe(c['recon_max_node3'])} | {fe(c.get('hist_max_node3'))} | {fe(c.get('lor_max_node3'))} |\n")
        f.write("\n# The 20 facial-reduction instances (and diamond_patch at Direct-S6)\n\n| config | instance | lifted blocks (order -> reduced order, method) | lmin Z (rounding) | lmin Z~ | Rd on face | Rd off face | err3 | err6 native | <X,Z> returned | <X~,Z~> captured | X polished | t_lift s |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for c in cells:
            if not (c["fr_instance"] or (c["instance"] == "diamond_patch" and c["config"] == "Direct-S6")): continue
            lb = json.loads(c["lift_blocks"]) if c["lift_blocks"] else []
            desc = "; ".join(f"{b['block']}: {b['n_orig']}->{b['n_cur']} {b['method'].split(' ')[0]}" for b in lb[:4]) + (f" (+{len(lb) - 4})" if len(lb) > 4 else "")
            f.write(f"| {c['config']} | {c['instance']} | {desc or ('dual form' if 'dual form' in (c['native_maps'] or '') else '-')} | {fe(c['lmin_Zn'])} ({fe(c['eig_rounding_Zn'])}) | {fe(c['lmin_Z_reduced'])} | "
                    f"{fe(c.get('Rd_on_face_fro'))} | {fe(c.get('Rd_off_face_fro'))} | {fe(c['native_e3'])} | {fe(c['native_e6'])} | {fe(c['comp_returned_original'])} | {fe(c['comp_captured_reduced'])} | {c['x_polished']} | {fe(c['t_lift_s'])} |\n")


def plots(cells):
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    except Exception as ex:
        print("plots skipped:", ex); return
    col = {True: "#b0402a", False: "#2a6db0"}
    fig, ax = plt.subplots(1, 4, figsize=(18, 4.4))
    for a, (cfg, *_r) in zip(ax, CONFIGS):
        for fr in (False, True):
            cc = [c for c in cells if c["config"] == cfg and c["native_valid"] and c["recon_max_node3"] and c["fr_instance"] == fr]
            a.loglog([max(c["recon_max_node3"], 1e-16) for c in cc], [max(c["native_max_node3"], 1e-16) for c in cc], "o", ms=4, color=col[fr],
                     label="20 facial-reduction (PSD-lifted Z)" if fr else "55 others (native Z)")
        lo, hi = 1e-13, 1e13; a.plot([lo, hi], [lo, hi], "k:", lw=0.8); a.set_xlim(1e-13, 1e1); a.set_ylim(lo, hi)
        a.set_title(cfg); a.set_xlabel("max |node3|, Z := C - A*(y)"); a.set_ylabel("max |node3|, native / PSD-lifted Z")
    ax[0].legend(fontsize=7, loc="upper left"); fig.tight_layout(); fig.savefig(os.path.join(OUT, "native_vs_reconstructed.png"), dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    cc = [c for c in cells if c["native_valid"]]
    neg = sorted([c for c in cc if (c["lmin_Zn"] or 0) < 0 and c["eig_rounding_Zn"]], key=lambda c: -c["lmin_Zn"] / c["eig_rounding_Zn"])
    for fr in (True, False):
        xs = [(i, -c["lmin_Zn"] / c["eig_rounding_Zn"]) for i, c in enumerate(neg) if c["fr_instance"] == fr]
        if xs: ax[0].semilogy([a for a, _ in xs], [v for _, v in xs], "o", ms=4, color=col[fr], label="20 facial-reduction (lifted)" if fr else "55 others (native)")
    ax[0].axhline(10, color="k", ls=":", lw=0.8); ax[0].text(0, 12, "PSD test limit: 10 x rounding bound", fontsize=8)
    ax[0].set_ylim(1e-8, 1e2); ax[0].set_ylabel("-lambda_min(Z) / rounding bound"); ax[0].set_xlabel("cells with lambda_min(Z) < 0, sorted")
    ax[0].set_title(f"PSD check: {len(neg)} of {len(cc)} cells have lambda_min < 0\n(the other {len(cc) - len(neg)} have lambda_min >= 0)", fontsize=10)
    ax[0].legend(fontsize=7, loc="lower left")
    fr = [c for c in cells if c["fr_instance"] and c.get("Rd_on_face_fro") is not None]
    ax[1].loglog([max(c["Rd_on_face_fro"], 1e-16) for c in fr], [max(c["Rd_off_face_fro"], 1e-16) for c in fr], "o", ms=4, color=col[True])
    ax[1].set_xlabel("||Rd|| on the face (reduced problem's own)"); ax[1].set_ylabel("||Rd|| off the face"); ax[1].set_title("dual residual of the lifted Z (basis-checked cells)")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "psd_and_residual_split.png"), dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 1, figsize=(6, 4.4))
    rr = [c for c in cells if c["cell_source"] == "rerun" and c["d4_wall_s"]]
    ax.loglog([c["d4_wall_s"] for c in rr], [c["wall_s"] for c in rr], "o", ms=4, color=col[True]); ax.plot([0.1, 1e4], [0.1, 1e4], "k:", lw=0.8)
    ax.set_xlim(0.1, 1e3); ax.set_ylim(0.1, 1e3); ax.set_xlabel("d4 campaign wall s (timed, median)"); ax.set_ylabel("rerun wall s (timed, median)"); ax.set_title("the 81 rerun cells")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "rerun_time_vs_d4.png"), dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
