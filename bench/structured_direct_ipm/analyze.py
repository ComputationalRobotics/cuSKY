#!/usr/bin/env python3
"""Analysis of the structured Direct-IPM A/B campaign (2026-11-23): runs.csv, checks.csv, summary.csv, summary.json.

Inputs (defaults; SDIPM_* override, SDIPM_QUEUES="set=file,..."): the queues bench/structured_direct_ipm/queue_{plato,traj}.txt (the planned cells:
every (instance, tolerance) with both arms), the runs results/structured_direct_ipm/runs/<cfg>/[r2|r3/]<name>.{log,meta,
time_v} and the checks results/structured_direct_ipm/checks/<cfg>/<name>.json (tools/dimacs_check.py, Z := C - A*(y)).

Rules (bench/plato75/scoring.py, the PLATO75 campaigns' rules, unchanged):
  * a cell (instance, tolerance, arm) is the verification run r1 (it wrote X, y) and, when r1 took < 60 s, r2 and r3;
    its time is the median wall time of its runs (also the solver's own reported time, separately);
  * ended normally: the run finished within the limit with BRISK exit 0, 10, 13, 14 or 15 (cuSKY's statuses with an
    answer); direct-only failures (exit 17), crashes and time-outs did not;
  * qualified at t (S4: 1e-4, S6: 1e-6, S8: 1e-8): ended normally and the independently recomputed max |DIMACS| <= t,
    separately for node3 (official: 1 + max|b|, 1 + max|C|) and BRISK's sum normalization (1 + sum|b|, 1 + sum|C|);
  * SGM10: shift 10 s; an unqualified attempted cell counts 10,800 s (PLATO's penalty); a cell not attempted (not in the
    runs) is reported as missing, never as a failure; the common-feasible subset: cells qualified in both arms.
usage: analyze.py   (writes into results/structured_direct_ipm/)"""
import csv, glob, json, math, os, re, statistics, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(R, "bench/plato75"))
import scoring as S  # noqa: E402

B = os.path.join(R, "bench/structured_direct_ipm")
OUT = os.environ.get("SDIPM_OUT", os.path.join(R, "results/structured_direct_ipm"))
RUNS = os.environ.get("SDIPM_RUNS", os.path.join(OUT, "runs"))
CHECKS = os.environ.get("SDIPM_CHECKS", os.path.join(OUT, "checks"))
QUEUES = [("plato", os.path.join(B, "queue_plato.txt")), ("traj", os.path.join(B, "queue_traj.txt"))]
if os.environ.get("SDIPM_QUEUES"):          # other campaigns with the same runner: "set=queue[,set=queue...]"
    QUEUES = [tuple(x.split("=", 1)) for x in os.environ["SDIPM_QUEUES"].split(",")]
TOL = {"S4": 1e-4, "S6": 1e-6, "S8": 1e-8}
WALL_LIMIT = 4500.0


def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def parse_meta(p):
    d = {}
    if not os.path.exists(p): return d
    for ln in open(p, errors="replace"):
        t = ln.split()
        if not t: continue
        if t[0] == "node": d.update(node=t[1], job=t[3], gpu=t[5] if len(t) > 5 else "")
        if t[0] == "start":
            kv = dict(zip(t[0::2], t[1::2]))
            d.update(wall_s=fnum(kv.get("wall")), exit=int(kv["exit"]) if kv.get("exit", "").lstrip("-").isdigit() else None,
                     gpumem_peak_mib=fnum(kv.get("gpumem_peak_mib")), gpumem_base_mib=fnum(kv.get("gpumem_base_mib")))
    return d


def parse_timev(p):
    if not os.path.exists(p): return {}
    for ln in open(p, errors="replace"):
        if "Maximum resident set size" in ln: return dict(peak_rss_gb=int(ln.split(":")[1]) / 1e6)
    return {}


RX = {
    "status": re.compile(r"^\s*Status:\s+(.*?)\s*(?:\(DIMACS error ([0-9.eE+-]+)\))?\s*$"),
    "time": re.compile(r"^\s*Time:\s+([0-9.]+) s"),
    "iters": re.compile(r"^\s*Solve:\s+.*?(\d+) iterations"),
    "brk": re.compile(r"^time: total ([0-9.]+)s.*\| schur ([0-9.]+)\s+chol/solve ([0-9.]+)\s+dense ([0-9.]+)\s+step ([0-9.]+)\s+postsolve ([0-9.]+)\s+setup ([0-9.]+)\s+other ([0-9.]+)"),
    "prof": re.compile(r"^cuSKY profile: (schol_factor|schur_factor|schur_solve|hsd_run)\s+(\d+) calls\s+([0-9.]+) s"),
    "struct": re.compile(r"^cuSKY structure: (chain found|[^;]+); m (\d+), (\d+) hyperedges, (\d+) components, (\d+) chains \(up to (\d+) levels\), border (\d+).*?(\d+) interiors \((\d+) constraints, largest (\d+)\), (\d+) interfaces \((\d+) constraints, widest (\d+)\), reduced dimension (\d+)"),
    "order": re.compile(r"^cuSKY structure: order (structured|BRISK's): structured ([0-9.eE+inf-]+) flops.*?BRISK's ([0-9.eE+inf-]+) flops.*?the same permutation (yes|no|n/a)"),
    "gpu": re.compile(r"^cuSKY sparse GPU: (\d+) factorizations on the GPU \(([0-9.eE+-]+) flops\), (\d+) not positive definite.*?upload ([0-9.]+) s, kernels ([0-9.]+) s, download ([0-9.]+) s; (\d+) solves \((\d+) right-hand sides\) ([0-9.]+) s"),
    "gpuplan": re.compile(r"^cuSKY sparse GPU: last plan m (\d+), (\d+) supernodes, (\d+) levels.*?panels ([0-9.]+) GB, update arena ([0-9.]+) GB.*?device peak ([0-9.]+) GB"),
    "fallback": re.compile(r"^cuSKY sparse GPU: CPU factorization \((.*)\): (\d+)"),
    "note": re.compile(r"^cuSKY sparse GPU: (re-checks of a solve on a CPU factor|re-checks: CPU factor 10x better|GPU factorization switched off by the re-checks|GPU factorization wall s|CPU factorizations of the other sparse factors) ([0-9.eE+-]+)"),
    "schur": re.compile(r"^Schur pattern: sparse Cholesky.*?, (\d+) nonzeros in L, ([0-9.eE+-]+) flops"),
}


def parse_log(p):
    d = dict(log_found=os.path.exists(p))
    if not d["log_found"]: return d
    d["direct_only_failure"] = False; d["time_limit"] = False
    for ln in open(p, errors="replace"):
        if "DIRECT-ONLY FAILURE" in ln: d["direct_only_failure"] = True
        if re.search(r"time limit", ln, re.I) and ("Status" in ln or "status" in ln): d["time_limit"] = True
        m = RX["status"].match(ln)
        if m and "status" not in d: d["status"] = m.group(1); d["brisk_dimacs"] = fnum(m.group(2))
        m = RX["time"].match(ln)
        if m: d["solver_time_s"] = float(m.group(1))
        m = RX["iters"].match(ln)
        if m: d["iterations"] = int(m.group(1))
        m = RX["brk"].match(ln)
        if m:
            for k, v in zip(("t_total", "t_schur_assembly", "t_chol_solve", "t_dense", "t_step", "t_postsolve", "t_setup", "t_other"), m.groups()): d[k] = float(v)
        m = RX["prof"].match(ln)
        if m: d[f"prof_{m.group(1)}_calls"] = int(m.group(2)); d[f"prof_{m.group(1)}_s"] = float(m.group(3))
        m = RX["struct"].match(ln)
        if m:
            g = m.groups()
            d.update(struct_result=g[0], struct_found=g[0] == "chain found", struct_m=int(g[1]), struct_chains=int(g[4]), struct_levels=int(g[5]),
                     struct_border=int(g[6]), struct_interiors=int(g[7]), struct_interior_max=int(g[9]), struct_interfaces=int(g[10]),
                     struct_interface_max=int(g[12]), struct_reduced_dim=int(g[13]))
        elif ln.startswith("cuSKY structure: ") and "order" not in ln and "struct_result" not in d:
            d["struct_result"] = ln.split(";")[0][len("cuSKY structure: "):].strip(); d["struct_found"] = False
        m = RX["order"].match(ln)
        if m: d.update(order_taken=m.group(1) == "structured", order_flops_structured=fnum(m.group(2)), order_flops_brisk=fnum(m.group(3)), order_same_perm=m.group(4))
        m = RX["gpu"].match(ln)
        if m:
            g = m.groups()
            d.update(gpu_factorizations=int(g[0]), gpu_flops=float(g[1]), gpu_not_pd=int(g[2]), gpu_upload_s=float(g[3]), gpu_kernels_s=float(g[4]),
                     gpu_download_s=float(g[5]), gpu_solves=int(g[6]), gpu_solve_s=float(g[8]))
        m = RX["gpuplan"].match(ln)
        if m: d.update(gpu_plan_supernodes=int(m.group(2)), gpu_plan_levels=int(m.group(3)), gpu_panels_gb=float(m.group(4)), gpu_update_gb=float(m.group(5)), gpu_device_peak_gb=float(m.group(6)))
        m = RX["fallback"].match(ln)
        if m: d["gpu_fallbacks"] = d.get("gpu_fallbacks", "") + f"{m.group(1)}:{m.group(2)};"
        m = RX["note"].match(ln)
        if m: d["note_" + re.sub(r"[^a-z0-9]+", "_", m.group(1).lower()).strip("_")] = float(m.group(2))
        m = RX["schur"].match(ln)
        if m and "schur_L_nnz" not in d: d.update(schur_route="sparse", schur_L_nnz=int(m.group(1)), schur_flops=float(m.group(2)))
    return d


def planned():
    cells = []
    for setname, q in QUEUES:
        if not os.path.exists(q): continue
        for ln in open(q):
            ln = ln.strip()
            if not ln or ln.startswith("#"): continue
            cns, name, inp = ln.split("|")
            for cn in cns.split(","): cells.append(dict(set=setname, cfg=cn, arm=cn[0], tol=cn.split("_")[1], name=name, input=inp))
    return cells


def ended_normally(r):
    if r.get("exit") is None or r.get("wall_s") is None: return False
    if r.get("time_limit") or r["wall_s"] >= WALL_LIMIT - 1: return False
    return r["exit"] in (0, 10, 13, 14, 15)


def main():
    cells = planned()
    runs, checks = [], []
    for c in cells:
        for rep in ("r1", "r2", "r3"):
            base = os.path.join(RUNS, c["cfg"]) if rep == "r1" else os.path.join(RUNS, c["cfg"], rep)
            meta = os.path.join(base, c["name"] + ".meta")
            if rep != "r1" and not os.path.exists(meta): continue
            r = dict(c, repeat=rep, state="planned")
            if os.path.exists(os.path.join(base, c["name"] + ".log")): r["state"] = "attempted"
            if os.path.exists(meta):
                r["state"] = "completed"; r.update(parse_meta(meta)); r.update(parse_timev(os.path.join(base, c["name"] + ".time_v")))
                r.update(parse_log(os.path.join(base, c["name"] + ".log")))
                r["ended_normally"] = ended_normally(r)
            runs.append(r)
        j = os.path.join(CHECKS, c["cfg"], c["name"] + ".json")
        ck = dict(c, check_found=os.path.exists(j))
        if ck["check_found"]:
            d = json.load(open(j))
            ck["valid"] = bool(d.get("valid"))
            if ck["valid"]:
                for k in range(6): ck[f"err{k+1}_node3"] = d.get("dimacs_node3", d["dimacs"])[k]; ck[f"err{k+1}_sum"] = d["dimacs_brisk_norm"][k]
                ck.update(max_node3=d.get("max_abs_dimacs_node3", d["max_abs_dimacs"]), max_sum=d["max_abs_dimacs_brisk_norm"], CX=d["CX"], by=d["by"],
                          checker_revision=d.get("checker_revision", ""), free_n=(d.get("free") or {}).get("n", 0),
                          seconds_check=d.get("seconds_total"))
            else: ck["reason"] = d.get("reason", "")
        checks.append(ck)
    sha = ""
    p = os.path.join(CHECKS, "CHECKER_SHA256.txt")
    if os.path.exists(p): sha = open(p).read().split()[0]
    for ck in checks: ck["checker_sha256"] = sha
    # cells: time = median wall of the runs; qualification from r1's check (the verification run) and r1's ending
    byrun = {}
    for r in runs: byrun.setdefault((r["cfg"], r["name"]), []).append(r)
    bychk = {(c["cfg"], c["name"]): c for c in checks}
    cellrows = []
    for c in cells:
        rs = [r for r in byrun.get((c["cfg"], c["name"]), []) if r["state"] == "completed"]
        r1 = next((r for r in rs if r["repeat"] == "r1"), None)
        ck = bychk.get((c["cfg"], c["name"]), {})
        row = dict(c, attempted=r1 is not None)
        if r1:
            walls = [r["wall_s"] for r in rs if r.get("wall_s") is not None]
            row.update(time_s=statistics.median(walls) if walls else None, nrep=len(walls), solver_time_s=r1.get("solver_time_s"),
                       ended_normally=r1["ended_normally"], exit=r1.get("exit"), status=r1.get("status"), direct_only_failure=r1.get("direct_only_failure"),
                       iterations=r1.get("iterations"), peak_rss_gb=r1.get("peak_rss_gb"), gpumem_peak_mib=r1.get("gpumem_peak_mib"),
                       struct_found=r1.get("struct_found"), order_taken=r1.get("order_taken"), gpu_factorizations=r1.get("gpu_factorizations", 0),
                       t_schur_assembly=r1.get("t_schur_assembly"), t_chol_solve=r1.get("t_chol_solve"), prof_schur_factor_s=r1.get("prof_schur_factor_s"),
                       prof_schur_solve_s=r1.get("prof_schur_solve_s"), prof_schol_factor_s=r1.get("prof_schol_factor_s"))
            for norm in ("node3", "sum"):
                mx = ck.get(f"max_{norm}") if ck.get("valid") else None
                row[f"max_{norm}"] = mx
                row[f"qualified_{norm}"] = S.qualified(mx, TOL[c["tol"]], r1["ended_normally"])
        cellrows.append(row)
    # summary per (set, tol, arm)
    summ = []
    def sgm_of(rows, norm):
        ts = [S.qualified_time(r["time_s"], r[f"qualified_{norm}"]) for r in rows if r["attempted"] and r.get("time_s") is not None]
        return S.sgm(ts) if ts else None
    for setname in ("plato", "traj"):
        for tol in ("S4", "S6", "S8"):
            for arm in ("A", "B"):
                rows = [r for r in cellrows if r["set"] == setname and r["tol"] == tol and r["arm"] == arm]
                if not rows: continue
                att = [r for r in rows if r["attempted"]]
                other = {(r["name"]): r for r in cellrows if r["set"] == setname and r["tol"] == tol and r["arm"] != arm}
                s = dict(set=setname, tol=tol, arm=arm, planned=len(rows), attempted=len(att), missing=len(rows) - len(att),
                         ended_normally=sum(1 for r in att if r["ended_normally"]), direct_only_failures=sum(1 for r in att if r.get("direct_only_failure")),
                         timeouts=sum(1 for r in att if not r["ended_normally"] and (r.get("time_s") or 0) >= WALL_LIMIT - 1),
                         median_time_s=statistics.median([r["time_s"] for r in att if r.get("time_s") is not None]) if att else None,
                         median_peak_rss_gb=statistics.median([r["peak_rss_gb"] for r in att if r.get("peak_rss_gb")]) if any(r.get("peak_rss_gb") for r in att) else None,
                         max_gpumem_peak_mib=max([r.get("gpumem_peak_mib") or 0 for r in att], default=None),
                         chain_found=sum(1 for r in att if r.get("struct_found")), order_taken=sum(1 for r in att if r.get("order_taken")),
                         gpu_factorized=sum(1 for r in att if (r.get("gpu_factorizations") or 0) > 0))
                for norm in ("node3", "sum"):
                    s[f"qualified_{norm}"] = sum(1 for r in att if r[f"qualified_{norm}"])
                    s[f"sgm10_{norm}"] = sgm_of(att, norm)
                    both = [r for r in att if r[f"qualified_{norm}"] and other.get(r["name"], {}).get(f"qualified_{norm}")]
                    s[f"common_feasible_{norm}"] = len(both)
                    s[f"common_feasible_sgm10_{norm}"] = S.sgm([r["time_s"] for r in both]) if both else None
                    s[f"common_feasible_median_{norm}"] = statistics.median([r["time_s"] for r in both]) if both else None
                summ.append(s)
    def write(name, rows):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys: keys.append(k)
        with open(os.path.join(OUT, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in rows]
    write("runs.csv", runs); write("checks.csv", checks); write("cells.csv", cellrows); write("summary.csv", summ)
    json.dump(dict(summary=summ, checker_sha256=sha), open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    for s in summ:
        print(f"{s['set']:5s} {s['tol']} {s['arm']}: attempted {s['attempted']}/{s['planned']}, ended {s['ended_normally']}, direct-only fail {s['direct_only_failures']}, "
              f"node3 {s['qualified_node3']}, sum {s['qualified_sum']}, SGM10 node3 {s['sgm10_node3'] or float('nan'):.2f} sum {s['sgm10_sum'] or float('nan'):.2f}, "
              f"common-feasible node3 {s['common_feasible_node3']} (SGM10 {s['common_feasible_sgm10_node3'] or float('nan'):.2f}), chain {s['chain_found']}, order {s['order_taken']}, GPU {s['gpu_factorized']}")


if __name__ == "__main__":
    main()
