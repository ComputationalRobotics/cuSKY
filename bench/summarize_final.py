#!/usr/bin/env python3
"""Summary of the final PLATO campaign (bench/plato_h200_final.sh; results/plato_h200_final/<variant>/r<k>/<name>.log).

Pairs: ref8 / cand8 at BRISK's default tolerance (1e-8) and ref6 / cand6 at -acc low (1e-6); policy option mfg8 / mfg6.
Per instance and variant: the median of the runs' times (every run's status is checked to be the same: the runs are
deterministic, a difference is reported), the status, iterations, largest DIMACS error and objective of the first run.
Per pair: sums, shifted geometric means (shift 10 s, as the PLATO page) over the instances both variants solved to the
pair's accuracy (OPTIMAL, or REDUCED where BRISK's own class counts it, reported separately), the same-status count,
objective agreement, and the spread of the repeated runs (max/min) to show how quiet the node was.
Writes summary_final.md and summary_final.csv in the results directory.
usage: summarize_final.py [results dir]   (run on a compute node)"""
import csv, glob, json, math, os, re, statistics, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/plato_h200_final")
PAIRS = [("ref8", "cand8", "1e-8 (BRISK's default)"), ("ref6", "cand6", "1e-6 (-acc low)")]
POLICY = [("mfg8", "cand8", "ref8"), ("mfg6", "cand6", "ref6")]
ST = {"OPTIMAL": "OPT", "SOLVED TO REDUCED ACCURACY": "RED", "NUMERICAL DIFFICULTIES": "ND"}
# the PLATO page (other machines: indicative only); a page result flagged "a", "f", "m" or "t" is not accurate
PI = "/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/analysis/per_instance.csv"
PAGE_CODES = ["BRISK", "COPT", "CSDP", "MOSEK", "SDPA", "SDPT3", "SeDuMi", "cuLoRADS", "COPTPUB"]
try: PAGE = {row["file"]: row for row in csv.DictReader(open(PI))}
except OSError: PAGE = {}
def page_time(n, code):
    m = re.match(r"^(\d+(?:\.\d+)?)$", (PAGE.get(n) or {}).get("page_" + code, "").strip())
    return float(m.group(1)) if m else None
def page_best(n):
    best = None
    for c in PAGE_CODES:
        t = page_time(n, c)
        if t is not None and (best is None or t < best[1]): best = (c, t)
    return best
def parse(path):
    try: t = open(path, errors="replace").read()
    except OSError: return None
    g = lambda pat: (re.search(pat, t, re.M).group(1) if re.search(pat, t, re.M) else None)
    st = g(r"^\s*Status:\s+([A-Z][A-Z ]+[A-Z])") or g(r"^status: ([A-Z][A-Z ]+[A-Z])")
    tot = g(r"^time: total ([\d.]+)s") or g(r"^\s*Time:\s+([\d.]+) s")
    dm = g(r"^\s*DIMACS errors:\s+(.*)$")
    err = None
    if dm:
        vals = [float(x) for x in re.findall(r"[-+]?\d\.\d+e[-+]\d+", dm)]
        err = max(abs(v) for v in vals) if vals else None
    pobj = g(r"primal obj <C,X> = (\S+)") or g(r"primal objective (\S+)")
    return dict(status=st, time=float(tot) if tot else None, err=err, its=g(r"iterations: (\d+)"), pobj=float(pobj) if pobj else None)
variants = sorted(d for d in os.listdir(R) if os.path.isdir(os.path.join(R, d)) and glob.glob(os.path.join(R, d, "r1", "*.log")))
names = sorted({os.path.basename(f)[:-4] for v in variants for f in glob.glob(os.path.join(R, v, "r*", "*.log"))})
res, notes = {}, []
for n in names:
    for v in variants:
        runs = [x for x in (parse(p) for p in sorted(glob.glob(os.path.join(R, v, "r*", n + ".log")))) if x and x["time"] is not None]
        if not runs: continue
        if len({x["status"] for x in runs}) > 1: notes.append(f"{n} {v}: the runs' statuses differ: {[x['status'] for x in runs]}")
        ts = [x["time"] for x in runs]
        res[(n, v)] = dict(runs[0], time=statistics.median(ts), nrun=len(ts), spread=max(ts) / min(ts) if min(ts) > 0 else 1.0)
def sgm(ts, shift=10.0): return math.exp(sum(math.log(t + shift) for t in ts) / len(ts)) - shift
def err_checked(n, v):   # the largest DIMACS error recomputed on the original data (check/<v>/<n>.json), else the log's
    try: return json.load(open(os.path.join(R, "check", v, n + ".json")))["max_abs_Z_from_y"], True
    except (OSError, KeyError, ValueError): return res[(n, v)]["err"], False
L = [f"# The final PLATO campaign: {R}", ""]
rows_csv = []
for a, b, label in PAIRS:
    both = [n for n in names if (n, a) in res and (n, b) in res]
    if not both: continue
    L += [f"## {label}: {a} against {b} ({len(both)} instances with both)", ""]
    ta = [res[(n, a)]["time"] for n in both]; tb = [res[(n, b)]["time"] for n in both]
    L.append(f"- sum: {a} {sum(ta):.1f} s, {b} {sum(tb):.1f} s ({sum(ta) / sum(tb):.2f}x)")
    L.append(f"- shifted geometric mean (10 s): {a} {sgm(ta):.2f} s, {b} {sgm(tb):.2f} s ({sgm(ta) / sgm(tb):.2f}x)")
    for v in (a, b):
        L.append(f"- {v} statuses: " + ", ".join(f"{s} {sum(1 for n in both if ST.get(res[(n, v)]['status'], '?') == s)}" for s in ("OPT", "RED", "ND")))
    same = [n for n in both if res[(n, a)]["status"] == res[(n, b)]["status"]]
    better = [n for n in both if n not in same and ["ND", "RED", "OPT"].index(ST.get(res[(n, b)]["status"], "ND")) > ["ND", "RED", "OPT"].index(ST.get(res[(n, a)]["status"], "ND"))]
    worse = [n for n in both if n not in same and n not in better]
    L.append(f"- {b} against {a}: same status on {len(same)}; better on {better or 'none'}; worse on {worse or 'none'}")
    objbad = [n for n in both if res[(n, a)]["pobj"] is not None and res[(n, b)]["pobj"] is not None
              and abs(res[(n, a)]["pobj"] - res[(n, b)]["pobj"]) / max(1.0, abs(res[(n, a)]["pobj"])) > max(1e-4, 100 * max(res[(n, a)]["err"] or 0, res[(n, b)]["err"] or 0))]
    L.append(f"- objectives differing beyond the errors: {objbad or 'none'}")
    sp = sorted(((res[(n, v)]["spread"], n, v) for n in both for v in (a, b) if res[(n, v)]["nrun"] > 1), reverse=True)[:6]
    L.append("- the largest spreads of repeated runs (max/min): " + ", ".join(f"{n} {v} {s:.2f}" for s, n, v in sp))
    L += ["", f"| instance | {a} s | {b} s | {a}/{b} | status ({a}, {b}) | max DIMACS ({a}, {b}) | runs |", "|---|---|---|---|---|---|---|"]
    for n in sorted(both, key=lambda n: -res[(n, a)]["time"]):
        x, y = res[(n, a)], res[(n, b)]
        L.append(f"| {n} | {x['time']:.1f} | {y['time']:.1f} | {x['time'] / max(y['time'], 1e-3):.2f}x | {ST.get(x['status'], x['status'])}, {ST.get(y['status'], y['status'])} | "
                 f"{x['err'] or float('nan'):.1e}, {y['err'] or float('nan'):.1e} | {x['nrun']}, {y['nrun']} |")
        rows_csv.append([label, n, x["time"], x["status"], x["err"], x["its"], x["nrun"], y["time"], y["status"], y["err"], y["its"], y["nrun"]])
    L.append("")
L += ["## Against the PLATO page (other machines: indicative only)", ""]
for a, b, label in PAIRS:
  for v in (b, a):   # the candidate, then BRISK itself on the same node for comparison
    fast, within, slow, nchk = [], [], [], 0
    for n in names:
        if (n, v) not in res: continue
        e, chk = err_checked(n, v)   # an accurate result: max DIMACS <= 1e-6, recomputed where checked
        if e is None or e > 1e-6: continue
        pb = page_best(n)
        if not pb: continue
        nchk += chk; t = res[(n, v)]["time"]
        (fast if t < pb[1] else within if t < 2 * pb[1] else slow).append((n, t, pb[0], pb[1]))
    if not (fast or within or slow): continue
    L.append(f"- {v} ({label}; results with max DIMACS <= 1e-6, recomputed on the original data for {nchk}, else the log's): "
             f"faster than the page's fastest accurate code on {len(fast)}, "
             f"within 2x on {len(within)}, more than 2x slower on {len(slow)} (of {len(fast) + len(within) + len(slow)})")
    if slow and v == b: L.append("  - more than 2x slower: " + ", ".join(f"{n} {t:.1f} s ({c} {pt:.0f} s)" for n, t, c, pt in sorted(slow, key=lambda x: -x[1] / x[3])))
L.append("")
for p, base, ref in POLICY:
    pr = [n for n in names if (n, p) in res]
    if not pr: continue
    L.append(f"- policy option {p} (against {base} and {ref}): " + "; ".join(
        f"{n} {res[(n, p)]['time']:.1f} s {ST.get(res[(n, p)]['status'], '?')} ({base} {res[(n, base)]['time']:.1f} s, {ref} {res[(n, ref)]['time']:.1f} s)"
        if (n, base) in res and (n, ref) in res else f"{n} {res[(n, p)]['time']:.1f} s" for n in pr))
    both = [n for n in names if (n, base) in res and (n, ref) in res]
    if both:   # the whole benchmark with the policy option where it applies (kept apart from the unchanged-policy result)
        tp = [res[(n, p)]["time"] if (n, p) in res else res[(n, base)]["time"] for n in both]; tr = [res[(n, ref)]["time"] for n in both]
        L.append(f"  - {base} with {p} on its {len(pr)} instances: sum {sum(tp):.1f} s ({sum(tr) / sum(tp):.2f}x against {ref}), "
                 f"shifted geometric mean {sgm(tp):.2f} s ({sgm(tr) / sgm(tp):.2f}x)")
if notes: L += ["", "Notes:"] + [f"- {x}" for x in notes]
open(os.path.join(R, "summary_final.md"), "w").write("\n".join(L) + "\n")
with open(os.path.join(R, "summary_final.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["accuracy", "instance", "ref_time", "ref_status", "ref_err", "ref_its", "ref_runs", "cand_time", "cand_status", "cand_err", "cand_its", "cand_runs"]); w.writerows(rows_csv)
print("\n".join(l for l in L if not l.startswith("|")))
