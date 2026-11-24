#!/usr/bin/env python3
"""Log comparisons of the structured Direct-IPM campaign (2026-11-23), after removing times and host facts
(bench/compare_logs.py's cleaning, which also drops every "cuSKY ..." line):
  A against history: each A cell's log against the Direct-IPM campaign's log of the same configuration
    (results/plato75_direct_ipm_native_z/runs/Direct-S4/S6/S8/r1, build d4 = d8's solve; that campaign ran with
    --mem=240G, this one with 400G: BRISK scales a few limits with the memory) and, for the trajectory SDPs at 1e-8,
    against results/spot_horizons/runs/Direct-default (build d9, BRISK's default tolerance 1e-8, the same settings);
  B against A: the two arms of each cell.
Writes results/structured_direct_ipm/log_comparison.{csv,txt}.  usage: compare_ab.py"""
import csv, os, subprocess, sys
R = os.path.expanduser("~/cuSKY"); OUT = os.path.join(R, "results/structured_direct_ipm"); RUNS = os.path.join(OUT, "runs")
sys.path.insert(0, os.path.join(R, "bench"))
cmp_script = os.path.join(R, "bench/compare_logs.py")


import re, tempfile
DD = re.compile(r"-ddmaxn2 [0-9.e+]+")


def cmp(a, b, mask_dd=False):
    """identical (True/False, None if a file is missing) and the first difference; mask_dd: the double-double endgame's
    memory-scaled budget (-ddmaxn2, printed when that endgame is skipped) neutralized in both logs first"""
    if not (os.path.exists(a) and os.path.exists(b)): return None, "missing"
    if mask_dd:
        ta, tb = [tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) for _ in range(2)]
        for src, t in ((a, ta), (b, tb)):
            t.write(DD.sub("-ddmaxn2 <budget>", open(src, errors="replace").read())); t.close()
        a, b = ta.name, tb.name
    o = subprocess.run([sys.executable, "-I", cmp_script, a, b], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    if mask_dd: os.unlink(a); os.unlink(b)
    return o.startswith("identical"), o.splitlines()[0][:200] + (" | " + o.splitlines()[1][:160] if len(o.splitlines()) > 1 else "") + (" | " + o.splitlines()[2][:160] if len(o.splitlines()) > 2 else "")


rows = []
for setname, q in (("plato", "queue_plato.txt"), ("traj", "queue_traj.txt")):
    for ln in open(os.path.join(R, "bench/structured_direct_ipm", q)):
        cns, name, inp = ln.strip().split("|")
        tol = cns.split(",")[0].split("_")[1]
        a = os.path.join(RUNS, f"A_{tol}", name + ".log"); b = os.path.join(RUNS, f"B_{tol}", name + ".log")
        if setname == "plato": h = os.path.join(R, f"results/plato75_direct_ipm_native_z/runs/Direct-{tol}/r1", name + ".log")
        else: h = os.path.join(R, "results/spot_horizons/runs/Direct-default", name + ".log") if tol == "S8" else ""
        ha, hd = cmp(h, a) if h else (None, "no historical run")
        hm, hmd = cmp(h, a, mask_dd=True) if (h and ha is False) else (ha, hd)
        ab, bd = cmp(a, b)
        rows.append(dict(set=setname, name=name, tol=tol, a_vs_history=ha, a_vs_history_detail=hd, a_vs_history_dd_masked=hm, a_vs_history_dd_masked_detail=hmd, b_vs_a=ab, b_vs_a_detail=bd))
with open(os.path.join(OUT, "log_comparison.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); [w.writerow(r) for r in rows]
L = []
for s in ("plato", "traj"):
    rs = [r for r in rows if r["set"] == s]
    L.append(f"{s}: {len(rs)} cells; A vs history identical {sum(1 for r in rs if r['a_vs_history'] is True)}, differ {sum(1 for r in rs if r['a_vs_history'] is False)}, "
             f"not comparable {sum(1 for r in rs if r['a_vs_history'] is None)}; with the -ddmaxn2 budget masked identical {sum(1 for r in rs if r['a_vs_history_dd_masked'] is True)}, "
             f"differ {sum(1 for r in rs if r['a_vs_history_dd_masked'] is False)}; B vs A identical {sum(1 for r in rs if r['b_vs_a'] is True)}, differ {sum(1 for r in rs if r['b_vs_a'] is False)}, "
             f"missing {sum(1 for r in rs if r['b_vs_a'] is None)}")
L.append("\nA vs history, differing cells even with the -ddmaxn2 budget masked:")
L += [f"  {r['set']} {r['name']} {r['tol']}: {r['a_vs_history_dd_masked_detail']}" for r in rows if r["a_vs_history_dd_masked"] is False]
L.append("\nA vs history, cells differing only in the printed -ddmaxn2 budget (the jobs' memory: 240G then, 400G now):")
L += [f"  {r['set']} {r['name']} {r['tol']}" for r in rows if r["a_vs_history"] is False and r["a_vs_history_dd_masked"] is True]
L.append("\nB vs A, differing cells:")
L += [f"  {r['set']} {r['name']} {r['tol']}: {r['b_vs_a_detail'][:240]}" for r in rows if r["b_vs_a"] is False]
open(os.path.join(OUT, "log_comparison.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:3]))
