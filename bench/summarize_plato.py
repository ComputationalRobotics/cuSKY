#!/usr/bin/env python3
"""Summary of the H200 PLATO campaign (results/plato_h200/<variant>/r<k>/<name>.log): per instance the median time,
status, iterations and largest DIMACS error of each variant, next to the PLATO page's BRISK time and its fastest
accurate code (a result flagged "a", "f", "m" or "t" on the page is not accurate). Writes summary.md and summary.csv in
results/plato_h200/. Shifted geometric means as on the page (shift 10 s): over the instances every variant solved.
usage: summarize_plato.py [results dir]   (run on a compute node)"""
import csv, glob, math, os, re, statistics, sys
R = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/plato_h200")
PI = "/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/analysis/per_instance.csv"
CAMP = "/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/runs/fac"
PAGE_CODES = ["BRISK", "COPT", "CSDP", "MOSEK", "SDPA", "SDPT3", "SeDuMi", "cuLoRADS", "COPTPUB"]
def parse(path):
    try: t = open(path, errors="replace").read()
    except OSError: return None
    g = lambda pat: (re.search(pat, t, re.M).group(1) if re.search(pat, t, re.M) else None)
    st = g(r"^\s*Status:\s+([A-Z][A-Z ]+[A-Z])") or g(r"^status: ([A-Z][A-Z ]+[A-Z])")
    tot = g(r"^\s*Time:\s+([\d.]+) s") or g(r"^time: total ([\d.]+)s")
    dm = g(r"^\s*DIMACS errors:\s+(.*)$")
    err = None
    if dm:
        vals = [float(x) for x in re.findall(r"[-+]?\d\.\d+e[-+]\d+", dm)]
        err = max(abs(v) for v in vals) if vals else None
    its = g(r"iterations: (\d+)")
    pobj = g(r"primal obj <C,X> = (\S+)") or g(r"primal objective (\S+)")
    return dict(status=st, time=float(tot) if tot else None, err=err, its=its, pobj=float(pobj) if pobj else None)
allv = sorted(d for d in os.listdir(R) if os.path.isdir(os.path.join(R, d)) and glob.glob(os.path.join(R, d, "r1", "*.log")))
MAIN = [v for v in ("ref", "s2", "best", "best2", "best2s") if v in allv]   # the unchanged-policy variants, every instance
POLICY = [v for v in allv if v not in MAIN]                        # policy experiments on a few instances
variants = MAIN + POLICY
names = sorted({os.path.basename(f)[:-4] for v in variants for f in glob.glob(os.path.join(R, v, "r*", "*.log"))})
page = {}
with open(PI) as f:
    for row in csv.DictReader(f): page[row["file"]] = row
def page_time(row, code):
    v = (row or {}).get("page_" + code, "")
    m = re.match(r"^(\d+(?:\.\d+)?)$", v.strip())
    return float(m.group(1)) if m else None
rows = []
for n in names:
    r = {"name": n}
    for v in variants:
        runs = [parse(p) for p in sorted(glob.glob(os.path.join(R, v, "r*", n + ".log")))]
        runs = [x for x in runs if x and x["time"] is not None]
        if not runs: continue
        r[v] = dict(time=statistics.median(x["time"] for x in runs), status=runs[0]["status"], err=runs[0]["err"],
                    its=runs[0]["its"], pobj=runs[0]["pobj"], nrun=len(runs))
    pr = page.get(n)
    r["page_BRISK"] = page_time(pr, "BRISK")
    best = None
    for c in PAGE_CODES:
        t = page_time(pr, c)
        if t is not None and (best is None or t < best[1]): best = (c, t)
    r["page_best"] = best
    rows.append(r)
def short(st):
    return {"OPTIMAL": "OPT", "SOLVED TO REDUCED ACCURACY": "RED", "NUMERICAL DIFFICULTIES": "ND"}.get(st or "", (st or "?")[:8])
order = sorted(rows, key=lambda r: -(r.get("ref", {}).get("time") or 0))
with open(os.path.join(R, "summary.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["instance"] + [f"{v}_{k}" for v in variants for k in ("time", "status", "err", "its", "runs")] + ["page_BRISK", "page_best_code", "page_best_time"])
    for r in order:
        w.writerow([r["name"]] + [r.get(v, {}).get(k, "") for v in variants for k in ("time", "status", "err", "its", "nrun")]
                   + [r["page_BRISK"] or "", (r["page_best"] or ("", ""))[0], (r["page_best"] or ("", ""))[1]])
L = []
L.append("| instance | " + " | ".join(f"{v} s" for v in variants) + " | status (" + ", ".join(variants) + ") | max DIMACS (" + ", ".join(variants) + ") | page BRISK s | page fastest accurate |")
L.append("|---" * (len(variants) * 1 + 4) + "|")
for r in order:
    ts = " | ".join(f"{r[v]['time']:.1f}" if v in r else "—" for v in variants)
    sts = ", ".join(short(r[v]["status"]) if v in r else "—" for v in variants)
    es = ", ".join(f"{r[v]['err']:.1e}" if v in r and r[v]["err"] is not None else "—" for v in variants)
    pb = f"{r['page_BRISK']:.0f}" if r["page_BRISK"] is not None else "—"
    pf = f"{r['page_best'][0]} {r['page_best'][1]:.0f}" if r["page_best"] else "—"
    L.append(f"| {r['name']} | {ts} | {sts} | {es} | {pb} | {pf} |")
def sgm(ts, shift=10.0):
    return math.exp(sum(math.log(t + shift) for t in ts) / len(ts)) - shift
both = [r for r in rows if all(v in r for v in MAIN)]
L.append("")
L.append(f"Instances with every variant: {len(both)} of {len(rows)}.")
for v in MAIN:
    ts = [r[v]["time"] for r in both]
    L.append(f"- {v}: sum {sum(ts):.1f} s, shifted geometric mean (shift 10 s) {sgm(ts):.2f} s, statuses: "
             + ", ".join(f"{s} {sum(1 for r in rows if v in r and short(r[v]['status']) == s)}" for s in ("OPT", "RED", "ND")))
if "ref" in variants:
    for v in MAIN:
        if v == "ref": continue
        same = sum(1 for r in both if r[v]["status"] == r["ref"]["status"])
        objbad = [r["name"] for r in both if r[v]["pobj"] is not None and r["ref"]["pobj"] is not None
                  and abs(r[v]["pobj"] - r["ref"]["pobj"]) / max(1.0, abs(r["ref"]["pobj"])) > max(1e-4, 100 * max(r[v]["err"] or 0, r["ref"]["err"] or 0))]
        L.append(f"- {v} against ref: same status on {same} of {len(both)}; objectives differing beyond the errors: {objbad or 'none'}")
for v in POLICY:
    pr = [r for r in rows if v in r]
    L.append(f"- policy experiment {v}: " + "; ".join(f"{r['name']} {r[v]['time']:.1f} s ({short(r[v]['status'])}, best {r['best']['time']:.1f} s)" if "best" in r else f"{r['name']} {r[v]['time']:.1f} s" for r in pr))
open(os.path.join(R, "summary.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[-(len(variants) * 2 + 2):]))
