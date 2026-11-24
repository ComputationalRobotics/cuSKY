#!/usr/bin/env python3
"""Analysis of the Direct-IPM experiment (bench/plato75_direct): the direct-only cuSKY runs and their independent checks
(native Z and reconstructed Z), against the historical cuSKY dispatch and cuLoRADS 1.1.0 (results/plato75/: the same
75 canonical inputs, H200, 3600 s; their checks use Z := C - A*(y)). No solver result is taken from a log's own claims:
qualification uses the independent checker's node3 errors; logs serve the audit (engine, presolve, route) and timing.

Per run: wall time (primary, end to end), the solver's reported time, exit code, status line, iterations, peak GPU memory
(the device's used memory minus its base, nvidia-smi every 100 ms), peak RSS (/usr/bin/time -v), the engine audit (the
direct-only banner, no line of another engine, the interior-point method's own lines, a direct-only STOP), the presolve
steps of the Summary, the factorization route (GPU, or BRISK's CPU path when M does not fit on the device).
Per (configuration, instance) cell: the median run of three (by wall time) or the single run; the verification run's
log must equal the timed run's (compare_logs: determinism), its checks give the errors.
Qualification at 1e-4 / 1e-6 / 1e-8: ended within the limit (no time-out, no direct-only STOP, a solution) and
max |node3 DIMACS error| <= threshold; Direct-IPM primary = the native Z (unavailable -> not qualified, listed apart);
convention-matched = the reconstructed Z (as cuLoRADS and the historical cuSKY). Unsolved cells count 10,800 s (SGM_10).
Writes <out>/direct_runs.csv, direct_cells.csv, direct_summary.json, direct_tables.md.
usage: analyze_direct.py   (environment: PLATO75D_RUNS, PLATO75D_CHECKS, PLATO75D_OUT, PLATO75D_QUEUE)"""
import csv, json, math, os, re, statistics, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(R, "bench", "plato75"))
import scoring  # noqa: E402

RUNS = os.environ.get("PLATO75D_RUNS", os.path.join(R, "results/plato75_direct_ipm_native_z/runs"))
CHECKS = os.environ.get("PLATO75D_CHECKS", os.path.join(R, "results/plato75_direct_ipm_native_z/checks"))
OUT = os.environ.get("PLATO75D_OUT", os.path.join(R, "results/plato75_direct_ipm_native_z/analysis"))
QUEUE = os.environ.get("PLATO75D_QUEUE", os.path.join(HERE, "queue.txt"))
HIST = os.path.join(R, "results/plato75")
LIMIT = 3600.0
CONFIGS = [("Direct-default", "S8", "L5", None), ("Direct-S4", "S4", "L4", 1e-4), ("Direct-S6", "S6", "L6", 1e-6), ("Direct-S8", "S8D", "L8", 1e-8)]
THR = [1e-4, 1e-6, 1e-8]
FORBID = [r"matrix-free", r"first-order", r"Burer-Monteiro", r"low-rank augmented Lagrangian", r"lralm:", r"dual method",
          r"SOCP solver", r"high precision", r"crossover \(Newton"]


def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def read(path):
    try: return open(path, errors="replace").read()
    except OSError: return None


def parse_run(cfg, rep, inst):
    d = os.path.join(RUNS, cfg, rep); meta = read(os.path.join(d, inst + ".meta")); log = read(os.path.join(d, inst + ".log"))
    if meta is None: return None
    r = dict(config=cfg, repeat=rep, instance=inst)
    for k, rx in [("wall_s", r"wall ([0-9.]+)"), ("exit", r"exit (-?[0-9]+)"), ("gpumem_peak_mib", r"gpumem_peak_mib ([0-9.]+)"),
                  ("gpumem_base_mib", r"gpumem_base_mib ([0-9.]+)"), ("node", r"node (\S+)"), ("gpu", r"gpu (\S+)")]:
        m = re.search(rx, meta); r[k] = (num(m.group(1)) if k not in ("node", "gpu") else m.group(1)) if m else None
    if r["gpumem_peak_mib"] is not None and r["gpumem_base_mib"] is not None: r["gpumem_used_mib"] = r["gpumem_peak_mib"] - r["gpumem_base_mib"]
    tv = read(os.path.join(d, inst + ".time_v")) or ""
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", tv); r["max_rss_kb"] = int(m.group(1)) if m else None
    log = log or ""; err = read(os.path.join(d, inst + ".err")) or ""
    m = re.search(r"^status: (.*?)(?:\s{2,}iterations: (\d+))?$", log, re.M); r["status"] = m.group(1).strip() if m else None
    r["iterations"] = int(m.group(2)) if m and m.group(2) else None
    m = re.search(r"^  Time:\s+([0-9.]+)", log, re.M) or re.search(r"^time: ([0-9.]+)", log, re.M); r["solver_time_s"] = num(m.group(1)) if m else None
    r["banner"] = "cuSKY direct-only mode" in log
    stop = re.search(r"cuSKY direct-only: STOP: (.*?)\. No other", log); r["direct_stop"] = stop.group(1) if stop else ""
    r["forbidden"] = ";".join(f for f in FORBID if re.search(f, log.split("cuSKY direct-only mode")[-1] if r["banner"] else log))
    solves = re.findall(r"^  (?:Solve(?: \d+)?|Method):\s+(.*)$", log, re.M)
    r["engine"] = " | ".join(s.strip() for s in solves)[:300]
    r["ipm_lines"] = len(re.findall(r"\(Schur factor [0-9.]+s", log))
    r["direct_ipm_audit"] = bool(r["banner"] and not r["forbidden"] and (r["ipm_lines"] > 0 or r["direct_stop"]) and
                                 all(("interior-point method" in s) for s in solves))
    m = re.search(r"^  Preprocessing:\s+(.*?)(?=^  [A-Z][a-z]+:)", log, re.M | re.S)
    r["presolve"] = re.sub(r"\s+", " ", m.group(1)).strip()[:300] if m else ""
    r["cpu_fallback"] = bool(re.search(r"does not fit on the device", err + log))
    r["time_limit_hit"] = bool((r["exit"] == 15) or (r["wall_s"] or 0) >= LIMIT)
    m = re.search(r"presolved problem: gap ([0-9.e+-]+) pinf ([0-9.e+-]+) dinf ([0-9.e+-]+)", log)
    r["solver_dinf"] = num(m.group(3)) if m else None
    return r


HCFG = {"Direct-default": "S8", "Direct-S4": "S4", "Direct-S6": "S6", "Direct-S8": "S8D"}


def hist_engine(cfg, inst):
    """the engine of the historical cuSKY run (its r1 log): direct IPM, matrix-free (kept or followed by the IPM),
    Burer-Monteiro"""
    t = read(os.path.join(HIST, "runs", HCFG[cfg], "r1", inst + ".log")) or ""
    if "Burer-Monteiro method first" in t or "BRISK 1.6.5 Burer-Monteiro" in t: return "Burer-Monteiro"
    if "this result is kept" in t or re.search(r"tried first automatically \(-mftry\): its result is returned", t): return "matrix-free IPM (kept)"
    if "matrix-free interior-point method" in t: return "matrix-free attempt, then direct IPM"
    if re.search(r"first-order", t): return "first-order"
    return "direct IPM" if t else ""


def check_of(cfg, inst):
    try: return json.load(open(os.path.join(CHECKS, cfg, inst + ".json")))
    except (OSError, ValueError): return None


def same_log(a, b):
    if not (os.path.exists(a) and os.path.exists(b)): return None
    out = subprocess.run([sys.executable, "-I", os.path.join(R, "bench", "compare_logs.py"), a, b], capture_output=True, text=True).stdout
    return out.startswith("identical")


def main():
    insts = [ln.split("|")[1] for ln in open(QUEUE) if ln.strip()]
    os.makedirs(OUT, exist_ok=True)
    runs, cells = [], []
    # the historical cells exactly as the 75-instance analysis made them (median runs, penalties, flags): per view
    # A (S8 vs L5), B (S4 vs L4), C (S6 vs L6), D (S8D vs L8); time = counted (10,800 s when unsolved), raw_time = measured
    H = {r["instance"]: r for r in csv.DictReader(open(os.path.join(HIST, "analysis", "plato75_per_instance.csv")))}
    VIEW = {"Direct-default": "A", "Direct-S4": "B", "Direct-S6": "C", "Direct-S8": "D"}
    for cfg, hcs, hcl, _ in CONFIGS:
        for inst in insts:
            rr = [x for x in (parse_run(cfg, rep, inst) for rep in ("r1", "r2", "r3")) if x]
            runs += rr
            if not rr: continue
            med = sorted(rr, key=lambda x: x["wall_s"] or 1e9)[len(rr) // 2] if len(rr) == 3 else rr[0]
            ver = parse_run(cfg, "verify", inst)
            chk = check_of(cfg, inst) or {}
            nz = chk.get("native_z") or {}
            c = dict(config=cfg, instance=inst, runs=len(rr), wall_s=med["wall_s"], solver_time_s=med["solver_time_s"], exit=med["exit"],
                     status=med["status"], iterations=med["iterations"], engine=med["engine"], direct_ipm_audit=all(x["direct_ipm_audit"] for x in rr),
                     direct_stop=med["direct_stop"], forbidden=med["forbidden"], presolve=med["presolve"], cpu_fallback=any(x["cpu_fallback"] for x in rr),
                     time_limit_hit=med["time_limit_hit"], gpumem_used_mib=med.get("gpumem_used_mib"), max_rss_kb=med["max_rss_kb"],
                     verify_log_equal=same_log(os.path.join(RUNS, cfg, "r1", inst + ".log"), os.path.join(RUNS, cfg, "verify", inst + ".log")),
                     check_valid=chk.get("valid"), recon_max_node3=chk.get("max_abs_dimacs_node3", chk.get("max_abs_dimacs")), recon_max_sum=chk.get("max_abs_dimacs_brisk_norm"),
                     native_valid=nz.get("valid"), native_reason=nz.get("reason", ""), native_max_node3=nz.get("max_abs_dimacs_node3", nz.get("max_abs_dimacs")),
                     native_max_sum=nz.get("max_abs_dimacs_brisk_norm"), native_err3=(nz.get("dimacs_node3", nz.get("dimacs")) or [None] * 6)[2],
                     native_err4=(nz.get("dimacs_node3", nz.get("dimacs")) or [None] * 6)[3], recon_err4=(chk.get("dimacs_node3", chk.get("dimacs")) or [None] * 6)[3],
                     native_err6=(nz.get("dimacs_node3", nz.get("dimacs")) or [None] * 6)[5], recon_err6=(chk.get("dimacs_node3", chk.get("dimacs")) or [None] * 6)[5],
                     Rd_fro=nz.get("Rd_fro"), lmin_Zn=nz.get("lmin_Z"), lmin_Zr=chk.get("lmin_Z"),
                     native_source=((nz.get("metadata") or {}).get("source") or {}).get("point"), native_maps=(nz.get("metadata") or {}).get("maps"),
                     solver_dinf=(ver or {}).get("solver_dinf"), pobj=chk.get("CX"), dobj=chk.get("by"))
            ended = bool(chk.get("valid")) and not c["time_limit_hit"] and not c["direct_stop"]
            for t in THR:
                c[f"native_ok_{t:.0e}"] = scoring.qualified(c["native_max_node3"] if c["native_valid"] else None, t, ended)
                c[f"recon_ok_{t:.0e}"] = scoring.qualified(c["recon_max_node3"], t, ended)
                c[f"native_sum_ok_{t:.0e}"] = scoring.qualified(c["native_max_sum"] if c["native_valid"] else None, t, ended)
                c[f"recon_sum_ok_{t:.0e}"] = scoring.qualified(c["recon_max_sum"], t, ended)
            # the historical cuSKY and cuLoRADS cells (their analysis's median runs; checks with the reconstructed Z)
            h = H.get(inst); v = VIEW[cfg]
            for tag, sv in (("hist", "cusky"), ("lor", "culorads")):
                if h:
                    c[f"{tag}_time"] = num(h[f"{v}_{sv}_time"]); c[f"{tag}_wall_s"] = num(h[f"{v}_{sv}_raw_time"])
                    c[f"{tag}_flag"] = h[f"{v}_{sv}_flag"]; c[f"{tag}_max_node3"] = num(h[f"{v}_{sv}_maxerr"]); c[f"{tag}_status"] = h[f"{v}_{sv}_status"]
                    c[f"{tag}_ok"] = h[f"{v}_{sv}_flag"] in (("", "a") if v == "A" else ("ok",))
            c["hist_engine"] = hist_engine(cfg, inst)
            thr_c = {"Direct-default": 1e-8, "Direct-S4": 1e-4, "Direct-S6": 1e-6, "Direct-S8": 1e-8}[cfg]
            tk = f"{thr_c:.0e}"
            # why a cell is not qualified (native Z, the configuration's own threshold)
            if c[f"native_ok_{tk}"]: c["fail_reason"] = ""
            elif c["time_limit_hit"]: c["fail_reason"] = "time limit"
            elif c["direct_stop"]: c["fail_reason"] = "direct-only stop: " + c["direct_stop"]
            elif not c["check_valid"]: c["fail_reason"] = "no valid solution"
            elif not c["native_valid"]: c["fail_reason"] = "native Z unavailable" + (" (reconstructed passes)" if c[f"recon_ok_{tk}"] else "")
            elif c[f"native_sum_ok_{tk}"]: c["fail_reason"] = "stopping normalization (sum-normalized errors pass, node3 does not)"
            elif c["status"] and ("NUMERICAL" in c["status"] or "REDUCED" in c["status"]): c["fail_reason"] = "numerical: " + c["status"][:40]
            else: c["fail_reason"] = "accuracy (node3 and sum both above the threshold)"
            cells.append(c)
    keys = sorted({k for r in runs for k in r}); kc = list(cells[0].keys()) if cells else []
    for c in cells:
        for k in c:
            if k not in kc: kc.append(k)
    with open(os.path.join(OUT, "direct_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); [w.writerow(r) for r in runs]
    with open(os.path.join(OUT, "direct_cells.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=kc); w.writeheader(); [w.writerow(c) for c in cells]
    # summaries: counts and SGM_10 per configuration and solver, over the instances with all three
    summ = {}
    for cfg, hcs, hcl, thr in CONFIGS:
        cc = [c for c in cells if c["config"] == cfg]
        s = dict(n=len(cc), audit_ok=sum(bool(c["direct_ipm_audit"]) for c in cc), stops=sum(bool(c["direct_stop"]) for c in cc),
                 timeouts=sum(bool(c["time_limit_hit"]) for c in cc), native_available=sum(bool(c["native_valid"]) for c in cc),
                 verify_equal=sum(c["verify_log_equal"] is True for c in cc), cpu_fallback=sum(bool(c["cpu_fallback"]) for c in cc))
        for t in THR:
            s[f"solved_native_{t:.0e}"] = sum(bool(c[f"native_ok_{t:.0e}"]) for c in cc)
            s[f"solved_recon_{t:.0e}"] = sum(bool(c[f"recon_ok_{t:.0e}"]) for c in cc)
            s[f"solved_native_sum_{t:.0e}"] = sum(bool(c[f"native_sum_ok_{t:.0e}"]) for c in cc)

        if thr:
            both = [c for c in cc if c.get("hist_wall_s") is not None and c.get("lor_wall_s") is not None and c["wall_s"] is not None]
            if both:
                tk = f"{thr:.0e}"
                s["sgm_native"] = scoring.sgm([scoring.qualified_time(c["wall_s"], c[f"native_ok_{tk}"]) for c in both])
                s["sgm_recon"] = scoring.sgm([scoring.qualified_time(c["wall_s"], c[f"recon_ok_{tk}"]) for c in both])
                s["sgm_hist"] = scoring.sgm([c["hist_time"] for c in both]); s["sgm_lor"] = scoring.sgm([c["lor_time"] for c in both])
                s["hist_solved"] = sum(bool(c["hist_ok"]) for c in both); s["lor_solved"] = sum(bool(c["lor_ok"]) for c in both)
                s["sgm_n"] = len(both)
        else:   # view A, PLATO-style flags from node3 errors
            both = [c for c in cc if c.get("hist_wall_s") is not None and c.get("lor_wall_s") is not None and c["wall_s"] is not None]
            if both:
                f_n = [scoring.plato_flag(c["native_max_node3"] if c["native_valid"] else None, failed=not c["check_valid"] or bool(c["direct_stop"]), timed_out=c["time_limit_hit"]) for c in both]
                f_r = [scoring.plato_flag(c["recon_max_node3"], failed=not c["check_valid"] or bool(c["direct_stop"]), timed_out=c["time_limit_hit"]) for c in both]
                f_h = [c["hist_flag"] for c in both]; f_l = [c["lor_flag"] for c in both]
                s["sgm_native"] = scoring.sgm([scoring.plato_time(c["wall_s"], f) for c, f in zip(both, f_n)])
                s["sgm_recon"] = scoring.sgm([scoring.plato_time(c["wall_s"], f) for c, f in zip(both, f_r)])
                s["sgm_hist"] = scoring.sgm([c["hist_time"] for c in both]); s["sgm_lor"] = scoring.sgm([c["lor_time"] for c in both])
                s["flags_native"] = {k: f_n.count(k) for k in ("", "a", "f", "t")}; s["flags_lor"] = {k: f_l.count(k) for k in ("", "a", "f", "t")}
                s["flags_hist"] = {k: f_h.count(k) for k in ("", "a", "f", "t")}; s["sgm_n"] = len(both)
        summ[cfg] = s
    # a compact table per cell
    with open(os.path.join(OUT, "direct_tables.md"), "w") as f:
        f.write("| config | instance | wall s | status | engine audit | native Z | native max node3 | recon max node3 | hist max node3 | cuLoRADS max node3 | verify = timed |\n|---|---|---|---|---|---|---|---|---|---|---|\n")
        fe = lambda x: f"{x:.1e}" if isinstance(x, float) else "-"
        for c in cells:
            f.write(f"| {c['config']} | {c['instance']} | {c['wall_s']:.1f} | {c['status'] or c['direct_stop'] or '-'} | {'ok' if c['direct_ipm_audit'] else 'NO'} | "
                    f"{'yes' if c['native_valid'] else 'no: ' + (c['native_reason'] or '')[:60]} | {fe(c['native_max_node3'])} | {fe(c['recon_max_node3'])} | "
                    f"{fe(c.get('hist_max_node3'))} | {fe(c.get('lor_max_node3'))} | {c['verify_log_equal']} |\n")
    extra = {}
    for cfg, *_ in CONFIGS:
        cc = [c for c in cells if c["config"] == cfg]
        rs = {}
        for c in cc:
            if not c["native_valid"]:
                k = re.sub(r"block \d+", "block k", (c["native_reason"] or "?")).replace("native-Z unavailable: ", "").split(":")[0][:80]; rs[k] = rs.get(k, 0) + 1
        fr = {}
        for c in cc:
            if c["fail_reason"]: k = c["fail_reason"].split(":")[0]; fr[k] = fr.get(k, 0) + 1
        both = [c for c in cc if c["native_valid"] and c["check_valid"]]
        lg = lambda v: math.log10(v) if v and v > 0 else None
        d = [lg(c["native_max_node3"]) - lg(c["recon_max_node3"]) for c in both if lg(c["native_max_node3"]) is not None and lg(c["recon_max_node3"]) is not None]
        extra[cfg] = dict(native_unavailable_reasons=rs, fail_reasons=fr,
                          native_over_recon_log10_median=(statistics.median(d) if d else None), native_over_recon_log10_max=(max(d) if d else None),
                          native_err3_dominates=sum(1 for c in both if c["native_err3"] is not None and abs(c["native_err3"] - c["native_max_node3"]) <= 1e-300 + 1e-12 * abs(c["native_max_node3"])),
                          native_err4_gt_recon_err4=sum(1 for c in both if (c["native_err4"] or 0) > (c["recon_err4"] or 0)), n_both=len(both),
                          hist_engines={e: sum(1 for c in cc if c["hist_engine"] == e) for e in sorted({c["hist_engine"] for c in cc})},
                          gpumem_used_mib_max=max((c["gpumem_used_mib"] or 0) for c in cc) if cc else None,
                          rss_gb_max=max((c["max_rss_kb"] or 0) for c in cc) / 1e6 if cc else None,
                          wall_total_s=sum((c["wall_s"] or 0) for c in cc))
    json.dump(dict(runs_dir=RUNS, checks_dir=CHECKS, instances=len(insts), summary=summ, extra=extra), open(os.path.join(OUT, "direct_summary.json"), "w"), indent=1, default=str)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 4, figsize=(18, 4.4))
        for a, (cfg, *_r) in zip(ax, CONFIGS):
            cc = [c for c in cells if c["config"] == cfg and c["native_valid"] and c["recon_max_node3"]]
            a.loglog([c["recon_max_node3"] for c in cc], [c["native_max_node3"] for c in cc], "o", ms=4, color="#2a6db0")
            lo, hi = 1e-13, 1e1; a.plot([lo, hi], [lo, hi], "k:", lw=0.8)
            a.set_xlim(lo, hi); a.set_ylim(lo, hi); a.set_title(cfg); a.set_xlabel("max |node3|, Z := C - A*(y)"); a.set_ylabel("max |node3|, native Z")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, "native_vs_reconstructed.png"), dpi=130); plt.close(fig)
        fig, ax = plt.subplots(1, 4, figsize=(18, 4.4))
        for a, (cfg, *_r) in zip(ax, CONFIGS):
            cc = [c for c in cells if c["config"] == cfg and c.get("hist_wall_s")]
            a.loglog([c["hist_wall_s"] for c in cc], [c["wall_s"] for c in cc], "o", ms=4, color="#b0402a")
            a.plot([0.1, 1e4], [0.1, 1e4], "k:", lw=0.8); a.set_xlim(0.1, 1e4); a.set_ylim(0.1, 1e4)
            a.set_title(cfg); a.set_xlabel("historical cuSKY wall s"); a.set_ylabel("direct-only cuSKY wall s")
        fig.tight_layout(); fig.savefig(os.path.join(OUT, "time_direct_vs_historical.png"), dpi=130); plt.close(fig)
    except Exception as ex:   # (plots are optional)
        print("plots skipped:", ex)
    print(json.dumps(summ, indent=1, default=str)[:3000])
    print(json.dumps(extra, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
