#!/usr/bin/env python3
"""Parses every run of the campaign (results/plato75/runs/<config>/<r1|r2|r3|verify>/<instance>.{log,meta,time_v,inner})
into one record per run: results/plato75/runs_parsed.json (+ .csv).

Per run: wall time (outer: the whole command incl. the container's start for cuLoRADS), inner wall time (cuLoRADS: the
cuLoRADS process inside the container; cuSKY: = outer), the solver-reported time (BRISK's "Time:", which excludes
reading the file; cuLoRADS's "Problem Solved (t seconds)", which excludes reading, the transfer to the GPU and the final
evaluation: the times PLATO lists), phases, exit status, time-limit hit, status text, iterations, objectives, the
solver-reported errors, peak GPU memory (nvidia-smi samples, MiB, whole device minus the base before the run), peak RSS.
usage: parse_runs.py [runs dir]"""
import csv, glob, json, os, re, sys
O = sys.argv[1] if (__name__ == "__main__" and len(sys.argv) > 1) else os.path.expanduser("~/cuSKY/results/plato75/runs")
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def g(pat, t, cast=float, flags=re.M):
    m = re.search(pat, t, flags)
    return cast(m.group(1)) if m else None


def parse_cusky(t):
    r = dict(solver_time_s=g(r"^\s*Time:\s+(" + NUM + r") s", t), read_s=g(r"reading the file (" + NUM + r") s more", t),
             status=g(r"^\s*Status:\s+([A-Z][A-Z ]+[A-Z])", t, str) or g(r"^status: ([A-Z][A-Z ]+[A-Z])", t, str),
             iterations=g(r"^status: [A-Z ]+?\s+iterations: (\d+)", t, int) or g(r"(\d+) iterations\s*$", t, int))
    ob = re.search(r"primal <C,X> = (" + NUM + r"), dual b'y = (" + NUM + r")", t) or re.search(r"primal objective (" + NUM + r")\s+dual objective (" + NUM + r")", t)
    if ob: r.update(pobj=float(ob.group(1)), dobj=float(ob.group(2)))
    summaries = re.finditer(r"^[ \t]*DIMACS errors:[ \t]*([^\n]*(?:\n[ \t]*compl[ \t]+[^\n]*)?)", t, re.M)
    for summary in summaries:
        line = summary.group(1).replace("X>=0", "").replace("Z>=0", "")
        values = re.findall(NUM + r"(?=,|$|\s)", line)
        if len(values) == 6:
            r["reported_errors"] = list(map(float, values))
    # BRISK 1.6.5's statuses (main.c:26): OPTIMAL, PRIMAL/DUAL INFEASIBLE, ITERATION LIMIT, NUMERICAL DIFFICULTIES,
    # SOLVED TO REDUCED ACCURACY, TIME LIMIT (exit code 15)
    r["time_limit_hit"] = r["status"] == "TIME LIMIT" or "cuSKY: time limit reached" in t
    # cuSKY's time breakdown (CUSKY_VERBOSE): "time: total T s (read r, presolve+analysis p) | schur s chol/solve c
    # dense d step t postsolve q setup u other o"; the matrix-free first attempt's time (part of "other")
    tm = re.search(r"^time: total (" + NUM + r")s \(read (" + NUM + r"), presolve\+analysis (" + NUM + r")\) \| schur (" + NUM
                   + r")\s+chol/solve (" + NUM + r")\s+dense (" + NUM + r")\s+step (" + NUM + r")\s+postsolve (" + NUM + r")\s+setup ("
                   + NUM + r")\s+other (" + NUM + r")", t, re.M)
    if tm:
        r["breakdown_s"] = dict(zip(("total", "read", "presolve", "schur", "chol_solve", "dense", "step", "postsolve", "setup", "other"),
                                    (float(x) for x in tm.groups())))
    r["mf_first_s"] = g(r"matrix-free interior-point method first: .* after (" + NUM + r") s", t)
    r["gpu_assemblies"] = g(r"cuSKY GPU assembly: (\d+) assemblies", t, int)
    return r


def parse_culorads(t):
    t = t.replace("✅", "").replace("⌛", "")
    r = dict(solver_time_s=g(r"Problem Solved\s*\((" + NUM + r") seconds\)", t), read_s=g(r"Reading Problem File\s*\((" + NUM + r") seconds\)", t),
             transfer_s=g(r"Transfering Date To GPU\s*\((" + NUM + r") seconds\)", t), init_s=g(r"Initializing GPU Solver\s*\((" + NUM + r") seconds\)", t),
             initial_solve_s=g(r"Initial Solving Finished\s*\((" + NUM + r") seconds\)", t))
    ev = re.findall(r"Evaluating Dual Infeasibility\s*\((" + NUM + r") seconds\)", t)
    r["eval_s"] = sum(float(x) for x in ev) if ev else None
    def last(name):
        v = re.findall(r"│\s*" + re.escape(name) + r"\s*│\s*(" + NUM + r")\s*│", t)
        return float(v[-1]) if v else None
    r.update(pobj=last("primal objective value"), dobj=last("dual objective value"),
             reported_errors=[last("primal infeasibility (DIMACS)"), last("dual infeasibility (DIMACS)"), last("primal dual gap (DIMACS)")])
    r["time_limit_hit"] = "Time Limit" in t
    r["status"] = "Problem Solved" if "Problem Solved" in t else ("ERROR" if re.search(r"ERROR|Error|error:", t) else "no result")
    its = re.findall(r"^│\s*(\d+)\s*│", t, re.M)
    r["iterations"] = int(its[-1]) if its else None
    r["phase2_reached"] = "Switch To Phase II" in t
    return r


def parse_run(cfg, rep, name, base):
    rec = dict(config=cfg, repeat=rep, instance=name)
    meta = open(base + ".meta").read() if os.path.exists(base + ".meta") else ""
    rec["solver"] = g(r"solver (\S+)", meta, str)
    rec["wall_s"] = g(r" wall (" + NUM + r")", meta); rec["exit"] = g(r" exit (-?\d+)", meta, int)
    rec["node"] = g(r"^node (\S+)", meta, str); rec["gpu_uuid"] = g(r" gpu (\S+)", meta, str); rec["job"] = g(r" job (\S+)", meta, str)
    rec["loadavg_before"] = g(r"loadavg_before (" + NUM + ")", meta); rec["loadavg_after"] = g(r"loadavg_after (" + NUM + ")", meta)
    gb, gp = g(r"gpumem_base_mib (\d+)", meta), g(r"gpumem_peak_mib (\d+)", meta)
    rec["gpumem_base_mib"], rec["gpumem_peak_mib"] = gb, gp
    rec["gpumem_used_mib"] = (gp - gb) if (gp is not None and gb is not None) else None
    rec["command"] = g(r"^command (.*)$", meta, str)
    tv = open(base + ".time_v").read() if os.path.exists(base + ".time_v") else ""
    rec["max_rss_kb"] = g(r"Maximum resident set size \(kbytes\): (\d+)", tv, int)
    rec["cpu_user_s"] = g(r"User time \(seconds\): (" + NUM + ")", tv); rec["cpu_sys_s"] = g(r"System time \(seconds\): (" + NUM + ")", tv)
    t = open(base + ".log", errors="replace").read() if os.path.exists(base + ".log") else ""
    rec.update(parse_cusky(t) if rec["solver"] == "cusky" else parse_culorads(t))
    rec["inner_wall_s"] = rec["wall_s"]
    if os.path.exists(base + ".inner"):
        f = open(base + ".inner").read().split()
        if len(f) >= 3: rec["inner_wall_s"] = float(f[1]) - float(f[0]); rec["inner_exit"] = int(f[2])
    return rec


def write(recs, out_dir):
    json.dump(recs, open(os.path.join(out_dir, "runs_parsed.json"), "w"), indent=1)
    keys = []
    for r in recs:
        for k in r:
            if k not in keys: keys.append(k)
    with open(os.path.join(out_dir, "runs_parsed.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(recs)


if __name__ == "__main__":          # (importable: bench/plato75_current/build.py uses parse_run and write)
    recs = []
    for d in sorted(glob.glob(os.path.join(O, "*", "*"))):
        cfg, rep = d.split(os.sep)[-2], d.split(os.sep)[-1]
        if cfg in ("claims", "env") or not os.path.isdir(d): continue
        for m in sorted(glob.glob(os.path.join(d, "*.meta"))):
            recs.append(parse_run(cfg, rep, os.path.basename(m)[:-5], m[:-5]))
    write(recs, os.path.dirname(O))
    print(f"parse_runs: {len(recs)} runs")
