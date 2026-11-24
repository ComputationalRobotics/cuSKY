#!/usr/bin/env python3
"""The report's tables (markdown) from results/structured_direct_ipm/{cells.csv, runs.csv, summary.csv} and the ablation
logs (2026-11-23). Writes results/structured_direct_ipm/report_tables.md:
  1. PLATO75: qualified at 1e-4/1e-6/1e-8 under node3 and sum, A against B; SGM10 with the PLATO penalty; the common-feasible subset
  2. PLATO75: the instances where the structured path did anything (a chain found, the order taken, the GPU), and every cell
     whose outcome differs between the arms
  3. PushT and PushBox (research report only): per horizon and tolerance, status, time, iterations, max |DIMACS| in both normalizations
  4. the Newton-system time breakdown (assembly, Schur factorizations, solves, all sparse factorizations) and memory, A against B
  5. the ablations (PushT N = 10, 20, 50 at 1e-8)
usage: report_tables.py"""
import csv, glob, math, os, re, statistics
R = os.path.expanduser("~/cuSKY"); OUT = os.path.join(R, "results/structured_direct_ipm")
TOL = {"S4": "1e-4", "S6": "1e-6", "S8": "1e-8"}


def f(v):
    try: x = float(v); return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None


def b(v): return v == "True"
def fs(x, d=3): return "–" if x is None else (f"{x:.{d}g}" if abs(x) < 1e4 else f"{x:,.0f}")
def fe(x): return "–" if x is None else f"{x:.1e}"


cells = list(csv.DictReader(open(os.path.join(OUT, "cells.csv"))))
runs = list(csv.DictReader(open(os.path.join(OUT, "runs.csv"))))
summ = list(csv.DictReader(open(os.path.join(OUT, "summary.csv"))))
r1 = {(r["cfg"], r["name"]): r for r in runs if r["repeat"] == "r1"}
L = []
S = lambda st, t, a: next((s for s in summ if s["set"] == st and s["tol"] == t and s["arm"] == a), None)

L.append("## Table 1. PLATO75: qualified runs, SGM10 and the common-feasible subset (A = path off, B = CUSKY_STRUCT=1)\n")
L.append("| accuracy | node3 A | node3 B | sum A | sum B | SGM10 node3 A | SGM10 node3 B | SGM10 sum A | SGM10 sum B | both qualified (node3) | its SGM10 A | its SGM10 B | attempted A/B | ended normally A/B |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for t in TOL:
    a, bb = S("plato", t, "A"), S("plato", t, "B")
    if not a or not bb: continue
    L.append(f"| {TOL[t]} | {a['qualified_node3']} | {bb['qualified_node3']} | {a['qualified_sum']} | {bb['qualified_sum']} | {fs(f(a['sgm10_node3']))} | {fs(f(bb['sgm10_node3']))} | "
             f"{fs(f(a['sgm10_sum']))} | {fs(f(bb['sgm10_sum']))} | {bb['common_feasible_node3']} | {fs(f(a['common_feasible_sgm10_node3']))} | {fs(f(bb['common_feasible_sgm10_node3']))} | "
             f"{a['attempted']}/{bb['attempted']} | {a['ended_normally']}/{bb['ended_normally']} |")
L.append("\nSGM10: shifted geometric mean (s = 10 s) of the cells' median wall times, an unqualified attempted cell counted 10,800 s; seconds.\n")

L.append("## Table 2. PLATO75: where the structured path acted, and every cell whose outcome differs\n")
L.append("| instance | accuracy | chain found | structured order | GPU factorizations | A: status, time s, node3, sum | B: status, time s, node3, sum | same iterations |")
L.append("|---|---|---|---|---|---|---|---|")
for t in TOL:
    pa = {c["name"]: c for c in cells if c["set"] == "plato" and c["tol"] == t and c["arm"] == "A"}
    pb = {c["name"]: c for c in cells if c["set"] == "plato" and c["tol"] == t and c["arm"] == "B"}
    for n in sorted(pa):
        a, bb = pa[n], pb.get(n, {})
        acted = b(bb.get("struct_found")) or b(bb.get("order_taken")) or (f(bb.get("gpu_factorizations")) or 0) > 0
        differ = (a.get("status") != bb.get("status")) or (a.get("qualified_node3") != bb.get("qualified_node3")) or (a.get("qualified_sum") != bb.get("qualified_sum"))
        if not (acted or differ): continue
        L.append(f"| {n} | {TOL[t]} | {'yes' if b(bb.get('struct_found')) else 'no'} | {'taken' if b(bb.get('order_taken')) else 'no'} | {bb.get('gpu_factorizations') or 0} | "
                 f"{a.get('status')}, {fs(f(a.get('time_s')))}, {fe(f(a.get('max_node3')))}, {fe(f(a.get('max_sum')))} | {bb.get('status')}, {fs(f(bb.get('time_s')))}, {fe(f(bb.get('max_node3')))}, {fe(f(bb.get('max_sum')))} | "
                 f"{'yes' if a.get('iterations') == bb.get('iterations') else 'no'} |")
L.append("")

L.append("## Table 3. PushT and PushBox (research report only; never on the website)\n")
L.append("| problem | accuracy | A: status | A: time s | A: its | A: node3 | A: sum | B: status | B: time s | B: its | B: node3 | B: sum | speed-up A/B | B: order (flops) | B: GPU factorizations |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
traj = [c for c in cells if c["set"] == "traj"]
key = lambda n: (0 if n.startswith("PushT") else 1, int(n[-3:]))
for n in sorted({c["name"] for c in traj}, key=key):
    for t in TOL:
        a = next((c for c in traj if c["name"] == n and c["tol"] == t and c["arm"] == "A"), {})
        bb = next((c for c in traj if c["name"] == n and c["tol"] == t and c["arm"] == "B"), {})
        rb = r1.get((f"B_{t}", n), {})
        st = lambda c: ("not run" if not b(c.get("attempted")) else ("DIRECT-ONLY STOP (exit 17)" if b(c.get("direct_only_failure")) else (c.get("status") or f"exit {c.get('exit')}")))
        sp = (f(a.get("time_s")) / f(bb.get("time_s"))) if (b(a.get("ended_normally")) and b(bb.get("ended_normally")) and f(a.get("time_s")) and f(bb.get("time_s"))) else None
        order = (f"{'taken' if b(rb.get('order_taken')) else 'BRISK'} ({fe(f(rb.get('order_flops_structured')))} vs {fe(f(rb.get('order_flops_brisk')))})") if rb.get("order_flops_brisk") else "–"
        L.append(f"| {n} | {TOL[t]} | {st(a)} | {fs(f(a.get('time_s')))} | {a.get('iterations') or '–'} | {fe(f(a.get('max_node3')))} | {fe(f(a.get('max_sum')))} | "
                 f"{st(bb)} | {fs(f(bb.get('time_s')))} | {bb.get('iterations') or '–'} | {fe(f(bb.get('max_node3')))} | {fe(f(bb.get('max_sum')))} | {fs(sp, 2) if sp else '–'} | {order} | {rb.get('gpu_factorizations') or 0} |")
L.append("\nnode3 / sum: the independently recomputed max |DIMACS| (Z = C - A*(y)) of the verification run; time: the run's wall time (median of 3 under 60 s).\n")

L.append("## Table 4. Where the time goes (verification runs, seconds): A against B\n")
L.append("| problem | accuracy | arm | total | Schur assembly | chol/solve | Schur factorizations (calls) | Schur solves (calls) | all sparse factorizations (calls) | GPU factor kernels / upload | peak RSS GB | GPU peak MiB |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
for n in sorted({c["name"] for c in traj}, key=key):
    for t in ("S8",):
        for arm in "AB":
            r = r1.get((f"{arm}_{t}", n))
            if not r or r.get("state") != "completed": continue
            gk = f"{fs(f(r.get('gpu_kernels_s')))} / {fs(f(r.get('gpu_upload_s')))}" if r.get("gpu_kernels_s") else "–"
            L.append(f"| {n} | {TOL[t]} | {arm} | {fs(f(r.get('t_total')))} | {fs(f(r.get('t_schur_assembly')))} | {fs(f(r.get('t_chol_solve')))} | "
                     f"{fs(f(r.get('prof_schur_factor_s')))} ({r.get('prof_schur_factor_calls') or '–'}) | {fs(f(r.get('prof_schur_solve_s')))} ({r.get('prof_schur_solve_calls') or '–'}) | "
                     f"{fs(f(r.get('prof_schol_factor_s')))} ({r.get('prof_schol_factor_calls') or '–'}) | {gk} | {fs(f(r.get('peak_rss_gb')))} | {fs(f(r.get('gpumem_peak_mib')))} |")
L.append("")

ab = sorted(glob.glob(os.path.join(OUT, "ablations/*/*.log")))
if ab:
    L.append("## Table 5. Ablations (build d11, -tol 1e-8; one component switched off at a time)\n")
    L.append("| run | status | time s | its | Schur factorizations s (calls) | Schur solves s | GPU factorizations | GPU upload / kernels s | GPU solves s | products with M (GPU) | structured order |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in ab:
        t = open(p, errors="replace").read(); nm = os.path.basename(p)[:-4]
        g = lambda rx: (re.search(rx, t, re.M).group(1) if re.search(rx, t, re.M) else None)
        st = g(r"^\s*Status:\s+(.*?)(?:\s+\(DIMACS|$)"); tm = g(r"^\s*Time:\s+([0-9.]+) s"); its = g(r"Solve:.*?(\d+) iterations")
        sf = g(r"cuSKY profile: schur_factor\s+\d+ calls\s+([0-9.]+) s"); sfc = g(r"cuSKY profile: schur_factor\s+(\d+) calls"); ss = g(r"cuSKY profile: schur_solve\s+\d+ calls\s+([0-9.]+) s")
        gf = g(r"cuSKY sparse GPU: (\d+) factorizations on the GPU"); up = g(r"upload ([0-9.]+) s, kernels"); kn = g(r"kernels ([0-9.]+) s, download"); gs = g(r"\(\d+ right-hand sides\) ([0-9.]+) s")
        mv = g(r"; (\d+) products with M"); od = g(r"cuSKY structure: order (structured|BRISK's)")
        L.append(f"| {nm} | {st or '–'} | {tm or '–'} | {its or '–'} | {sf or '–'} ({sfc or '–'}) | {ss or '–'} | {gf or 0} | {up or '–'} / {kn or '–'} | {gs or '–'} | {mv or 0} | {od or '–'} |")
open(os.path.join(OUT, "report_tables.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
