#!/usr/bin/env python3
"""The SPOT trajectory-optimization runs (bench/spot_trajopt, 2026-11-23): per instance the solver's status, time and
bound, and the fixed checker's six DIMACS errors in both normalizations (official node3: 1 + max|b_i|, 1 + max|C_ij|;
BRISK's sum: 1 + sum|b_i|, 1 + sum|C_ij|), with Z := C - A*(y) on every variable (the free variables' z_f must be 0:
in err4 and err6), and the alternative z_f := 0 (the free residual in err3). Writes <out>/cells.csv, summary.json and
tables.md.   usage: analyze.py [results dir]"""
import csv, json, os, re, statistics, sys

D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/spot_trajopt")
R = os.path.expanduser("~/cuSKY"); DATA = os.path.expanduser("~/SPOT_TrajOpt_SeDuMi")
Q = os.path.join(R, "bench/spot_trajopt/queue_main.txt"); OUT = os.path.join(D, "analysis"); os.makedirs(OUT, exist_ok=True)
man = {r["file"][:-4]: r for r in json.load(open(os.path.join(DATA, "manifest.json")))}
val = {r["case"]: r for r in json.load(open(os.path.join(DATA, "validation.json")))}
LEV = (1e-8, 1e-6, 1e-4)


def jl(p):
    try: return json.load(open(p))
    except (OSError, ValueError): return None


def level(E):
    if E is None: return "–"
    for t in LEV:
        if E <= t: return f"≤{t:.0e}"
    return ">1e-4"


rows = []
for line in open(Q):
    line = line.strip()
    if not line: continue
    cn, name, inp = line.split("|")
    log = open(os.path.join(D, "runs", cn, name + ".log"), errors="replace").read()
    meta = open(os.path.join(D, "runs", cn, name + ".meta")).read().splitlines()[-1]
    chk = jl(os.path.join(D, "checks", cn, name + ".json")) or {}
    st = re.search(r"^status: (.*?)(?:\s{2,}iterations: (\d+))?$", log, re.M)
    status = st.group(1).strip() if st else "?"
    short = "OPTIMAL" if status.startswith("OPTIMAL") else ("REDUCED" if status.startswith("SOLVED TO REDUCED") else
                                                              ("NUM. DIFF." if status.startswith("NUMERICAL") else status[:20]))
    it = re.search(r"iterations: (\d+)", log)
    tt = re.search(r"^time: total ([0-9.]+)s", log, re.M)
    pe = re.search(r"^  DIMACS errors: (.*)$", log, re.M)
    m = man[name]
    fam, inst, ts = re.match(r"(\w+?)_inst(\d+)_CS-MF_TS-(\w+)", name).groups()
    c = dict(config=cn, instance=name, family=fam, inst=int(inst), ts=ts, m=m["m"], n_x=m["n_x"], K_f=m["K_f"], n_psd=m["n_psd"],
             max_psd=m["max_psd"], status=status, status_short=short, iterations=int(it.group(1)) if it else None,
             time_solver_s=float(tt.group(1)) if tt else None,
             wall_s=float(re.search(r"wall ([0-9.]+)", meta).group(1)), exit=int(re.search(r"exit (\d+)", meta).group(1)),
             gpumem_peak_mib=re.search(r"gpumem_peak_mib (\S+)", meta).group(1),
             brisk_printed=pe.group(1).strip() if pe else None, valid=bool(chk.get("valid")))
    if chk.get("valid"):
        e, es = chk.get("dimacs_node3", chk["dimacs"]), chk["dimacs_brisk_norm"]
        z0 = (chk.get("free") or {}).get("zero_slack") or {}
        c.update(gamma_primal=-chk["CX"], gamma_dual=-chk["by"], E_off=chk.get("max_abs_dimacs_node3", chk["max_abs_dimacs"]), E_sum=chk["max_abs_dimacs_brisk_norm"],
                 worst_off=f"err{max(range(6), key=lambda i: abs(e[i])) + 1}", worst_sum=f"err{max(range(6), key=lambda i: abs(es[i])) + 1}",
                 E_off_z0=z0.get("max_abs_dimacs_node3", z0.get("max_abs_dimacs")), E_sum_z0=z0.get("max_abs_dimacs_brisk_norm"),
                 free_resid_norm2=(chk.get("free") or {}).get("dual_residual_norm2"), free_resid_max=(chk.get("free") or {}).get("dual_residual_max_abs"),
                 xz_free=(chk.get("free") or {}).get("xz_free"), x_free_norm2=(chk.get("free") or {}).get("x_free_norm2"),
                 b_max=chk["norms"]["b_max"], b_1=chk["norms"]["b_1"], C_max=chk["norms"]["C_max"], C_1=chk["norms"]["C_1"],
                 lmin_X=chk["lmin_X"], lmin_Z=chk["lmin_Z"], eig_rounding_X=chk["eig_rounding_X"])
        for k in range(6): c[f"off_e{k + 1}"] = e[k]; c[f"sum_e{k + 1}"] = es[k]
        if z0:
            for k in range(6): c[f"z0_off_e{k + 1}"] = z0.get("dimacs_node3", z0["dimacs"])[k]
        for t in LEV:
            c[f"off_ok_{t:.0e}"] = c["E_off"] <= t; c[f"sum_ok_{t:.0e}"] = c["E_sum"] <= t
            c[f"z0_off_ok_{t:.0e}"] = (c["E_off_z0"] is not None and c["E_off_z0"] <= t)
    v = val.get(name)
    if v: c.update(mosek_status=v["solsta"].replace("solsta.", ""), mosek_gamma=v["gamma"], mosek_pobj=v["pobj"], mosek_dobj=v["dobj"])
    rows.append(c)
keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(OUT, "cells.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys, restval=""); w.writeheader(); w.writerows(rows)

# ------------------------------------------------------------------ summary and tables
g = lambda x, fmt="{:.1e}": "–" if x is None else fmt.format(x)
groups = [(fam, ts) for fam in ("PushBox", "PushT") for ts in ("MF", "MAX", "NON")]
summ = {}
T = []
T.append("### T1. Instances meeting each threshold: the official DIMACS check (node3) and the sum normalization (BRISK's), Z := C − A*(y)\n")
T.append("| problem | TS | instances | solver status (OPTIMAL / REDUCED / NUM. DIFF.) | median time (s) | official ≤1e-8 / ≤1e-6 / ≤1e-4 | sum ≤1e-8 / ≤1e-6 / ≤1e-4 |")
T.append("|---|---|---|---|---|---|---|")
tot = dict(n=0, opt=0, red=0, nd=0, off=[0, 0, 0], sum=[0, 0, 0], z0=[0, 0, 0])
for fam, ts in groups:
    rr = [r for r in rows if r["family"] == fam and r["ts"] == ts]
    s = dict(n=len(rr), opt=sum(r["status_short"] == "OPTIMAL" for r in rr), red=sum(r["status_short"] == "REDUCED" for r in rr),
             nd=sum(r["status_short"] == "NUM. DIFF." for r in rr), median_time=statistics.median(r["time_solver_s"] for r in rr),
             off=[sum(bool(r.get(f"off_ok_{t:.0e}")) for r in rr) for t in LEV], sum=[sum(bool(r.get(f"sum_ok_{t:.0e}")) for r in rr) for t in LEV],
             z0=[sum(bool(r.get(f"z0_off_ok_{t:.0e}")) for r in rr) for t in LEV])
    summ[f"{fam}_{ts}"] = s
    for k in ("n", "opt", "red", "nd"): tot[k] += s[k]
    for k in ("off", "sum", "z0"): tot[k] = [a + b for a, b in zip(tot[k], s[k])]
    T.append(f"| {fam} | {ts} | {s['n']} | {s['opt']} / {s['red']} / {s['nd']} | {s['median_time']:.1f} | {' / '.join(map(str, s['off']))} | {' / '.join(map(str, s['sum']))} |")
T.append(f"| **all** | | **{tot['n']}** | {tot['opt']} / {tot['red']} / {tot['nd']} | | **{' / '.join(map(str, tot['off']))}** | **{' / '.join(map(str, tot['sum']))}** |")
summ["all"] = tot
T.append("")
T.append("### T2. Per instance: max |DIMACS| (the largest error in brackets), official and sum; γ = x(1) = −c'x, the SOS bound on the scaled objective\n")
T.append("| instance | status | time (s) | γ | official max (err) | level | sum max (err) | level |")
T.append("|---|---|---|---|---|---|---|---|")
for r in rows:
    T.append(f"| {r['instance'].replace('_CS-MF_TS-', ' ')} | {r['status_short']} | {g(r['time_solver_s'], '{:.1f}')} | {g(r.get('gamma_primal'), '{:.6f}')} | "
             f"{g(r.get('E_off'))} ({r.get('worst_off', '–')}) | {level(r.get('E_off'))} | {g(r.get('E_sum'))} ({r.get('worst_sum', '–')}) | {level(r.get('E_sum'))} |")
T.append("")
T.append("### T3. Per instance: the six errors, official (node3) normalization; err1 and err2 also with the sum normalization (err3–err6 are the same in both here: C = −e₁, so max|C| = Σ|C| = 1)\n")
T.append("| instance | err1 off / sum | err2 off / sum | err3 | err4 | err5 | err6 |")
T.append("|---|---|---|---|---|---|---|")
for r in rows:
    if not r.get("valid"): T.append(f"| {r['instance']} | invalid | | | | | |"); continue
    T.append(f"| {r['instance'].replace('_CS-MF_TS-', ' ')} | {g(r['off_e1'])} / {g(r['sum_e1'])} | {g(r['off_e2'])} / {g(r['sum_e2'])} | {g(r['off_e3'])} | {g(r['off_e4'])} | {g(r['off_e5'])} | {g(r['off_e6'])} |")
T.append("")
T.append("### T4. The bound against Mosek (the dataset's validation.json: SPOT's own Mosek 11.1 solves)\n")
T.append("| instance | Mosek status | Mosek γ | cuSKY γ (−c'x) | cuSKY −b'y | difference (cuSKY − Mosek) |")
T.append("|---|---|---|---|---|---|")
for r in rows:
    if "mosek_gamma" in r and r.get("valid"):
        T.append(f"| {r['instance'].replace('_CS-MF_TS-', ' ')} | {r['mosek_status']} | {r['mosek_gamma']:.6f} | {r['gamma_primal']:.6f} | {r['gamma_dual']:.6f} | {r['gamma_primal'] - r['mosek_gamma']:+.1e} |")
T.append("")
T.append("### T5. The free variables' convention: official max |DIMACS| with z_f := 0 (the residual c_f − A_f'y in err3, err4 and err6 over the PSD blocks only)\n")
T.append("| | ≤1e-8 | ≤1e-6 | ≤1e-4 |")
T.append("|---|---|---|---|")
T.append(f"| Z := C − A*(y) on every variable (primary) | {' | '.join(map(str, tot['off']))} |")
T.append(f"| z_f := 0 | {' | '.join(map(str, tot['z0']))} |")
flips = [r for r in rows if r.get("valid") and level(r.get("E_off")) != level(r.get("E_off_z0"))]
T.append("")
T.append(f"Instances whose level differs between the two conventions: {len(flips)}" + ("" if not flips else ": " + ", ".join(
    f"{r['instance'].replace('_CS-MF_TS-', ' ')} ({level(r['E_off'])} → {level(r['E_off_z0'])}, err6 {g(r['off_e6'])} → {g(r.get('z0_off_e6'))})" for r in flips)))
T.append("")
for fam in ("PushBox", "PushT"):
    T.append(f"### T6-{fam}. max |DIMACS|, official / sum, per instance and TS mode (solver status: O optimal, R reduced accuracy, N numerical difficulties)\n")
    T.append("| instance | MF | MAX | NON |")
    T.append("|---|---|---|---|")
    for i in range(1, 11):
        cells = []
        for ts in ("MF", "MAX", "NON"):
            r = next((x for x in rows if x["family"] == fam and x["inst"] == i and x["ts"] == ts), None)
            cells.append("–" if r is None or not r.get("valid") else f"{g(r['E_off'])} / {g(r['E_sum'])} ({r['status_short'][0]})")
        T.append(f"| {i:02d} | " + " | ".join(cells) + " |")
    T.append("")
opt_sum = [r["instance"] for r in rows if r["status_short"] == "OPTIMAL"]; sum8 = [r["instance"] for r in rows if r.get("sum_ok_1e-08")]
T.append(f"OPTIMAL (solver) {len(opt_sum)}; sum-normalized max ≤ 1e-8 {len(sum8)}; the same instances: {sorted(opt_sum) == sorted(sum8)}.")
open(os.path.join(OUT, "tables.md"), "w").write("\n".join(T) + "\n")
json.dump(dict(summary=summ, cells=len(rows), valid=sum(r["valid"] for r in rows)), open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print("\n".join(T))
