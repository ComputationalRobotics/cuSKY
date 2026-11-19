#!/usr/bin/env python3
"""The numbers the text of docs/RESULTS_PLATO75_DIRECT_IPM_PSD_LIFTED_Z.md cites, computed from the merged analysis
(analysis/lift_cells.csv, lift_summary.json) and the jobs' records, so that the text can be checked against them.
Writes <analysis>/report_facts.json and prints it.
usage: report_facts_lift.py [analysis dir]"""
import csv, glob, json, math, os, re, statistics, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
L = os.path.join(R, "results/plato75_direct_ipm_psd_lifted")
A = sys.argv[1] if len(sys.argv) > 1 else os.path.join(L, "analysis")
CF = ["Direct-default", "Direct-S4", "Direct-S6", "Direct-S8"]


def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def b(x): return x == "True"


def rng(xs):
    xs = [x for x in xs if x is not None]
    return dict(n=len(xs), min=min(xs), median=statistics.median(xs), max=max(xs)) if xs else dict(n=0)


def main():
    cells = list(csv.DictReader(open(os.path.join(A, "lift_cells.csv"))))
    S = json.load(open(os.path.join(A, "lift_summary.json")))
    F = {}
    fr = [c for c in cells if b(c["fr_instance"])]
    lifted = [c for c in cells if b(c["lifted"])]
    F["cells"] = len(cells); F["unique"] = len({(c["config"], c["instance"]) for c in cells})
    F["native_available"] = {cf: sum(b(c["native_valid"]) for c in cells if c["config"] == cf) for cf in CF}
    F["psd_pass"] = {cf: sum(c["psd_pass"] == "True" for c in cells if c["config"] == cf) for cf in CF}
    F["fr20_available"] = sum(b(c["native_valid"]) for c in fr); F["fr20_psd"] = sum(c["psd_pass"] == "True" for c in fr)
    F["lifted_cells"] = len(lifted)
    F["lift_methods_cells"] = dict(factor=sum(int(num(c["lift_factor"]) or 0) > 0 for c in lifted), congruence=sum(int(num(c["lift_congruence"]) or 0) > 0 for c in lifted),
                                   lp_only=sum((int(num(c["lift_factor"]) or 0) + int(num(c["lift_congruence"]) or 0)) == 0 for c in lifted))
    F["lift_blocks_total"] = dict(factor=sum(int(num(c["lift_factor"]) or 0) for c in lifted), congruence=sum(int(num(c["lift_congruence"]) or 0) for c in lifted),
                                  lp_selection=sum(int(num(c["lift_lp_selection"]) or 0) for c in lifted), removed=sum(int(num(c["lift_removed"]) or 0) for c in lifted))
    F["dual_form_cells"] = sum(1 for c in fr if "dual form" in (c["native_maps"] or ""))
    F["second_point_cells"] = [(c["config"], c["instance"], c["native_source"]) for c in cells if "second point" in (c["native_source"] or "")]
    F["fr_by_instance_kind"] = {}
    for inst in sorted({c["instance"] for c in fr}):
        cc = [c for c in fr if c["instance"] == inst]
        F["fr_by_instance_kind"][inst] = dict(lifted=sum(b(c["lifted"]) for c in cc), dual="dual form" in (cc[0]["native_maps"] or ""),
                                              factor=max(int(num(c["lift_factor"]) or 0) for c in cc), lp=max(int(num(c["lift_lp_selection"]) or 0) for c in cc),
                                              removed=max(int(num(c["lift_removed"]) or 0) for c in cc),
                                              err3=rng([num(c["native_e3"]) for c in cc]), max_node3=rng([num(c["native_max_node3"]) for c in cc]),
                                              recon_max=rng([num(c["recon_max_node3"]) for c in cc]), x_polished=sum(c["x_polished"] == "True" for c in cc),
                                              Rd_fro=rng([num(c["Rd_fro"]) for c in cc]))
    v = [c for c in cells if b(c["native_valid"])]
    ratio = [(-num(c["lmin_Zn"]) / num(c["eig_rounding_Zn"]) if num(c["eig_rounding_Zn"]) else (0.0 if num(c["lmin_Zn"]) >= 0 else math.inf)) for c in v]
    F["psd_worst_ratio_over_rounding"] = max(ratio) if ratio else None
    F["lmin_negative_cells"] = sum(1 for c in v if num(c["lmin_Zn"]) < 0)
    F["lmin_negative_fr"] = sum(1 for c in v if num(c["lmin_Zn"]) < 0 and b(c["fr_instance"]))
    F["lmin_Zn_fr_range"] = rng([num(c["lmin_Zn"]) for c in fr if b(c["native_valid"])])
    F["lmin_Z_reduced_fr_range"] = rng([num(c["lmin_Z_reduced"]) for c in fr])
    F["lmin_Z_reduced_all"] = rng([num(c["lmin_Z_reduced"]) for c in cells]); F["psd_pass_reduced_all"] = sum(c["psd_pass_reduced"] == "True" for c in cells)
    F["lmin_Z_reduced_negative_fr"] = [(c["config"], c["instance"], num(c["lmin_Z_reduced"])) for c in fr if (num(c["lmin_Z_reduced"]) or 0) < 0]
    F["selfcheck_max"] = dict(lift_identity=max([num(c["lift_identity_residual"]) for c in lifted if num(c["lift_identity_residual"]) is not None] or [None]),
                              orientation=max([num(c["orientation_residual"]) for c in lifted if num(c["orientation_residual"]) is not None] or [None]))
    bcc = [c for c in cells if c["basis_check_applicable"] == "True"]
    F["basis_checked_cells"] = len(bcc); F["basis_checked_instances"] = sorted({c["instance"] for c in bcc})
    for k in ("lift_identity", "formula", "off_face", "orientation", "identity_blocks", "lp_selection"):
        xs = [num(c.get(f"basis_{k}")) for c in bcc if num(c.get(f"basis_{k}")) is not None]
        F[f"basis_{k}_max"] = max(xs) if xs else None
    up = [c for c in bcc if c["x_polished"] != "True"]
    F["basis_orientation_unpolished_max"] = max([num(c["basis_orientation"]) for c in up] or [None])
    F["Rd_on_face"] = rng([num(c.get("Rd_on_face_fro")) for c in bcc]); F["Rd_off_face"] = rng([num(c.get("Rd_off_face_fro")) for c in bcc])
    F["err3_fr"] = rng([num(c["native_e3"]) for c in fr]); F["err3_other55"] = rng([num(c["native_e3"]) for c in cells if not b(c["fr_instance"]) and b(c["native_valid"])])
    same = [c for c in v if c["x_native"] == "True" and c["x_polished"] != "True" and num(c["comp_rel_diff"]) is not None and "dual form" not in (c["native_maps"] or "")]
    pol = [c for c in v if c["x_polished"] == "True" and num(c["comp_rel_diff"]) is not None and "dual form" not in (c["native_maps"] or "")]
    F["comp_same_iterate"] = dict(n=len(same), max_rel=max([num(c["comp_rel_diff"]) for c in same] or [None]))
    F["comp_polished"] = dict(n=len(pol), median_rel=statistics.median([num(c["comp_rel_diff"]) for c in pol]) if pol else None, max_rel=max([num(c["comp_rel_diff"]) for c in pol] or [None]))
    F["x_polished_cells"] = {cf: sum(c["x_polished"] == "True" for c in cells if c["config"] == cf) for cf in CF}
    F["summary"] = {cf: {k: S["summary"][cf][k] for k in S["summary"][cf] if not k.startswith(("newly", "lost"))} for cf in CF}
    F["newly"] = {cf: {k: S["summary"][cf][k] for k in S["summary"][cf] if k.startswith(("newly", "lost"))} for cf in CF}
    F["fail_reasons"] = S["extra"]["fail_reasons"]; F["problems"] = S["extra"]["problems"]
    rr = [c for c in cells if c["cell_source"] == "rerun"]
    F["rerun"] = dict(n=len(rr), wall_ratio=rng([num(c["wall_s"]) / num(c["d4_wall_s"]) for c in rr if num(c["d4_wall_s"])]),
                      iterations_equal=sum(1 for c in rr if c["iterations"] == (c["d4_iterations"] or "").split(".")[0]),
                      t_lift=rng([num(c["t_lift_s"]) for c in rr if num(c["t_lift_s"]) is not None]), t_lift_check=rng([num(c["t_lift_check_s"]) for c in rr if num(c["t_lift_check_s"]) is not None]),
                      t_lift_top=sorted([(num(c["t_lift_s"]), c["config"], c["instance"]) for c in rr if num(c["t_lift_s"]) is not None], reverse=True)[:6],
                      gpumem_max_mib=max([num(c["gpumem_used_mib"]) or 0 for c in rr]), rss_max_gb=max([(num(c["max_rss_kb"]) or 0) / 1e6 for c in rr]),
                      verify_wall=rng([num(c["verify_wall_s"]) for c in rr]), verify_rss_max_gb=max([(num(c["verify_rss_kb"]) or 0) / 1e6 for c in rr]),
                      verify_gpumem_max_mib=max([num(c["verify_gpumem_used_mib"]) or 0 for c in rr]))
    F["all_cells_gpumem_max_mib"] = max([num(c["gpumem_used_mib"]) or 0 for c in cells]); F["all_cells_rss_max_gb"] = max([(num(c["max_rss_kb"]) or 0) / 1e6 for c in cells])
    # H200 runs and GPU-hours: the jobs of this experiment
    jobs = dict(pilot=["61921099"], regression_d7=["61921101", "61921103", "61921128"], rerun_d7=["61931175", "61931178", "61931184", "61931188"],
                final_d8=["61947357", "61947359", "61947360", "61947361", "61947362", "61947363"])
    F["jobs"] = jobs
    runs = {}
    runs["pilot_verify"] = sum(1 for _ in open(os.path.join(L, "pilot/verify.tsv"))) - 1
    runs["regression_d7_verify"] = sum(1 for _ in open(os.path.join(L, "regression55/verify.tsv"))) - 1
    rt = list(csv.DictReader(open(os.path.join(L, "runs/runs.tsv")), delimiter="\t"))
    runs["rerun_timed"] = len(rt); runs["rerun_verify"] = len(glob.glob(os.path.join(L, "runs/*/verify/*.meta")))
    runs["final_d8_verify"] = sum(1 for _ in open(os.path.join(L, "verify_final/verify.tsv"))) - 1
    runs["total_result_runs"] = sum(runs.values())
    runs["warmups"] = sum(len(v_) for v_ in jobs.values())
    F["h200_runs"] = runs
    el = {}
    for k, js in jobs.items():
        out = subprocess.run(["sacct", "-n", "-X", "-j", ",".join(js), "-o", "JobID,ElapsedRaw,State,NodeList"], capture_output=True, text=True).stdout
        el[k] = dict(gpu_h=sum(int(x.split()[1]) for x in out.strip().splitlines() if len(x.split()) > 1 and x.split()[1].isdigit()) / 3600.0,
                     states=sorted({x.split()[2] for x in out.strip().splitlines() if len(x.split()) > 2}))
    F["gpu_hours"] = el; F["gpu_hours_total"] = sum(v_["gpu_h"] for v_ in el.values())
    F["run_wall_sums_s"] = dict(rerun_timed=sum(num(r["wall_s"]) or 0 for r in rt))
    for k, p in (("pilot", "pilot/verify.tsv"), ("regression_d7", "regression55/verify.tsv"), ("final_d8", "verify_final/verify.tsv")):
        F["run_wall_sums_s"][k] = sum(num(r["wall_s"]) or 0 for r in csv.DictReader(open(os.path.join(L, p)), delimiter="\t"))
    json.dump(F, open(os.path.join(A, "report_facts.json"), "w"), indent=1, default=str)
    print(json.dumps(F, indent=1, default=str))


if __name__ == "__main__":
    main()
