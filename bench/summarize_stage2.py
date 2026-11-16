#!/usr/bin/env python3
"""Stage 2 summary: per instance, medians over repeats of the wall time and of BRISK's split for the CPU reference
(ref), cuSKY with BRISK's mixed-precision rule (gpu) and cuSKY -mixed 0 (gpu64); statuses, iterations, max DIMACS
error (original data); cuSKY's device summary; the independent DIMACS check of gpu/r1 (tools/check_dimacs.py) when
the X, y, Z files are there. Writes <dir>/summary.csv and <dir>/summary.md.
usage: summarize_stage2.py <results dir> [--check]"""
import csv, glob, os, re, statistics, subprocess, sys
D = sys.argv[1].rstrip("/"); CHECK = "--check" in sys.argv
DATA = "/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp/sdpa"
def parse(path):
    t = open(path, errors="replace").read()
    g = lambda pat, d=None, f=str: (f(re.search(pat, t, re.M).group(1)) if re.search(pat, t, re.M) else d)
    r = dict(status=g(r"^status: ([A-Z][A-Z ]+[A-Z])"), its=g(r"iterations: (\d+)", None, int),
             m=g(r"^problem .*: m = (\d+)", None, int), total=g(r"^time: total ([\d.]+)s", None, float))
    mt = re.search(r"\| schur ([\d.]+)\s+chol/solve ([\d.]+)\s+dense ([\d.]+)\s+step ([\d.]+)\s+postsolve ([\d.]+)\s+setup ([\d.]+)\s+other ([\d.]+)", t)
    if mt: r.update(zip(("schur", "chol", "dense", "step", "post", "setup", "other"), map(float, mt.groups())))
    md = re.search(r"^  DIMACS errors: (.*)$", t, re.M)
    r["dimacs"] = max(abs(float(v)) for v in md.group(1).split()) if md else None
    e = path[:-4] + ".err"
    if os.path.exists(e):
        te = open(e, errors="replace").read()
        m1 = re.search(r"FP64 Cholesky (\d+) \((\d+) failed\) ([\d.]+) s, FP32 Cholesky (\d+) \((\d+) failed\) ([\d.]+) s", te)
        if m1: r.update(n64=int(m1.group(1)), t64=float(m1.group(3)), n32=int(m1.group(4)), t32=float(m1.group(6)))
        m2 = re.search(r"uploads (\d+) \(([\d.]+) GB, ([\d.]+) s, ([\d.]+) GB/s", te)
        if m2: r.update(up_gb=float(m2.group(2)), up_s=float(m2.group(3)), up_rate=float(m2.group(4)))
        m3 = re.search(r"peak device memory in use ([\d.]+) GB", te)
        if m3: r["peak_gb"] = float(m3.group(1))
        m4 = re.search(r"solves (\d+) calls / (\d+) columns ([\d.]+) s, products (\d+) calls / (\d+) columns ([\d.]+) s", te)
        if m4: r.update(t_solves=float(m4.group(3)), t_products=float(m4.group(6)))
        r["fallback"] = "does not fit" in te or "no CUDA device" in te
    return r
names = sorted({os.path.basename(p)[:-4] for p in glob.glob(f"{D}/ref/r*/*.log")})
rows = []
for n in names:
    row = dict(name=n)
    for v in ("ref", "gpu", "gpu64"):
        runs = [parse(p) for p in sorted(glob.glob(f"{D}/{v}/r*/{n}.log"))]
        runs = [x for x in runs if x.get("total")]
        if not runs: continue
        med = lambda k: statistics.median([x[k] for x in runs if x.get(k) is not None]) if any(x.get(k) is not None for x in runs) else None
        row[f"{v}_n"] = len(runs)
        for k in ("total", "chol", "schur", "dense", "step", "other", "t64", "t32", "up_s", "up_rate", "peak_gb", "t_solves", "t_products"):
            val = med(k)
            if val is not None: row[f"{v}_{k}"] = round(val, 3)
        row[f"{v}_min"] = min(x["total"] for x in runs); row[f"{v}_max"] = max(x["total"] for x in runs)
        row[f"{v}_status"] = "/".join(sorted({x["status"] or "?" for x in runs}))
        row[f"{v}_its"] = "/".join(str(i) for i in sorted({x["its"] for x in runs if x["its"] is not None}))
        row[f"{v}_dimacs"] = max(x["dimacs"] for x in runs if x["dimacs"] is not None) if any(x["dimacs"] is not None for x in runs) else None
        row["m"] = runs[0]["m"]
        if v != "ref": row[f"{v}_fallback"] = any(x.get("fallback") for x in runs)
    for v in ("gpu", "gpu64"):
        if row.get(f"{v}_total") and row.get("ref_total"): row[f"speedup_{v}"] = round(row["ref_total"] / row[f"{v}_total"], 2)
        if row.get(f"{v}_chol") and row.get("ref_chol"): row[f"chol_speedup_{v}"] = round(row["ref_chol"] / row[f"{v}_chol"], 1)
    if CHECK and os.path.exists(f"{D}/gpu/r1/{n}.X"):
        dat = f"{DATA}/{n}.dat-s" if os.path.exists(f"{DATA}/{n}.dat-s") else f"{DATA}/{n}.dat"
        out = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "check_dimacs.py"),
                              dat, f"{D}/gpu/r1/{n}", "--log", f"{D}/gpu/r1/{n}.log"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True).stdout.strip()
        mc = re.search(r"max \|DIMACS\| (\S+).*agrees (\S+)", out)
        if mc: row["check_max"] = float(mc.group(1)); row["check_agrees"] = mc.group(2)
    rows.append(row)
rows.sort(key=lambda r: -(r.get("ref_total") or 0))
keys = sorted({k for r in rows for k in r}, key=lambda k: (k != "name", k))
with open(f"{D}/summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
def f(x, p=1): return "" if x is None else (f"{x:.{p}f}" if isinstance(x, float) else str(x))
L = ["| instance | m | runs | CPU s | GPU s | speedup | GPU FP64 s | speedup | chol/solve CPU → GPU s | status (CPU, GPU, FP64) | its | max DIMACS CPU / GPU | check |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    st = r.get("ref_status", "?"); same = st == r.get("gpu_status") and st == r.get("gpu64_status", st)
    L.append(f"| {r['name']} | {r.get('m','')} | {r.get('ref_n','')} | {f(r.get('ref_total'))} | {f(r.get('gpu_total'))} | {f(r.get('speedup_gpu'),2)} | "
             f"{f(r.get('gpu64_total'))} | {f(r.get('speedup_gpu64'),2)} | {f(r.get('ref_chol'))} → {f(r.get('gpu_chol'))} | "
             f"{'same: ' + st if same else st + ', ' + str(r.get('gpu_status')) + ', ' + str(r.get('gpu64_status'))} | "
             f"{r.get('ref_its','')} / {r.get('gpu_its','')} / {r.get('gpu64_its','')} | "
             f"{'' if r.get('ref_dimacs') is None else format(r['ref_dimacs'], '.1e')} / {'' if r.get('gpu_dimacs') is None else format(r['gpu_dimacs'], '.1e')} | "
             f"{'' if r.get('check_max') is None else format(r['check_max'], '.1e') + (' ok' if r.get('check_agrees') == 'True' else ' ' + str(r.get('check_agrees')))} |")
tc = sum(r.get("ref_total") or 0 for r in rows); tg = sum(r.get("gpu_total") or 0 for r in rows); t6 = sum(r.get("gpu64_total") or 0 for r in rows)
L.append(f"\nSum of medians over {len(rows)} instances: CPU {tc:.1f} s, GPU {tg:.1f} s ({tc / max(tg, 1e-9):.2f}x), GPU FP64 {t6:.1f} s ({tc / max(t6, 1e-9):.2f}x).")
open(f"{D}/summary.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
