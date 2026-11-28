#!/usr/bin/env python3
"""cuSKY vs cuLoRADS on the 75 PLATO instances: the views, the per-instance table, the summary, the family grouping,
the largest margins, the special instances, determinism and dual-scale audits, and the machine-readable exports
(<dir>/analysis/).

Inputs: results/plato75/manifest.json; <dir>/runs_parsed.json (parse_runs.py); <dir>/checks/<config>/<instance>.json
(cuSKY: its verification run; S8D uses S8's, being the same deterministic computation, which is audited here) and
<dir>/checks/<config>/<instance>.r<k>.json (cuLoRADS: each timed run's own saved solution). <dir> = $PLATO75_DIR or
results/plato75.

Rules (bench/plato75/scoring.py; docs/BENCHMARK_PLATO75.md):
  * per run: the time (primary: the solver process's wall time, for cuLoRADS inside the container; also the solver's
    own reported time and the outer wall time incl. the container's start), the recomputed max |DIMACS| of its solution
  * a configuration has 1 run, or 3 when the first took < 60 s; its cell is the median run (by counted time)
  * views:  A  the selected cuSKY default vs L5, PLATO's flags from the recomputed errors (a > 1e-4, f > 1e-2 or failed,
               t time-out), f and t count 10,800 s, a counts its time (sensitivity: t counts 3,600 s)
            B  S4 vs L4, solved = ended normally and max |DIMACS| <= 1e-4; else 10,800 s
            C  S6 vs L6, 1e-6           D  S8D vs L8, 1e-8
    errors with node3's normalization (1 + max|b_i|, 1 + max|C_ij|: "official"); every view also with BRISK's and
    cuLoRADS's printed normalization (1 + sum|b_i|, 1 + sum|C_ij|: "sum"), labelled as the alternative
  * SGM10 over the instances that have results for both solvers; ratios as PLATO's (1 = fastest)
usage: analyze.py   (environment: PLATO75_DIR, PLATO75_CHECKS, PLATO75_OUT, PLATO75_ERR6, PLATO75_WALL_LIMIT_S, PLATO75_CUSKY_D, PLATO75_CUSKY_DEFAULT, PLATO75_REF_DIR)"""
import collections, csv, json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scoring as S

HOME = os.path.join(os.path.dirname(__file__), "../../results/plato75")
R = os.environ.get("PLATO75_DIR", HOME)
CHK = os.environ.get("PLATO75_CHECKS", os.path.join(R, "checks"))   # the final analysis reads checks_final/ (one checker version)
A = os.environ.get("PLATO75_OUT", os.path.join(R, "analysis")); os.makedirs(A, exist_ok=True)
# PLATO75_ERR6=in_cone (a sensitivity check, not the protocol): err6 counts towards max |DIMACS| only when X and Z are in
# the cone to the eigensolver's rounding (node3 defines err6 only when err2 = err4 = 0). The default, "always", is the
# protocol: the maximum of all six errors.
ERR6 = os.environ.get("PLATO75_ERR6", "always")
assert ERR6 in ("always", "in_cone"), ERR6
WALL_LIMIT = float(os.environ.get("PLATO75_WALL_LIMIT_S", "4500"))
man = json.load(open(os.path.join(HOME, "manifest.json")))
runs = json.load(open(os.path.join(R, "runs_parsed.json"))) if os.path.exists(os.path.join(R, "runs_parsed.json")) else []
REF = os.environ.get("PLATO75_REF_DIR")
DEFAULT = os.environ.get("PLATO75_CUSKY_DEFAULT", "S8")
assert DEFAULT in ("S4", "S8")
if REF:
    with open(os.path.join(REF, "runs_parsed.json")) as f:
        runs.extend(r for r in json.load(f) if r["config"].startswith("L"))
NAMES = [m["file"] for m in man]
MAN = {m["file"]: m for m in man}
SOLVER_OF = {"S8": "cuSKY", "S6": "cuSKY", "S4": "cuSKY", "S8D": "cuSKY", "S8p": "cuSKY",
             "L5": "cuLoRADS", "L4": "cuLoRADS", "L6": "cuLoRADS", "L8": "cuLoRADS"}
CHECK_CFG = {} if os.path.isdir(os.path.join(CHK, "S8D")) else {"S8D": "S8"}       # S8D re-runs S8 (deterministic) paired with L8 on one GPU; its solution is S8's
# PLATO75_CUSKY_D: cuSKY's configuration in view D (default S8D; S8 when its 1e-8 runs are S8's, as in plato75_current)
CUSKY_D = os.environ.get("PLATO75_CUSKY_D", "S8D")
assert CUSKY_D in ("S8D", "S8"), CUSKY_D
# view key, title, cuSKY config, cuLoRADS config, threshold (None: PLATO-style flags), normalization
VIEWS = [("A", "PLATO-style (each solver's default)", DEFAULT, "L5", None, "official"),
         ("B", "accuracy-qualified at 1e-4", "S4", "L4", 1e-4, "official"),
         ("C", "accuracy-qualified at 1e-6", "S6", "L6", 1e-6, "official"),
         ("D", "accuracy-qualified at 1e-8", CUSKY_D, "L8", 1e-8, "official"),
         ("A_sum", "PLATO-style, sum-normalized errors (alternative)", DEFAULT, "L5", None, "sum"),
         ("B_sum", "1e-4, sum-normalized errors (alternative)", "S4", "L4", 1e-4, "sum"),
         ("C_sum", "1e-6, sum-normalized errors (alternative)", "S6", "L6", 1e-6, "sum"),
         ("D_sum", "1e-8, sum-normalized errors (alternative)", CUSKY_D, "L8", 1e-8, "sum")]
TIMEKEYS = {"primary": "inner_wall_s", "reported": "solver_time_s", "outer": "wall_s"}
SPECIAL = ["theta123", "theta102", "G60_mb", "G60mc", "NH3_1-A1_STO-6GN10r16g1T2_5", "NH4+.1A1.STO6GN.r18", "biomedP", "diamond_patch"]

# --- families (00README of plato.asu.edu/ftp/sdp and the DIMACS/Kocvara sources)
FAM = {}
for n in ["G40_mb", "G48_mb", "G48mc", "G55mc", "G59mc", "G60_mb", "G60mc", "torusg3-15", "biomedP", "rendl1_2000_1e-6"]: FAM[n] = "max-cut / bisection"
for n in ["1dc.1024", "1et.2048", "1tc.2048", "1zc.1024", "theta12", "theta102", "theta123", "hamming_8_3_4", "hamming_9_5_6"]: FAM[n] = "stable set / theta"
for n in NAMES:
    if any(n.startswith(p) for p in ("AlH", "BH2", "CH2", "H3O", "NH2", "NH3", "NH4")): FAM[n] = "quantum chemistry"
for n in ["biggs", "broyden25", "chs_5000", "ros_2000", "neu1", "neu1g", "neu2", "neu2c", "neu2g", "neu3", "neu3g", "rabmo", "reimer5", "rose15",
          "taha1a", "taha1b", "taha1c", "e_moment_quadknap_17_100_0.5_2_2", "e_moment_stable_17_0.5_2_2", "spar060-020-1_LS", "Bex2_1_5",
          "Bst_jcbpaf2", "cnhil10", "cphil12"]: FAM[n] = "polynomial / SOS / moment"
for n in ["trto4", "trto5", "vibra4", "vibra5", "buck5", "shmup4", "shmup5", "mater-6"]: FAM[n] = "structural design"
for n in ["diamond_patch", "tiger_texture", "hand", "foot", "cancer_100", "checker_1.5", "ice_2.0", "p_auss2_3.0"]: FAM[n] = "image partitioning"
for n in ["swissroll", "inc_1200", "sensor_1000", "yalsdp"]: FAM[n] = "embedding / localization / other"
for n in ["neosfbr25", "neosfbr30e8"]: FAM[n] = "QAP relaxation"
for n in ["fap09"]: FAM[n] = "frequency assignment"
for n in ["prob_2_4_0", "prob_2_4_1"]: FAM[n] = "hard SDP generator"
for n in NAMES: FAM.setdefault(n, "other")

by = collections.defaultdict(list)
for r in runs: by[(r["config"], r["instance"])].append(r)
_cache = {}


def load_check(cfg, name, rep=None):
    check_dir = os.path.join(REF, "checks") if REF and cfg.startswith("L") else CHK
    p = os.path.join(check_dir, CHECK_CFG.get(cfg, cfg), f"{name}.json" if rep is None else f"{name}.{rep}.json")
    if p not in _cache:
        try: _cache[p] = json.load(open(p))
        except (OSError, ValueError): _cache[p] = None
    return _cache[p]


def run_check(cfg, r):
    return load_check(cfg, r["instance"]) if SOLVER_OF[cfg] == "cuSKY" else load_check(cfg, r["instance"], r["repeat"])


def ref_obj(name):
    try: return float(MAN[name]["our_brisk_pobj"])
    except (KeyError, TypeError, ValueError): return None


def obj_err(c, name):
    """|<C,X> - ref| / (1 + |ref|), ref = BRISK 1.6.5's objective on the same file (manifest; agrees with MOSEK/COPT up to
    sign on 66 instances to 1e-6). A diagnostic, not a qualification rule."""
    r = ref_obj(name)
    if not c or not c.get("valid") or c.get("CX") is None or r is None: return None
    return abs(c["CX"] - r) / (1 + abs(r))


def run_err(c, norm):
    if not c or not c.get("valid"): return None
    if ERR6 == "in_cone":
        e = c.get("dimacs_node3", c["dimacs"]) if norm == "official" else c["dimacs_brisk_norm"]
        in_cone = max(0.0, -c["lmin_X"]) <= c["eig_rounding_X"] and max(0.0, -c["lmin_Z"]) <= c["eig_rounding_Z"]
        return max(e[0], e[1], e[3], abs(e[4]), abs(e[5]) if in_cone else 0.0)
    return c.get("max_abs_dimacs_node3", c["max_abs_dimacs"]) if norm == "official" else c["max_abs_dimacs_brisk_norm"]


def timed_out(r):
    return bool(r.get("time_limit_hit")) or r.get("wall_s") is None or r["wall_s"] >= WALL_LIMIT - 1


def failed(cfg, r):
    """the run produced no usable answer: crashed / killed, or (cuSKY) declared a feasible problem infeasible"""
    if r.get("exit") is None: return True
    if SOLVER_OF[cfg] == "cuSKY": return r["exit"] not in (0, 10, 13, 14, 15)
    return r["exit"] != 0 or r.get("status") != "Problem Solved"


def ended_normally(cfg, r):
    return not timed_out(r) and not failed(cfg, r)


def cell(cfg, name, view_thr, norm, timekey="inner_wall_s", timeout_pen=S.PENALTY):
    rs = [r for r in by.get((cfg, name), []) if r["repeat"] in ("r1", "r2", "r3")]
    if not rs: return None
    per = []
    for r in rs:
        c = run_check(cfg, r); e = run_err(c, norm)
        t = r.get(timekey) if r.get(timekey) is not None else r.get("wall_s")
        if view_thr is None:
            fl = S.plato_flag(e, failed=failed(cfg, r) or e is None, timed_out=timed_out(r))
            counted = S.plato_time(t, fl, timeout_penalty=timeout_pen)
        else:
            ok = S.qualified(e, view_thr, ended_normally(cfg, r)); fl = "ok" if ok else ("t" if timed_out(r) else "unsolved")
            counted = S.qualified_time(t, ok)
        per.append(dict(run=r, err=e, flag=fl, counted=counted, t=t, check=c))
    per.sort(key=lambda x: (x["counted"], x["t"] if x["t"] is not None else 1e18))
    med = per[len(per) // 2]                                  # 1 or 3 runs: the median run
    rr = med["run"]; ck = med["check"] or {}
    def peak(key):
        return max((x["run"][key] for x in per if x["run"].get(key) is not None), default=None)

    return dict(time=med["counted"], raw_time=med["t"], runs=len(per), flag=med["flag"], flags=[x["flag"] for x in per],
                err=med["err"], errs=[x["err"] for x in per], repeat=rr["repeat"],
                outer_wall=rr.get("wall_s"), inner_wall=rr.get("inner_wall_s"), solver_time=rr.get("solver_time_s"),
                gpumem_mib=peak("gpumem_used_mib"), rss_kb=peak("max_rss_kb"),
                status=rr.get("status"), exit=rr.get("exit"), iterations=rr.get("iterations"), pobj=rr.get("pobj"), dobj=rr.get("dobj"),
                CX=ck.get("CX"), by=ck.get("by"), reported_errors=rr.get("reported_errors"), time_limit_hit=bool(rr.get("time_limit_hit")),
                dual_scale_consistent=(ck.get("dual_scale") or {}).get("consistent"), reopt_rounds=(ck.get("dual_scale") or {}).get("k"),
                obj_err=obj_err(med["check"], name), obj_errs=[obj_err(x["check"], name) for x in per])


def ok_flag(c, thr):
    return bool(c) and c["flag"] in (("", "a") if thr is None else ("ok",))


def view_summary(vk, title, sc, lc, thr, norm, rows):
    have = [x for x in rows if x["cusky"] and x["culorads"]]
    v = dict(key=vk, title=title, cusky_config=sc, culorads_config=lc, threshold=thr, normalization=norm, instances_with_both=len(have),
             instances_missing=[x["instance"] for x in rows if not (x["cusky"] and x["culorads"])])
    if not have: return v
    for side in ("cusky", "culorads"):
        ts = [x[side]["time"] for x in have]
        v[f"{side}_sgm10"] = S.sgm(ts); v[f"{side}_sum_counted_s"] = math.fsum(ts)
        v[f"{side}_sum_raw_s"] = math.fsum(x[side]["raw_time"] or 0 for x in have)
        v[f"{side}_flags"] = dict(collections.Counter(x[side]["flag"] for x in have))
        v[f"{side}_timeouts"] = sum(1 for x in have if x[side]["time_limit_hit"] or x[side]["flag"] == "t")
        memory = [x[side]["gpumem_mib"] for x in have if x[side]["gpumem_mib"] is not None]
        v[f"{side}_gpumem_max_mib"] = max(memory, default=None)
        v[f"{side}_gpumem_median_mib"] = statistics.median(memory) if memory else None
        v[f"{side}_sgm10_reported"] = S.sgm([x[f"{side}_reported"]["time"] for x in have])     # every view: the solvers' own times
        v[f"{side}_sum_reported_raw_s"] = math.fsum(x[f"{side}_reported"]["raw_time"] or 0 for x in have)
        if thr is None:
            v[f"{side}_sgm10_outer"] = S.sgm([x[f"{side}_outer"]["time"] for x in have])
            v[f"{side}_sgm10_timeout3600"] = S.sgm([x[f"{side}_t3600"]["time"] for x in have])
        else:
            v[f"{side}_solved"] = sum(1 for x in have if x[side]["flag"] == "ok")
    v["sgm_ratio"] = S.ratios({"cuSKY": v["cusky_sgm10"], "cuLoRADS": v["culorads_sgm10"]})
    v["winner_sgm10"] = min(v["sgm_ratio"], key=v["sgm_ratio"].get)
    for tk in (("reported", "outer", "timeout3600") if thr is None else ("reported",)):
        rat = S.ratios({"cuSKY": v[f"cusky_sgm10_{tk}"], "cuLoRADS": v[f"culorads_sgm10_{tk}"]}); v[f"sgm_ratio_{tk}"] = rat
    # speed-ups on the solvers' own reported times (start-up, reading and, for cuLoRADS, GPU transfer and final
    # evaluation excluded), instances both solved
    spr = sorted(((x["culorads_reported"]["raw_time"] / x["cusky_reported"]["raw_time"], x["instance"]) for x in have
                  if ok_flag(x["cusky_reported"], thr) and ok_flag(x["culorads_reported"], thr)
                  and x["cusky_reported"]["raw_time"] and x["culorads_reported"]["raw_time"]))
    v["reported_speedup_instances"] = len(spr)
    v["reported_median_speedup_cusky_over_culorads"] = statistics.median([r for r, _ in spr]) if spr else None
    v["reported_culorads_faster"] = [dict(instance=n, ratio=1 / r) for r, n in spr if r < 1]
    v["reported_cusky_faster_count"] = sum(1 for r, _ in spr if r > 1)
    # speed-ups on raw times (no penalties): all instances where both ended normally / both qualified
    both_ok = [x for x in have if (x["cusky"]["flag"] in ("", "a", "ok")) and (x["culorads"]["flag"] in ("", "a", "ok"))]
    sp = [x["culorads"]["raw_time"] / x["cusky"]["raw_time"] for x in both_ok if x["cusky"]["raw_time"] and x["culorads"]["raw_time"]]
    v["speedup_instances"] = len(sp)
    v["median_speedup_cusky_over_culorads"] = statistics.median(sp) if sp else None
    v["cusky_faster_count"] = sum(1 for s in sp if s > 1); v["culorads_faster_count"] = sum(1 for s in sp if s < 1)
    # margins on counted times (penalties included)
    marg = sorted(((x["culorads"]["time"] / x["cusky"]["time"], x["instance"]) for x in have), reverse=True)
    v["top10_cusky_margin"] = [dict(instance=n, ratio=r) for r, n in marg[:10] if r > 1]
    v["top10_culorads_margin"] = [dict(instance=n, ratio=1 / r) for r, n in marg[::-1][:10] if r < 1]
    # margins on raw times where both solved (view A: both flags "" or "a"; B-D: both qualified): no penalty in the ratio
    mb = sorted(((x["culorads"]["raw_time"] / x["cusky"]["raw_time"], x["instance"]) for x in both_ok
                 if x["cusky"]["raw_time"] and x["culorads"]["raw_time"]), reverse=True)
    v["top10_cusky_margin_both_solved"] = [dict(instance=n, ratio=r) for r, n in mb[:10] if r > 1]
    v["top10_culorads_margin_both_solved"] = [dict(instance=n, ratio=1 / r) for r, n in mb[::-1][:10] if r < 1]
    fams = collections.defaultdict(list)
    for x in have: fams[FAM[x["instance"]]].append(x)
    v["families"] = {f: dict(n=len(xs), cusky_sgm10=S.sgm([x["cusky"]["time"] for x in xs]), culorads_sgm10=S.sgm([x["culorads"]["time"] for x in xs]),
                             cusky_wins=sum(1 for x in xs if x["cusky"]["time"] < x["culorads"]["time"]),
                             culorads_wins=sum(1 for x in xs if x["culorads"]["time"] < x["cusky"]["time"]))
                     for f, xs in sorted(fams.items())}
    ok = lambda c: c["flag"] in (("", "a") if thr is None else ("ok",))
    v["only_cusky_solved"] = [x["instance"] for x in have if ok(x["cusky"]) and not ok(x["culorads"])]
    v["only_culorads_solved"] = [x["instance"] for x in have if ok(x["culorads"]) and not ok(x["cusky"])]
    v["neither_solved"] = [x["instance"] for x in have if not ok(x["cusky"]) and not ok(x["culorads"])]
    # faster but markedly less accurate (both ended normally; the faster one's error >= 10x the slower one's and > 1e-6)
    fl = []
    for x in both_ok:
        a, b = x["cusky"], x["culorads"]
        if a["err"] is None or b["err"] is None or not a["raw_time"] or not b["raw_time"]: continue
        fast, slow, who = (a, b, "cuSKY") if a["raw_time"] < b["raw_time"] else (b, a, "cuLoRADS")
        if fast["err"] > 1e-6 and fast["err"] >= 10 * max(slow["err"], 1e-16):
            fl.append(dict(instance=x["instance"], faster=who, time_ratio=slow["raw_time"] / fast["raw_time"], err_faster=fast["err"], err_slower=slow["err"]))
    v["faster_but_less_accurate"] = sorted(fl, key=lambda d: -d["err_faster"] / max(d["err_slower"], 1e-16))
    return v


out = dict(generated_from=R, checks_from=CHK, wall_limit_s=WALL_LIMIT, views={}, instances=[], audits={})
if ERR6 != "always": out["err6_rule"] = ERR6   # (absent from the protocol's output)
rows_by_view = {}
for vk, title, sc, lc, thr, norm in VIEWS:
    rows = []
    for n in NAMES:
        x = dict(instance=n, cusky=cell(sc, n, thr, norm), culorads=cell(lc, n, thr, norm))
        for side, cfg in (("cusky", sc), ("culorads", lc)):
            x[f"{side}_reported"] = cell(cfg, n, thr, norm, timekey="solver_time_s")
            if thr is None:
                x[f"{side}_outer"] = cell(cfg, n, None, norm, timekey="wall_s")
                x[f"{side}_t3600"] = cell(cfg, n, None, norm, timeout_pen=S.PENALTY_ALT)
        rows.append(x)
    rows_by_view[vk] = rows
    out["views"][vk] = view_summary(vk, title, sc, lc, thr, norm, rows)

# --- sensitivity, a posteriori ("oracle"): each solver credited with its fastest configuration whose median run
# qualifies at the threshold (cuSKY S4/S6/S8/S8D, cuLoRADS L4/L5/L6/L8): what a user who knew the right tolerance
# setting in advance would get. Not a protocol (the choice uses the outcome); reported apart from views B-D.
ORACLE = {"cuSKY": ("S4", "S6", "S8", "S8D"), "cuLoRADS": ("L4", "L5", "L6", "L8")}
out["oracle"] = {}
for thr in (1e-4, 1e-6, 1e-8):
    for norm in ("official", "sum"):
        res, tot = {"cuSKY": [], "cuLoRADS": []}, 0
        for n in NAMES:
            best = {}
            for who, cfgs in ORACLE.items():
                cs = [c for c in (cell(cfg, n, thr, norm) for cfg in cfgs) if c]
                if cs: best[who] = min(cs, key=lambda c: c["time"])
            if len(best) == 2:
                tot += 1
                for who in best: res[who].append(best[who]["time"])
        key = f"{thr:g}_{norm}"
        if tot:
            out["oracle"][key] = dict(threshold=thr, normalization=norm, instances=tot,
                                      **{f"{w}_sgm10": S.sgm(ts) for w, ts in res.items()},
                                      **{f"{w}_solved": sum(1 for t in ts if t < S.PENALTY) for w, ts in res.items()})

# --- audits
det = []      # cuSKY determinism: every run of a configuration (and S8D against S8) must reach the same iterate
for n in NAMES:
    for cfgs in (("S8", "S8D"), ("S4",), ("S6",)):
        rs = [r for c in cfgs for r in by.get((c, n), [])]
        sig = {(r.get("iterations"), r.get("status"), None if r.get("pobj") is None else float(f'{r["pobj"]:.10g}')) for r in rs}
        if len(sig) > 1: det.append(dict(instance=n, configs=list(cfgs), signatures=sorted(map(str, sig))))
out["audits"]["cusky_determinism_mismatches"] = det
ds = collections.Counter()
for (cfg, n), rs in by.items():
    if SOLVER_OF.get(cfg) != "cuLoRADS": continue
    for r in rs:
        c = load_check(cfg, n, r["repeat"])
        ds[str(((c or {}).get("dual_scale") or {}).get("consistent"))] += 1
out["audits"]["culorads_dual_scale_consistency"] = dict(ds)
out["audits"]["runs_per_config"] = dict(collections.Counter(r["config"] for r in runs))
out["audits"]["gpu_hours_by_solver"] = {s: math.fsum((r.get("wall_s") or 0) for r in runs if SOLVER_OF.get(r["config"]) == s) / 3600 for s in ("cuSKY", "cuLoRADS")}
out["audits"]["nodes"] = dict(collections.Counter(r.get("node") for r in runs))
out["audits"]["instances_complete_all_views"] = sum(1 for n in NAMES if all(
    next(x for x in rows_by_view[vk] if x["instance"] == n)["cusky"] and next(x for x in rows_by_view[vk] if x["instance"] == n)["culorads"]
    for vk in ("A", "B", "C", "D")))

# --- structure vs relative speed (question 9): view A instances both solvers finished; Spearman rank correlations of
# log(cuLoRADS time / cuSKY time) with size and structure, and with the rank of cuLoRADS's factors relative to n
def spearman(x, y):
    import numpy as np
    def rk(a):
        a = np.asarray(a, float); o = np.argsort(a, kind="mergesort"); r = np.empty(len(a)); r[o] = np.arange(len(a))
        for v in np.unique(a):                                    # average ranks for ties
            idx = np.flatnonzero(a == v); r[idx] = r[idx].mean()
        return r
    if len(x) < 4: return None
    rx, ry = rk(x), rk(y)
    if rx.std() == 0 or ry.std() == 0: return None
    return float(np.corrcoef(rx, ry)[0, 1])


st = []
for x in rows_by_view["A"]:
    a, b = x["cusky"], x["culorads"]
    # speed only: both median runs ended by themselves within the limits (accuracy is the views' business)
    if not (a and b) or not a["raw_time"] or not b["raw_time"] or a["time_limit_hit"] or b["time_limit_hit"]: continue
    if a["exit"] not in (0, 10, 13, 14) or b["exit"] != 0 or b["status"] != "Problem Solved": continue
    m = MAN[x["instance"]]
    ck = load_check("L5", x["instance"], (b.get("repeat") or "r1"))
    ranks = (ck or {}).get("factor_ranks") or []
    rank_ratio = (max(ranks) / m["st_psd_max"]) if ranks and m.get("st_psd_max") else None
    st.append(dict(instance=x["instance"], family=FAM[x["instance"]], log10_ratio=math.log10(b["raw_time"] / a["raw_time"]), m=m.get("st_m"),
                   psd_max=m.get("st_psd_max"), psd_sum=m.get("st_psd_sum"), psd_blocks=m.get("st_psd_blocks"), lp_size=m.get("st_lp_size"),
                   nnz_A=m.get("st_nnz_A"), culorads_max_rank=max(ranks) if ranks else None, culorads_rank_ratio=rank_ratio,
                   m_over_psd_max=(m["st_m"] / m["st_psd_max"]) if m.get("st_psd_max") else None))
corr = {}
for k in ("m", "psd_max", "psd_sum", "psd_blocks", "lp_size", "nnz_A", "culorads_max_rank", "culorads_rank_ratio", "m_over_psd_max"):
    pts = [(s[k], s["log10_ratio"]) for s in st if s.get(k) is not None]
    corr[k] = dict(n=len(pts), spearman=spearman([p[0] for p in pts], [p[1] for p in pts]) if pts else None)
out["structure"] = dict(note=f"log10(cuLoRADS time / cuSKY time) > 0: cuSKY faster; {DEFAULT} vs L5 primary times of the median runs, instances where both ended by themselves (any accuracy)",
                        instances=st, spearman=corr)

# --- where cuSKY's time goes (question 10): its own breakdown of the S8 runs (first run of each instance), summed
comp = collections.Counter(); per_inst = []
for n in NAMES:
    rs = sorted((r for r in by.get((DEFAULT, n), []) if r["repeat"] == "r1" and r.get("breakdown_s")), key=lambda r: r["repeat"])
    if not rs: continue
    bd = dict(rs[0]["breakdown_s"]); mf = rs[0].get("mf_first_s") or 0.0
    bd["matrix_free_first"] = mf; bd["other"] = max(0.0, bd["other"] - mf)
    bd["outside_solver"] = max(0.0, (rs[0].get("inner_wall_s") or 0) - bd["total"] - bd["read"])   # process start, CUDA, exit
    for k, v in bd.items():
        if k != "total": comp[k] += v
    per_inst.append(dict(instance=n, wall=rs[0].get("inner_wall_s"), **bd))
tot = math.fsum(comp.values())
out["cusky_breakdown"] = dict(note=f"{DEFAULT} first runs; seconds summed over instances; 'outside_solver' = process wall - (total + read): start-up, CUDA init, exit",
                              components={k: dict(seconds=v, share=v / tot if tot else None) for k, v in comp.most_common()},
                              instances=sorted(per_inst, key=lambda d: -(d["wall"] or 0)))

# --- the optional configuration S8p (reported apart; its runs write no solution: the solver's own errors are listed)
opt = []
for n in NAMES:
    rp = [r for r in by.get(("S8p", n), []) if r["repeat"] in ("r1", "r2", "r3")]
    r8 = [r for r in by.get(("S8", n), []) if r["repeat"] in ("r1", "r2", "r3")]
    if not rp: continue
    med = lambda rs: statistics.median([r.get("inner_wall_s") or r.get("wall_s") for r in rs]) if rs else None
    opt.append(dict(instance=n, S8_time=med(r8), S8p_time=med(rp), S8p_runs=len(rp), S8p_status=rp[0].get("status"), S8p_iterations=rp[0].get("iterations"),
                    S8p_pobj=rp[0].get("pobj"), S8p_reported_errors=rp[0].get("reported_errors"), S8_pobj=(r8[0].get("pobj") if r8 else None)))
out["optional_S8p"] = opt

# --- special instances: every view
out["special"] = {n: {vk: dict(cusky=next(x for x in rows_by_view[vk] if x["instance"] == n)["cusky"],
                               culorads=next(x for x in rows_by_view[vk] if x["instance"] == n)["culorads"]) for vk in ("A", "B", "C", "D")}
                  for n in SPECIAL}

# --- per-instance export (one row per instance, all views)
for n in NAMES:
    m = MAN[n]
    row = dict(instance=n, page_name=m["page_name"], family=FAM[n], m=m.get("st_m"), psd_max=m.get("st_psd_max"), psd_blocks=m.get("st_psd_blocks"),
               psd_sum=m.get("st_psd_sum"), lp_size=m.get("st_lp_size"), input_format=m.get("input_format"), manifest_status=m.get("status"),
               reference_objective_brisk=m.get("our_brisk_pobj"), reference_status=m.get("our_brisk_status"),
               reference_agreement=m.get("objective_agreement"))
    for vk in ("A", "B", "C", "D", "A_sum"):
        x = next(r for r in rows_by_view[vk] if r["instance"] == n)
        for side in ("cusky", "culorads"):
            c = x[side]
            if not c: continue
            pre = f"{vk}_{side}"
            row.update({f"{pre}_time": c["time"], f"{pre}_raw_time": c["raw_time"], f"{pre}_flag": c["flag"], f"{pre}_maxerr": c["err"],
                        f"{pre}_runs": c["runs"]})
            if vk in ("A", "B", "C", "D"):
                row.update({f"{pre}_outer_wall": c["outer_wall"], f"{pre}_solver_time": c["solver_time"], f"{pre}_gpumem_mib": c["gpumem_mib"],
                            f"{pre}_rss_kb": c["rss_kb"], f"{pre}_status": c["status"], f"{pre}_pobj": c["CX"] if c["CX"] is not None else c["pobj"],
                            f"{pre}_iterations": c["iterations"], f"{pre}_objerr": c["obj_err"]})
                if side == "culorads": row[f"{pre}_reopt_rounds"] = c["reopt_rounds"]
            # the solvers' own reported times (PLATO lists these): counted (10,800 when not solved) and raw, median by that time
            row[f"{pre}_reported_time"] = x[f"{side}_reported"]["time"] if x[f"{side}_reported"] else None
            row[f"{pre}_reported_raw_time"] = x[f"{side}_reported"]["raw_time"] if x[f"{side}_reported"] else None
    out["instances"].append(row)

json.dump(out, open(os.path.join(A, "plato75_analysis.json"), "w"), indent=1, default=lambda o: None)
keys = []
for r in out["instances"]:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(A, "plato75_per_instance.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, lineterminator="\n", fieldnames=keys); w.writeheader(); w.writerows(out["instances"])
# per-run export (every timed run with its check): the website's and the plots' raw material
with open(os.path.join(A, "plato75_runs.csv"), "w", newline="") as f:
    cols = ["config", "solver", "instance", "repeat", "node", "job", "gpu_uuid", "wall_s", "inner_wall_s", "solver_time_s", "exit", "status",
            "time_limit_hit", "iterations", "pobj", "dobj", "gpumem_used_mib", "max_rss_kb", "max_dimacs_official", "max_dimacs_sum", "check_valid",
            "reopt_rounds", "dual_scale_consistent", "obj_rel_err_vs_ref"]
    w = csv.writer(f, lineterminator="\n"); w.writerow(cols)
    for r in sorted(runs, key=lambda r: (r["instance"], r["config"], r["repeat"])):
        if r["repeat"] not in ("r1", "r2", "r3") or r["config"] not in SOLVER_OF: continue
        c = run_check(r["config"], r) if r["config"] != "S8p" else None
        w.writerow([r["config"], SOLVER_OF[r["config"]], r["instance"], r["repeat"], r.get("node"), r.get("job"), r.get("gpu_uuid"), r.get("wall_s"),
                    r.get("inner_wall_s"), r.get("solver_time_s"), r.get("exit"), r.get("status"), r.get("time_limit_hit"), r.get("iterations"),
                    r.get("pobj"), r.get("dobj"), r.get("gpumem_used_mib"), r.get("max_rss_kb"), run_err(c, "official"), run_err(c, "sum"),
                    (c or {}).get("valid"), ((c or {}).get("dual_scale") or {}).get("k"), ((c or {}).get("dual_scale") or {}).get("consistent"),
                    obj_err(c, r["instance"])])
for vk, v in out["views"].items():
    print(vk, v["title"], {k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items() if k in
          ("instances_with_both", "cusky_sgm10", "culorads_sgm10", "cusky_solved", "culorads_solved", "winner_sgm10", "cusky_flags", "culorads_flags")})
print("audits:", json.dumps(out["audits"], default=str)[:600])
