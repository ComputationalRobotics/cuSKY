#!/usr/bin/env python3
"""Analysis of the random-POP benchmark (bench/random_pop): cuSKY (direct IPM, build d8) on the moment and SOS SDPs and
cuLoRADS 1.1.0 on the moment SDPs, at three targets (S4/L4 1e-4, S6/L6 1e-6, S8/L8 1e-8), raw and scaled polynomials,
n = 10 ... 60 (results/random_pop/manifest.json).

No result is taken from a solver's own claims. Qualification at a target uses the independent checker
(tools/dimacs_check.py): node3's six DIMACS errors with Z := C - A*(y) for both solvers (the primary, convention-matched
check), E = max_i |err_i| (err6 counted always, as in the PLATO campaigns); a run qualifies when it ended within the
limit (no time-limit status, no outer kill), its solution is valid and finite, and E <= the target. Solver statuses are
reported apart (solver-reported success: cuSKY "OPTIMAL", cuLoRADS "Problem Solved" without "Time Limit"). cuSKY's
native (PSD-lifted) Z is a separate diagnostic (key native_*), never mixed into the primary comparison.

Runs (results/random_pop/runs/<config>/<rep>/<name>.*): wall (end to end; cuLoRADS: the process inside the container,
'inner', the container's start reported apart), the solver's reported time, status, iterations, peak GPU memory
(nvidia-smi every 100 ms, used minus the base before the run), peak RSS (/usr/bin/time -v).
Cells (one per planned configuration: solver x formulation x n x variant x target = 162): as the PLATO campaigns
(scoring.py): the median of three runs by counted time when run 1 took < 60 s, otherwise the single run; with three
runs a cell is solved when at least two runs qualify. cuSKY is deterministic: its verification run (writing X, y, Z)
must have the timed runs' log (bench/compare_logs.py); the cell's errors are the verification run's. cuLoRADS runs are
checked one by one. Not attempted (RESOURCE_INFEASIBLE, by the memory estimate of make_manifest.py or the near-limit
pilot of bigmem.sh) cells get no time and no penalty; attempted unsolved cells count 10,800 s in SGM_10.
Objectives in the polynomial's convention (bench/random_pop/tightness.py): moment f = <C,X>, SOS f = f0 - <C,X>,
times alpha^4 for the scaled variant; compared with f_local of the raw sidecar (an upper bound on the global minimum).
Writes <out>/runs.csv, metrics.csv, summary.csv, analysis.json.
usage: analyze.py   (environment: RP_RESULTS = results dir, RP_OUT = output dir)"""
import csv, json, math, os, re, statistics, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(R, "bench", "plato75"))
import scoring  # noqa: E402

RES = os.environ.get("RP_RESULTS", os.path.join(R, "results", "random_pop"))
RUNS = os.path.join(RES, "runs"); CHECKS = os.path.join(RES, "checks"); TIGHT = os.path.join(RES, "tightness")
SOLROOT = os.environ.get("RP_SOLROOT", "/n/netscratch/hankyang_lab/Lab/yukuanwei/random_pop_solutions")
OUT = os.environ.get("RP_OUT", RES)
PY = sys.executable
LIMIT, WALL_LIMIT = 3600.0, 4500.0
TARGETS = {"4": 1e-4, "6": 1e-6, "8": 1e-8}
SOLVER_FORMS = [("cuSKY", "moment", "S"), ("cuSKY", "sos", "S"), ("cuLoRADS", "moment", "L")]
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
FORBID = [r"matrix-free", r"first-order", r"Burer-Monteiro", r"low-rank augmented Lagrangian", r"lralm:", r"dual method",
          r"SOCP solver", r"high precision", r"crossover \(Newton"]
CUSKY_SUCCESS = ("OPTIMAL",)


def num(x):
    try:
        v = float(x); return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None


def read(path):
    try: return open(path, errors="replace").read()
    except OSError: return None


def g(pat, t, cast=float, flags=re.M):
    m = re.search(pat, t or "", flags)
    return cast(m.group(1)) if m else None


def parse_meta(d, name):
    meta = read(os.path.join(d, name + ".meta"))
    if meta is None: return None
    r = dict(wall_s=g(r" wall (" + NUM + ")", meta), exit=g(r" exit (-?\d+)", meta, int), node=g(r"^node (\S+)", meta, str),
             gpu=g(r" gpu (\S+)", meta, str), job=g(r" job (\S+)", meta, str), cores=g(r" cores (\S+)", meta, str),
             loadavg_before=g(r"loadavg_before (" + NUM + ")", meta), loadavg_after=g(r"loadavg_after (" + NUM + ")", meta),
             gpumem_base_mib=g(r"gpumem_base_mib (\d+)", meta), gpumem_peak_mib=g(r"gpumem_peak_mib (\d+)", meta),
             command=g(r"^command (.*)$", meta, str), leftover_killed=g(r"leftover_killed (\d+)", meta, int))
    r["gpumem_used_mib"] = (r["gpumem_peak_mib"] - r["gpumem_base_mib"]) if None not in (r["gpumem_peak_mib"], r["gpumem_base_mib"]) else None
    tv = read(os.path.join(d, name + ".time_v")) or ""
    k = g(r"Maximum resident set size \(kbytes\): (\d+)", tv, int); r["max_rss_mib"] = k / 1024.0 if k else None
    r["cpu_user_s"] = g(r"User time \(seconds\): (" + NUM + ")", tv); r["cpu_sys_s"] = g(r"System time \(seconds\): (" + NUM + ")", tv)
    r["outer_killed"] = bool(r["wall_s"] is not None and r["wall_s"] >= WALL_LIMIT - 1.0)
    return r


def parse_cusky(log, err):
    log = log or ""; err = err or ""
    r = {}
    m = re.search(r"^status: (.*?)(?:\s{2,}iterations: (\d+))?\s*$", log, re.M)
    r["status"] = m.group(1).strip() if m else None
    r["iterations"] = int(m.group(2)) if m and m.group(2) else None
    r["solver_time_s"] = g(r"^\s*Time:\s+(" + NUM + r") s", log)
    r["read_s"] = g(r"reading the file (" + NUM + r") s more", log)
    ob = re.search(r"primal <C,X> = (" + NUM + r"), dual b'y = (" + NUM + r")", log)
    r["log_pobj"], r["log_dobj"] = (float(ob.group(1)), float(ob.group(2))) if ob else (None, None)
    dm = re.search(r"^\s*DIMACS errors:\s+pinf (\S+), X>=0 (\S+), dinf (\S+), Z>=0 (\S+), gap (\S+), compl (\S+)\s*$", log, re.M)
    r["log_errors_sumnorm"] = [num(x) for x in dm.groups()] if dm else None
    r["time_limit_hit"] = (r["status"] or "").startswith("TIME LIMIT")
    r["banner"] = "cuSKY direct-only mode" in log
    st = re.search(r"cuSKY direct-only: STOP: (.*?)\. No other", log); r["direct_stop"] = st.group(1) if st else ""
    body = log.split("cuSKY direct-only mode")[-1] if r["banner"] else log
    r["forbidden"] = ";".join(f for f in FORBID if re.search(f, body))
    r["schur_factor_lines"] = len(re.findall(r"\(Schur factor [0-9.]+s", log))
    r["direct_ipm_audit"] = bool(r["banner"] and not r["forbidden"] and (r["schur_factor_lines"] > 0 or r["direct_stop"]))
    ms = re.findall(r"^problem .*?: m = (\d+), (\d+) SDP blocks \(max n = (\d+)\)", log, re.M)
    r["m_ipm"] = int(ms[-1][0]) if ms else None
    r["preprocessing"] = g(r"^\s*Preprocessing:\s+(.*)$", log, str)
    r["method"] = g(r"^\s*Method:\s+(.*)$", log, str)
    r["cpu_fallback"] = bool(re.search(r"does not fit on the device", err + log))
    r["gpu_asm_fallback"] = bool(re.search(r"GPU assembly: device failure", err + log))
    r["gpu_alloc_gb"] = g(r"dense Schur complement m = \d+ on .*?: (" + NUM + r") GB allocated", err)
    r["gpu_peak_gb_cusky"] = g(r"peak device memory in use (" + NUM + r") GB", err)
    ch = re.search(r"FP64 Cholesky (\d+) \((\d+) failed\) (" + NUM + r") s", err)
    r["fp64_cholesky"], r["fp64_cholesky_failed"], r["fp64_cholesky_s"] = (int(ch.group(1)), int(ch.group(2)), float(ch.group(3))) if ch else (None, None, None)
    # the GPU assembly's out-of-memory line ("cuSKY asm: CUDA error out of memory", then "no device room for its data") is
    # its designed fallback to BRISK's CPU assembly, not a failure of the run (n = 40 SOS, 2026-11-19)
    r["gpu_asm_fallback"] = r["gpu_asm_fallback"] or bool(re.search(r"cuSKY asm: CUDA error|no device room for its data", err + log))
    rest = "\n".join(l for l in (err + "\n" + log).splitlines() if not re.search(r"cuSKY asm: CUDA error|GPU assembly: device failure|no device room for its data", l))
    r["oom"] = bool(re.search(r"out of memory|cudaErrorMemoryAllocation|does not fit in memory", rest, re.I))
    r["device_error"] = bool(re.search(r"device (error|failure)|CUDA error", rest))
    tm = re.search(r"^time: total (" + NUM + r")s \(read (" + NUM + r"), presolve\+analysis (" + NUM + r")\) \| schur (" + NUM
                   + r")\s+chol/solve (" + NUM + r")\s+dense (" + NUM + r")\s+step (" + NUM + r")\s+postsolve (" + NUM + r")\s+setup ("
                   + NUM + r")\s+other (" + NUM + r")", log, re.M)
    r["breakdown"] = dict(zip(("total", "read", "presolve", "schur", "chol_solve", "dense", "step", "postsolve", "setup", "other"),
                              (float(x) for x in tm.groups()))) if tm else None
    r["polish_s"] = sum(float(x) for x in re.findall(r"cuSKY profile: polish\w*\s+\d+ calls\s+(" + NUM + r") s", log))
    r["polish_accepted"] = len(re.findall(r"polishing: .*accepted", log))
    r["dd_endgame"] = bool(re.search(r"double-double", log))
    r["solver_success"] = r["status"] in CUSKY_SUCCESS
    return r


def parse_culorads(log):
    t = (log or "").replace("✅", "").replace("⌛", "")
    r = dict(solver_time_s=g(r"Problem Solved\s*\((" + NUM + r") seconds\)", t), read_s=g(r"Reading Problem File\s*\((" + NUM + r") seconds\)", t),
             transfer_s=g(r"Transfering Date To GPU\s*\((" + NUM + r") seconds\)", t), init_s=g(r"Initializing GPU Solver\s*\((" + NUM + r") seconds\)", t))
    ev = re.findall(r"Evaluating Dual Infeasibility\s*\((" + NUM + r") seconds\)", t)
    r["eval_s"] = sum(float(x) for x in ev) if ev else None
    def last(name):
        v = re.findall(r"│\s*" + re.escape(name) + r"\s*│\s*(" + NUM + r")\s*│", t)
        return float(v[-1]) if v else None
    r.update(log_pobj=last("primal objective value"), log_dobj=last("dual objective value"),
             log_errors_sumnorm=[last("primal infeasibility (DIMACS)"), last("dual infeasibility (DIMACS)"), last("primal dual gap (DIMACS)")])
    r["time_limit_hit"] = "Time Limit" in t
    solved = "Problem Solved" in t
    r["problem_solved_printed"] = solved
    r["error"] = bool(re.search(r"ERROR|Error:|error:|Exception|out of memory|OutOfMemory", t))
    # cuLoRADS prints "Problem Solved" whenever it stops, also after a time-out (PLATO75) and after giving up with its own
    # printed errors far above the tolerance (harness test 2026-11-19: n10 raw L4, printed pinf 0.5, gap 1.0). Its own claim
    # of convergence is therefore read as: "Problem Solved", no time limit, and its final printed errors (primal and dual
    # infeasibility, gap; sum-normalized, its own measures) all <= the requested --phase2Tol ("N/A" = not met).
    tol = g(r"phase2Tol\s*│\s*(" + NUM + r")", t)
    r["phase2tol_logged"] = tol
    pe = r["log_errors_sumnorm"]
    r["own_errors_within_tol"] = bool(tol is not None and pe and all(x is not None and abs(x) <= tol for x in pe))
    if not solved: r["status"] = "ERROR" if r["error"] else "NO RESULT"
    elif r["time_limit_hit"]: r["status"] = "TIME LIMIT"
    elif r["own_errors_within_tol"]: r["status"] = "CONVERGED"
    else: r["status"] = "STOPPED, OWN ERRORS ABOVE TOL"
    r["solver_success"] = r["status"] == "CONVERGED"
    # tables: Phase I (ALM: Iter, In Iter) and Phase II (ADMM: Iter, CG Iter); re-optimization repeats them
    rows = re.findall(r"^│\s*(\d+)\s*│\s*(\d+)\s*│", t, re.M)
    r["iterations"] = int(rows[-1][0]) if rows else None              # the last printed (outer) iteration number
    r["reopt_rounds"] = t.count("Re-optimization Phase I: ALM")
    r["phase2_reached"] = "Switch To Phase II" in t
    rk = re.findall(r"(?:Initial|Maximum) Ranks: \[([0-9, ]+)\]", t)
    r["ranks_logged"] = rk[-1] if rk else None
    r["oom"] = bool(re.search(r"out of memory|OutOfMemory|CUDA_ERROR_OUT_OF_MEMORY", t, re.I))
    return r


def load_json(path):
    try: return json.load(open(path))
    except (OSError, ValueError): return None


def compare_logs(a, b):
    if not (os.path.exists(a) and os.path.exists(b)): return None
    p = subprocess.run([PY, "-I", os.path.join(R, "bench", "compare_logs.py"), a, b], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    return p.returncode == 0


def main():
    man = json.load(open(os.path.join(RES, "manifest.json")))
    rows = {r["stem"]: r for r in man["rows"]}
    raw_flocal = {(r["n"], r["form"]): r["f_local"] for r in man["rows"] if r["variant"] == "raw"}
    pilot = read(os.path.join(RUNS, "nearlimit_pilot", "DECISION.txt")) or ""
    near_decision = "GPU_FITS" if "decision GPU_FITS" in pilot else ("RESOURCE_INFEASIBLE" if "decision RESOURCE_INFEASIBLE" in pilot else "NOT_DECIDED")

    # ------------------------------------------------------------------ every executed run
    runs = []
    for cfg in sorted(os.listdir(RUNS)) if os.path.isdir(RUNS) else []:
        if not re.fullmatch(r"[SL][468]", cfg): continue
        for rep in sorted(os.listdir(os.path.join(RUNS, cfg))):
            d = os.path.join(RUNS, cfg, rep)
            if not os.path.isdir(d): continue
            for f in sorted(os.listdir(d)):
                if not f.endswith(".meta"): continue
                name = f[:-5]; mrow = rows.get(name)
                if mrow is None: continue
                r = dict(config=cfg, repeat=rep, stem=name, solver=("cuSKY" if cfg[0] == "S" else "cuLoRADS"), formulation=mrow["form"],
                         variant=mrow["variant"], n=mrow["n"], seed=mrow["seed"], instance=mrow["instance"], target=TARGETS[cfg[1]],
                         m=mrow["m"], psd_block=mrow["psd_block"], nnz_A=mrow["nnz_A"])
                r.update(parse_meta(d, name))
                log, err = read(os.path.join(d, name + ".log")), read(os.path.join(d, name + ".err"))
                r.update(parse_cusky(log, err) if r["solver"] == "cuSKY" else parse_culorads(log))
                r["primary_wall_s"] = r["wall_s"]
                if r["solver"] == "cuLoRADS":
                    inner = (read(os.path.join(d, name + ".inner")) or "").split()
                    if len(inner) >= 3:
                        r["inner_wall_s"] = float(inner[1]) - float(inner[0]); r["inner_exit"] = int(inner[2])
                        r["primary_wall_s"] = r["inner_wall_s"]; r["container_start_s"] = r["wall_s"] - r["inner_wall_s"]
                    else:
                        r["inner_wall_s"] = None
                # the run's own check (cuLoRADS: every run; cuSKY: its verification run)
                chk = load_json(os.path.join(CHECKS, cfg, rep, name + ".json"))
                tig = load_json(os.path.join(TIGHT, cfg, rep, name + ".json"))
                r["has_check"] = chk is not None
                if chk is not None:
                    r["check_valid"] = bool(chk.get("valid"))
                    if chk.get("valid"):
                        e = chk.get("dimacs_node3", chk["dimacs"])
                        for i in range(6): r[f"err{i + 1}"] = e[i]
                        r["max_err"] = chk.get("max_abs_dimacs_node3", chk["max_abs_dimacs"]); r["max_err_sumnorm"] = chk["max_abs_dimacs_brisk_norm"]
                        r["CX"], r["by"] = chk["CX"], chk["by"]
                        r["lmin_X"], r["lmin_Z"] = chk.get("lmin_X"), chk.get("lmin_Z")
                        r["y_norm2"], r["trace_X"] = chk.get("y_norm2"), chk.get("trace_X")
                        ds = chk.get("dual_scale") or {}
                        r["dual_scale_j"], r["dual_scale_consistent"] = ds.get("j"), ds.get("consistent")
                        r["factor_rank"] = (chk.get("factor_ranks") or [None])[0]
                    else:
                        r["check_reason"] = chk.get("reason")
                    nz = chk.get("native_z")
                    if nz is not None:
                        r["native_valid"] = bool(nz.get("valid"))
                        if nz.get("valid"):
                            r["native_max_err"] = nz.get("max_abs_dimacs_node3", nz["max_abs_dimacs"])
                            for i in range(6): r[f"native_err{i + 1}"] = nz.get("dimacs_node3", nz["dimacs"])[i]
                        else:
                            r["native_reason"] = nz.get("reason")
                if tig is not None and tig.get("valid"):
                    for k in ("ratio21", "rank1_resid", "lambda1", "lambda2", "lambda_min", "M11", "f_raw_at_x_hat", "f_raw_at_x_eig",
                              "f_primal_raw", "f_dual_raw", "f_primal_variant", "f_dual_variant", "norm_x_hat_raw"):
                        r[k] = tig.get(k)
                    for k, v in (tig.get("rank") or {}).items(): r[f"rank_{k}"] = v
                runs.append(r)
    by_run = {(r["config"], r["repeat"], r["stem"]): r for r in runs}
    # cuSKY determinism: every timed run's log against the verification run's
    for r in runs:
        if r["solver"] == "cuSKY" and r["repeat"] != "verify":
            r["verify_log_equal"] = compare_logs(os.path.join(RUNS, r["config"], r["repeat"], r["stem"] + ".log"),
                                                 os.path.join(RUNS, r["config"], "verify", r["stem"] + ".log"))

    # ------------------------------------------------------------------ the planned configurations (cells)
    cells = []
    for solver, form, pre in SOLVER_FORMS:
        for mrow in sorted((x for x in man["rows"] if x["form"] == form), key=lambda x: (x["n"], x["variant"])):
            for tk, thr in TARGETS.items():
                cfg = pre + tk; stem = mrow["stem"]
                c = dict(solver=solver, formulation=form, variant=mrow["variant"], n=mrow["n"], seed=mrow["seed"], instance=mrow["instance"],
                         stem=stem, config=cfg, target=thr, psd_block=mrow["psd_block"], m=mrow["m"], nnz_A=mrow["nnz_A"],
                         alpha=mrow["alpha"], f0=mrow["f0"], f_local_raw=raw_flocal[(mrow["n"], form)],
                         schur_8m2_gb=mrow["schur_8m2_gb"], est_gpu_mib=(mrow["cusky_gpu_est_mib"] if solver == "cuSKY" else mrow["culorads_gpu_est_mib"]))
                cls = mrow["cusky_class"] if solver == "cuSKY" else mrow["culorads_class"]
                if cls == "NEAR_LIMIT": cls = near_decision if near_decision != "GPU_FITS" else "NEAR_LIMIT (pilot: GPU fits)"
                c["resource_class"] = cls
                timed = [by_run.get((cfg, rp, stem)) for rp in ("r1", "r2", "r3")]
                timed = [x for x in timed if x is not None]
                c["attempted"] = bool(timed)
                if not timed:
                    c["outcome"] = "RESOURCE_INFEASIBLE" if cls.startswith("RESOURCE_INFEASIBLE") else "NOT_RUN"
                    cells.append(c); continue
                ver = by_run.get((cfg, "verify", stem)) if solver == "cuSKY" else None
                def qual(x):
                    chk = ver if solver == "cuSKY" else x
                    if chk is None or not chk.get("check_valid"): return False
                    ended = not x.get("time_limit_hit") and not x.get("outer_killed") and not x.get("direct_stop")
                    if solver == "cuSKY": ended = ended and (x.get("verify_log_equal") is True)
                    return scoring.qualified(chk.get("max_err"), thr, ended)
                for x in timed: x["qualified"] = qual(x); x["counted_s"] = scoring.qualified_time(x["primary_wall_s"], x["qualified"])
                if len(timed) >= 3:
                    rep = sorted(timed[:3], key=lambda x: (x["counted_s"], x["primary_wall_s"]))[1]
                    nq = sum(x["qualified"] for x in timed[:3]); c["qualified"] = nq >= 2
                else:
                    rep = timed[0]; nq = int(rep["qualified"]); c["qualified"] = bool(rep["qualified"])
                c["n_runs"] = len(timed); c["qualified_runs"] = nq; c["rep_run"] = rep["repeat"]
                acc = ver if solver == "cuSKY" else rep
                for k in ("primary_wall_s", "wall_s", "inner_wall_s", "container_start_s", "solver_time_s", "read_s", "iterations", "status",
                          "solver_success", "time_limit_hit", "outer_killed", "gpumem_used_mib", "gpumem_peak_mib", "max_rss_mib", "node", "gpu",
                          "job", "m_ipm", "preprocessing", "method", "cpu_fallback", "gpu_asm_fallback", "direct_ipm_audit", "direct_stop",
                          "forbidden", "fp64_cholesky", "fp64_cholesky_s", "fp64_cholesky_failed", "polish_s", "polish_accepted", "dd_endgame", "reopt_rounds", "phase2_reached", "ranks_logged", "log_pobj", "log_dobj",
                          "log_errors_sumnorm", "oom", "device_error", "error", "loadavg_before", "breakdown", "verify_log_equal"):
                    if k in rep: c[k] = rep[k]
                c["wall_all_runs"] = [x["primary_wall_s"] for x in timed]
                c["solver_success_runs"] = sum(bool(x.get("solver_success")) for x in timed)
                if acc is not None:
                    for k in ("check_valid", "check_reason", "err1", "err2", "err3", "err4", "err5", "err6", "max_err", "max_err_sumnorm", "CX", "by",
                              "lmin_X", "lmin_Z", "y_norm2", "trace_X", "dual_scale_j", "dual_scale_consistent", "factor_rank", "native_valid",
                              "native_reason", "native_max_err", "native_err1", "native_err2", "native_err3", "native_err4", "native_err5", "native_err6",
                              "ratio21", "rank1_resid", "lambda1", "lambda2", "lambda_min", "M11", "rank_1e-02", "rank_1e-04", "rank_1e-06", "rank_1e-08",
                              "f_raw_at_x_hat", "f_raw_at_x_eig", "f_primal_raw", "f_dual_raw", "f_primal_variant", "f_dual_variant", "norm_x_hat_raw"):
                        if k in acc: c[k] = acc[k]
                    if solver == "cuSKY": c["verify_wall_s"] = acc.get("wall_s"); c["verify_gpumem_used_mib"] = acc.get("gpumem_used_mib")
                else:
                    c["check_valid"] = False; c["check_reason"] = "no verification run" if solver == "cuSKY" else "no check"
                # outcome (one category): qualified; else why not
                if c["qualified"]: c["outcome"] = "QUALIFIED"
                elif rep.get("oom") or (rep.get("cpu_fallback") and solver == "cuSKY" and rep.get("time_limit_hit")): c["outcome"] = "OOM"
                elif rep.get("time_limit_hit") or rep.get("outer_killed"): c["outcome"] = "TIMEOUT"
                elif rep.get("direct_stop"): c["outcome"] = "DIRECT_ONLY_STOP"
                elif solver == "cuSKY" and acc is None: c["outcome"] = "NO_VERIFICATION_RUN"; c["check_reason"] = "no verification run (X, y not written)"
                elif (solver == "cuSKY" and (acc is None or not acc.get("has_check"))) or (solver == "cuLoRADS" and not rep.get("has_check")):
                    # no check result (yet): a missing solution file is INVALID_OUTPUT only once check_all.sbatch has run
                    sol = (os.path.join(SOLROOT, cfg, "verify", stem + ".X") if solver == "cuSKY" else os.path.join(SOLROOT, cfg, rep["repeat"], stem, stem + ".out.mat"))
                    c["outcome"] = "UNCHECKED" if os.path.exists(sol) else "INVALID_OUTPUT"
                    if not os.path.exists(sol): c["check_reason"] = "no solution file"
                elif not c.get("check_valid"): c["outcome"] = "INVALID_OUTPUT"
                elif solver == "cuSKY" and c.get("verify_log_equal") is False: c["outcome"] = "VERIFY_MISMATCH"
                elif (solver == "cuSKY" and (rep.get("status") or "").startswith(("NUMERICAL", "ITERATION"))) or (solver == "cuLoRADS" and rep.get("status") in ("ERROR", "NO RESULT")):
                    c["outcome"] = "NUMERICAL_FAILURE"
                else: c["outcome"] = "NOT_QUALIFIED"
                c["counted_s"] = rep["primary_wall_s"] if c["qualified"] else scoring.PENALTY
                # objectives in the original polynomial's convention and the gap to the local upper bound
                fl = c["f_local_raw"]; fs = c.get("f_primal_raw")
                if fs is not None:
                    c["f_sdp_raw"] = fs
                    c["gap_rel_local"] = (fl - fs) / (1 + abs(fl))
                    c["gap_rel_local_dual"] = (fl - c["f_dual_raw"]) / (1 + abs(fl)) if c.get("f_dual_raw") is not None else None
                    fx = c.get("f_raw_at_x_hat")
                    if fx is not None: c["gap_rel_xhat"] = (fx - fs) / (1 + abs(fx)); c["xhat_below_local"] = fx < fl
                cells.append(c)

    # ------------------------------------------------------------------ summaries
    def agg(cc, label):
        att = [c for c in cc if c["attempted"]]
        q = [c for c in att if c.get("qualified")]
        s = dict(subset=label, planned=len(cc), attempted=len(att), resource_excluded=sum(c["outcome"] == "RESOURCE_INFEASIBLE" for c in cc),
                 not_run=sum(c["outcome"] == "NOT_RUN" for c in cc),
                 qualified=len(q), solver_success=sum(bool(c.get("solver_success")) for c in att),
                 solver_success_not_qualified=sum(bool(c.get("solver_success")) and not c.get("qualified") for c in att),
                 timeouts=sum(c["outcome"] == "TIMEOUT" for c in att), numerical_failures=sum(c["outcome"] == "NUMERICAL_FAILURE" for c in att),
                 oom=sum(c["outcome"] == "OOM" for c in att), invalid_output=sum(c["outcome"] == "INVALID_OUTPUT" for c in att),
                 not_qualified=sum(c["outcome"] == "NOT_QUALIFIED" for c in att), unchecked=sum(c["outcome"] == "UNCHECKED" for c in att), direct_only_stops=sum(c["outcome"] == "DIRECT_ONLY_STOP" for c in att),
                 verify_mismatch=sum(c["outcome"] == "VERIFY_MISMATCH" for c in att), no_verification_run=sum(c["outcome"] == "NO_VERIFICATION_RUN" for c in att),
                 total_wall_s=sum(c["primary_wall_s"] for c in att), total_solver_time_s=sum(c.get("solver_time_s") or 0.0 for c in att),
                 median_wall_qualified_s=(statistics.median([c["primary_wall_s"] for c in q]) if q else None),
                 sgm10_s=(scoring.sgm([c["counted_s"] for c in att]) if att else None),
                 max_n_qualified=(max(c["n"] for c in q) if q else None),
                 max_err_median=(statistics.median([c["max_err"] for c in att if c.get("max_err") is not None]) if any(c.get("max_err") is not None for c in att) else None))
        return s
    summary = []
    for solver, form, pre in SOLVER_FORMS:
        for tk, thr in TARGETS.items():
            for var in ("raw", "scaled", "all"):
                cc = [c for c in cells if c["solver"] == solver and c["formulation"] == form and c["target"] == thr and (var == "all" or c["variant"] == var)]
                s = dict(solver=solver, formulation=form, target=thr, config=pre + tk, variant=var); s.update(agg(cc, "all planned")); summary.append(s)
    # common feasible subsets: the (n, variant) pairs that every compared solver-form attempted at that target
    def key(c): return (c["n"], c["variant"])
    commons = []
    groups = {"cuSKY-moment vs cuLoRADS-moment": [("cuSKY", "moment"), ("cuLoRADS", "moment")],
              "cuSKY-moment vs cuSKY-SOS": [("cuSKY", "moment"), ("cuSKY", "sos")],
              "cuSKY-SOS vs cuLoRADS-moment": [("cuSKY", "sos"), ("cuLoRADS", "moment")],
              "all three": [("cuSKY", "moment"), ("cuSKY", "sos"), ("cuLoRADS", "moment")]}
    profiles = {}
    for gname, members in groups.items():
        for tk, thr in TARGETS.items():
            for var in ("raw", "scaled", "all"):
                sets = []
                for sv, fm in members:
                    sets.append({key(c) for c in cells if c["solver"] == sv and c["formulation"] == fm and c["target"] == thr and c["attempted"] and (var == "all" or c["variant"] == var)})
                common = set.intersection(*sets) if sets else set()
                for sv, fm in members:
                    cc = sorted([c for c in cells if c["solver"] == sv and c["formulation"] == fm and c["target"] == thr and key(c) in common], key=key)
                    s = dict(solver=sv, formulation=fm, target=thr, config=("S" if sv == "cuSKY" else "L") + tk, variant=var)
                    s.update(agg(cc, f"common: {gname}"))
                    s["common_instances"] = ";".join(f"n{n}-{v}" for n, v in sorted(common))
                    commons.append(s)
                if var == "all" and common:
                    tb = {}
                    for sv, fm in members:
                        cc = {key(c): c for c in cells if c["solver"] == sv and c["formulation"] == fm and c["target"] == thr}
                        tb[f"{sv}-{fm}"] = [(cc[k]["primary_wall_s"] if cc[k].get("qualified") else None) for k in sorted(common)]
                    taus = [1, 1.5, 2, 3, 5, 10, 20, 50, 100, 1000]
                    profiles[f"{gname}|{tk}"] = dict(instances=[f"n{n}-{v}" for n, v in sorted(common)], times=tb, taus=taus,
                                                     profile=scoring.performance_profile(tb, taus))
    summary += commons

    # ------------------------------------------------------------------ write
    def write_csv(path, recs, first):
        keys = list(first)
        for r in recs:
            for k in r:
                if k not in keys: keys.append(k)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            for r in recs:
                w.writerow({k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in r.items()})
    write_csv(os.path.join(OUT, "runs.csv"), sorted(runs, key=lambda r: (r["solver"], r["formulation"], r["n"], r["variant"], r["config"], r["repeat"])),
              ["solver", "formulation", "config", "target", "repeat", "stem", "n", "variant", "m", "psd_block", "wall_s", "primary_wall_s", "solver_time_s",
               "status", "solver_success", "exit", "iterations", "gpumem_used_mib", "max_rss_mib", "max_err", "check_valid"])
    write_csv(os.path.join(OUT, "metrics.csv"), cells,
              ["solver", "formulation", "variant", "n", "seed", "instance", "stem", "config", "target", "psd_block", "m", "nnz_A", "resource_class",
               "schur_8m2_gb", "est_gpu_mib", "attempted", "outcome", "qualified", "qualified_runs", "n_runs", "rep_run", "status", "solver_success",
               "primary_wall_s", "solver_time_s", "iterations", "gpumem_used_mib", "max_rss_mib", "err1", "err2", "err3", "err4", "err5", "err6",
               "max_err", "max_err_sumnorm", "native_valid", "native_max_err", "CX", "by", "f_primal_raw", "f_dual_raw", "f_local_raw", "gap_rel_local",
               "f_raw_at_x_hat", "gap_rel_xhat", "ratio21", "rank_1e-06", "rank1_resid", "counted_s"])
    write_csv(os.path.join(OUT, "summary.csv"), summary,
              ["subset", "solver", "formulation", "variant", "config", "target", "planned", "attempted", "resource_excluded", "qualified", "solver_success",
               "timeouts", "numerical_failures", "oom", "invalid_output", "not_qualified", "total_wall_s", "median_wall_qualified_s", "sgm10_s", "max_n_qualified"])
    json.dump(dict(near_limit_decision=near_decision, near_limit_pilot=pilot, cells=cells, summary=summary, profiles=profiles,
                   n_runs=len(runs), runs_by_config={cfg: sum(r["config"] == cfg for r in runs) for cfg in sorted({r["config"] for r in runs})}),
              open(os.path.join(OUT, "analysis.json"), "w"), indent=1, default=str)
    print(f"analyze: {len(runs)} runs, {len(cells)} planned configurations ({sum(c['attempted'] for c in cells)} attempted); near-limit pilot: {near_decision}")
    for s in summary:
        if s["subset"] == "all planned" and s["variant"] == "all":
            print(f"  {s['solver']:8s} {s['formulation']:6s} {s['config']}: planned {s['planned']:2d} attempted {s['attempted']:2d} qualified {s['qualified']:2d} "
                  f"solver-success {s['solver_success']:2d} timeouts {s['timeouts']} numerical {s['numerical_failures']} invalid {s['invalid_output']} "
                  f"not-qualified {s['not_qualified']} excluded {s['resource_excluded']} SGM10 {s['sgm10_s']}")


if __name__ == "__main__":
    main()
