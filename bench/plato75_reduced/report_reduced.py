#!/usr/bin/env python3
"""The reduced-problem check (2026-11-20): the tables of results/plato75_reduced_z/REPORT.md from analysis/cells.csv,
nonfr_cells.csv and summary.json (analyze_reduced.py). Primary values: the exact recheck (exact_recheck.py); the
checker's own values (sequential sums) are shown where they differ. Writes analysis/report_tables.md.
usage: report_reduced.py [results dir]"""
import csv, json, os, sys
from collections import Counter

D = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cuSKY/results/plato75_reduced_z")
A = os.path.join(D, "analysis")
rows = list(csv.DictReader(open(os.path.join(A, "cells.csv"))))
nonfr = list(csv.DictReader(open(os.path.join(A, "nonfr_cells.csv")))) if os.path.exists(os.path.join(A, "nonfr_cells.csv")) else []
S = json.load(open(os.path.join(A, "summary.json")))["summary"]
CFG = ["Direct-S4", "Direct-S6", "Direct-S8", "Direct-default"]
tr = lambda x: x in ("True", "true", "1")


def fl(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def e(x):
    v = fl(x)
    return "–" if v is None else f"{v:.1e}"


def cnt(c, key):
    return str(S[c][key]) if c in S and S[c].get(key) is not None else "–"


out = []
H = "| measure | Direct-S4 (1e-4) | Direct-S6 (1e-6) | Direct-S8 (1e-8) | Direct-default (1e-8) |\n|---|---|---|---|---|"
out.append("### T1. The 20 instances with facial reduction: instances meeting each configuration's threshold\n")
out.append("Exact sums (exact_recheck.py) unless marked “checker's sums”.\n")
out.append(H)
for key, lab in (("pass_red_native", "**reduced problem: X̃, ỹ and the method's own Z̃** (new)"),
                 ("pass_red_native_off", "reduced problem, the same with err5, err6 including the objective constant"),
                 ("pass_redcap_native", "reduced problem, the same with the X of Z̃'s own iterate"),
                 ("pass_red_recon", "reduced problem, Z̃ := C̃ − Ã*(ỹ)"),
                 ("pass_orig_lifted", "problem as read, PSD-lifted Z (the earlier primary)"),
                 ("pass_orig_recon", "problem as read, Z := C − A*(y)"),
                 ("pass_red_native_checker", "reduced problem, own Z̃, checker's sums"),
                 ("pass_orig_lifted_checker", "problem as read, PSD-lifted Z, checker's sums (earlier: 4 / 4 / 5 / 5)"),
                 ("pass_orig_recon_checker", "problem as read, C − A*(y), checker's sums")):
    out.append(f"| {lab} | " + " | ".join(cnt(c, key) for c in CFG) + " |")
out.append("")
out.append("### T2. All 75 instances (the 55 without facial reduction: their native Z on the problem as read)\n")
out.append(H)
g2 = lambda c, k, fmt: (fmt.format(**S[c]) if c in S and S[c].get(k) is not None else "–")
out.append("| **native Z; on the reduced problem for the 20** (new) | " + " | ".join(g2(c, "combined_75_new", "**{combined_75_new}** ({nonfr_native_pass} + {pass_red_native})") for c in CFG) + " |")
out.append("| the same, err5, err6 including the objective constant | " + " | ".join(g2(c, "combined_75_off", "{combined_75_off} ({nonfr_native_pass} + {pass_red_native_off})") for c in CFG) + " |")
out.append("| native Z; PSD-lifted for the 20 | " + " | ".join(g2(c, "combined_75_lifted", "{combined_75_lifted} ({nonfr_native_pass} + {pass_orig_lifted})") for c in CFG) + " |")
out.append("| Z := C − A*(y), problem as read | " + " | ".join(g2(c, "combined_75_recon", "{combined_75_recon} ({nonfr_recon_pass} + {pass_orig_recon})") for c in CFG) + " |")
out.append("| *checker's sums:* native Z; reduced for the 20 | " + " | ".join(g2(c, "combined_75_new_checker", "{combined_75_new_checker} ({nonfr_native_pass_checker} + {pass_red_native_checker})") for c in CFG) + " |")
out.append("| *checker's sums:* native Z; PSD-lifted for the 20 (earlier 39 / 36 / 25 / 25) | " + " | ".join(g2(c, "combined_75_lifted_checker", "{combined_75_lifted_checker}") for c in CFG) + " |")
out.append("| *checker's sums:* C − A*(y), as read (earlier 70 / 67 / 54 / 54) | " + " | ".join(g2(c, "combined_75_recon_checker", "{combined_75_recon_checker}") for c in CFG) + " |")
out.append("")
out.append("### T3. Per instance: max |DIMACS| (node3) on the reduced problem with the method's own Z̃ (the largest error in brackets); on the problem as read with the PSD-lifted Z and with C − A*(y). ✓ = at or below the threshold; † = the checker's sums gave the other verdict\n")
out.append("| instance | presolve before the solve | S4: reduced | S4: lifted / C−A*y | S6: reduced | S6: lifted / C−A*y | S8: reduced | S8: lifted / C−A*y |")
out.append("|---|---|---|---|---|---|---|---|")
by = {(r["config"], r["instance"]): r for r in rows}
insts = []
for r in rows:
    if r["instance"] not in insts: insts.append(r["instance"])
mk = lambda r, k: ("✓" if tr(r[f"pass_{k}"]) else "✗") + ("†" if tr(r[f"pass_{k}"]) != tr(r[f"pass_{k}_checker"]) else "")
stg = lambda s: s.replace("facial_reduction", "FR").replace("sign_symmetry", "sign").replace("symmetry", "sym").replace("free_elimination", "free elim").replace("trace_bound_row", "trace row").replace("dual_form", "dual form").replace("+", ", ")
for i in sorted(insts, key=str.lower):
    cells, st = [], ""
    for c in ("Direct-S4", "Direct-S6", "Direct-S8"):
        r = by.get((c, i))
        if not r: cells += ["–", "–"]; continue
        st = stg(r["stages"])
        cells.append(f"{e(r['E_red_native'])} ({r['E_red_native_worst'] or '–'}) {mk(r, 'red_native')}" + ("" if tr(r["valid"]) else " (invalid)"))
        cells.append(f"{e(r['E_orig_lifted'])} {mk(r, 'orig_lifted')} / {e(r['E_orig_recon'])} {mk(r, 'orig_recon')}")
    out.append(f"| {i} | {st} | " + " | ".join(cells) + " |")
out.append("")
out.append("### T4. Direct-default (1e-8), per instance\n")
out.append("| instance | reduced, own Z̃ | lifted | C − A*(y) |")
out.append("|---|---|---|---|")
for i in sorted(insts, key=str.lower):
    r = by.get(("Direct-default", i))
    if not r: continue
    out.append(f"| {i} | {e(r['E_red_native'])} ({r['E_red_native_worst'] or '–'}) {mk(r, 'red_native')} | {e(r['E_orig_lifted'])} {mk(r, 'orig_lifted')} | {e(r['E_orig_recon'])} {mk(r, 'orig_recon')} |")
out.append("")
fails = [r for r in rows if not tr(r["pass_red_native"]) and tr(r["valid"])]
out.append("### T5. The largest error of the cells that miss their threshold on the reduced problem (exact sums)\n")
out.append("| largest error | cells | instances |")
out.append("|---|---|---|")
for k, v in sorted(Counter(r["E_red_native_worst"] for r in fails).items(), key=lambda kv: -kv[1]):
    out.append(f"| {k} | {v} | " + ", ".join(sorted({f"{r['instance']} {r['config'].replace('Direct-', '')}" for r in fails if r['E_red_native_worst'] == k}, key=str.lower)) + " |")
out.append("")
# T6 validation
nval = sum(tr(r["valid"]) for r in rows); self_ok = sum(tr(r["valid_selfcheck"]) for r in rows)
bit = sum(1 for r in rows if tr(r.get("bitwise_vs_d8") or ""))
exact_ok = sum(1 for r in rows if r.get("exact_present") == "rco")
comp = []
for r in rows:
    a_, b_, s_ = fl(r["comp_solver"]), fl(r["comp_checker"]), fl(r.get("XZ_abs_sum"))
    if a_ is None or b_ is None: continue
    comp.append((abs(a_ - b_) / max(abs(a_), abs(b_), 1e-300), abs(a_ - b_) / s_ if s_ else 0.0, r["instance"]))
cx = sorted(((fl(r["CX_rel_diff"]), r["instance"]) for r in rows if fl(r["CX_rel_diff"]) is not None), reverse=True)
cxc = sorted(((fl(r["CX_rel_diff_checker"]), r["instance"]) for r in rows if fl(r.get("CX_rel_diff_checker")) is not None), reverse=True)
unpol = [r for r in rows if not tr(r["x_polished"]) and not tr(r["tb_variant"]) and tr(r["valid"])]
close = lambda a_, b_: abs(a_ - b_) <= max(1e-12, 1e-4 * max(abs(a_), abs(b_)))
cat = {}
for r in unpol:
    a_ = [fl(r[f"solver_e{k}"]) for k in range(1, 7)]; b_ = [fl(r[f"exact_sum_native_e{k}"]) for k in range(1, 7)]
    if None in a_ or None in b_: cat.setdefault("missing", []).append(r); continue
    bad = [k for k in range(6) if not close(a_[k], b_[k])]
    if not bad: cat.setdefault("agree", []).append(r); continue
    if set(bad) <= {4, 5} and fl(r.get("obj_off")):
        f5 = fl(r["red_native_e5_off"]) / fl(r["red_native_e5"]) if fl(r["red_native_e5"]) else 1.0
        if close(a_[4], b_[4] * f5) and close(a_[5], b_[5] * f5): cat.setdefault("off", []).append(r); continue
    cat.setdefault("differ:" + ",".join(f"err{k + 1}" for k in bad), []).append(r)
out.append("### T6. Validation\n")
out.append("| check | result |")
out.append("|---|---|")
out.append(f"| cells with a valid export, checker result and exact recheck | {nval} of {len(rows)} |")
out.append(f"| self-check: BRISK's scaled data recomputed from the written copy, bit for bit (entries and right-hand sides) | {self_ok} of {len(rows)} |")
out.append(f"| run identical to the d8 final verification (log, X, y, C − A*(y), lifted Z: bitwise) | {bit} of {len(rows)} |")
out.append(f"| exact recheck present (reduced, captured X, as read) | {exact_ok} of {len(rows)} |")
if comp:
    w = max(comp); ws = max(x[1] for x in comp)
    out.append(f"| ⟨X̃, Z̃⟩ by the checker against the solver's own value | largest relative difference {w[0]:.1e} ({w[2]}); largest difference relative to Σ\\|X̃∘Z̃\\| (the sum's rounding scale) {ws:.1e} |")
if cx:
    out.append(f"| ⟨C̃, X̃⟩ (+ the free elimination's constant) against ⟨C, X⟩ on the problem as read ({len(cx)} cells; dual form excluded) | exact sums: largest relative difference {cx[0][0]:.1e} ({cx[0][1]}); checker's sums: {cxc[0][0]:.1e} ({cxc[0][1]}) |")
lab = {"agree": "agree (relative 1e-4 or absolute 1e-12)", "off": "agree once err5, err6 include the objective constant"}
parts = []
for k, v in sorted(cat.items(), key=lambda kv: (kv[0] != "agree", kv[0] != "off", kv[0])):
    who = "" if k == "agree" else ": " + ", ".join(sorted({(r["instance"] if k == "off" else f"{r['instance']} {r['config'].replace('Direct-', '')}") for r in v}, key=str.lower))
    parts.append(f"{len(v)} {lab.get(k, k.replace('differ:', 'differ in '))}{who}")
out.append(f"| unpolished cells without the trace row ({len(unpol)}): the solver's six errors on the solved problem against the exact recheck in BRISK's normalization | " + "; ".join(parts) + " |")
out.append("")
# T7 the checker's sums against the exact ones
out.append("### T7. Where the checker's sequential sums and the exact recheck disagree\n")
out.append("Verdict changes (exact against the checker), all measures, all 75 instances:\n")
out.append("| configuration | instance | measure | checker's sums | exact | verdict |")
out.append("|---|---|---|---|---|---|")
nflip = 0
for r in rows:
    for k, lab_ in (("red_native", "reduced, own Z̃"), ("red_recon", "reduced, C̃ − Ã*ỹ"), ("redcap_native", "reduced, X of Z̃'s iterate"), ("orig_lifted", "as read, lifted Z"), ("orig_recon", "as read, C − A*y")):
        if tr(r[f"pass_{k}"]) != tr(r[f"pass_{k}_checker"]):
            nflip += 1
            out.append(f"| {r['config']} | {r['instance']} | {lab_} | {e(r[f'E_{k}_checker'])} | {e(r[f'E_{k}'])} | {'fail → pass' if tr(r[f'pass_{k}']) else 'pass → fail'} |")
for d in nonfr:
    for k, lab_ in (("native", "as read, native Z (no FR)"), ("recon", "as read, C − A*y (no FR)")):
        if tr(d[f"flip_{k}"]):
            nflip += 1
            out.append(f"| {d['config']} | {d['instance']} | {lab_} | {e(d[f'E_{k}_checker'])} | {e(d[f'E_{k}_exact'])} | {'fail → pass' if tr(d[f'pass_{k}_exact']) else 'pass → fail'} |")
if not nflip: out.append("| – | – | – | – | – | none |")
out.append("")
big = []
for r in rows:
    for k in ("red_native", "orig_lifted", "orig_recon"):
        a_, b_ = fl(r[f"E_{k}_checker"]), fl(r[f"E_{k}"])
        if a_ and b_: big.append((a_ / b_, r["config"], r["instance"], k, a_, b_))
for d in nonfr:
    for k in ("native", "recon"):
        a_, b_ = fl(d[f"E_{k}_checker"]), fl(d[f"E_{k}_exact"])
        if a_ and b_: big.append((a_ / b_, d["config"], d["instance"], "nonfr_" + k, a_, b_))
big.sort(reverse=True)
out.append(f"Largest ratios checker / exact of max |DIMACS| ({len(big)} values; ratios below 1.01 not listed):\n")
out.append("| ratio | configuration | instance | measure | checker's sums | exact |")
out.append("|---|---|---|---|---|---|")
for x in [b for b in big if b[0] >= 1.01][:12]: out.append(f"| {x[0]:.3g} | {x[1]} | {x[2]} | {x[3]} | {x[4]:.2e} | {x[5]:.2e} |")
lo = min(big)[0] if big else None
out.append(f"\nSmallest ratio: {lo:.4g}." if lo is not None else "")
open(os.path.join(A, "report_tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
