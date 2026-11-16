#!/usr/bin/env python3
"""One line comparing the outcome of two BRISK logs of the same instance: status, iterations, the two objectives,
the DIMACS errors, the time and BRISK's split; cuSKY's device summary if present.
usage: compare_result.py <reference log> <new log>"""
import re, sys
def get(path):
    t = open(path, errors="replace").read()
    g = lambda pat, d="?": (re.search(pat, t, re.M).group(1) if re.search(pat, t, re.M) else d)
    return dict(
        status=g(r"^status: ([A-Z][A-Z ]+[A-Z])"), its=g(r"iterations: (\d+)"),
        pobj=g(r"primal obj <C,X> = (\S+)", g(r"primal objective (\S+)")), dobj=g(r"dual obj b'y = (\S+)", g(r"dual objective (\S+)")),
        dimacs=g(r"^  DIMACS errors: (.*)$"), total=g(r"^time: total ([\d.]+)s"),
        chol=g(r"chol/solve ([\d.]+)"), schur=g(r"\| schur ([\d.]+)"),
        fact=g(r"\(Schur factor ([\d.]+)s"), method=g(r"^  Method:\s+(.*)$", g(r"^  Solve:\s+(.*)$")))
name = sys.argv[2].rsplit("/", 1)[-1].replace(".log", "")
a, b = get(sys.argv[1]), get(sys.argv[2])
same = a["status"] == b["status"]
# 2026-11-12: the objectives are part of the check (two instances had been run from other input files)
try: objdiff = abs(float(a["pobj"]) - float(b["pobj"])) / max(1.0, abs(float(a["pobj"])))
except Exception: objdiff = 0.0
def maxerr(d):
    try: return max(abs(float(x)) for x in d["dimacs"].split())
    except Exception: return 0.0
# (a difference beyond what two solutions at these accuracies can show: 100 times the larger DIMACS error, at least 1e-4;
# ill-posed instances spread further than their errors suggest: vibra5's optimal value differs by 6e-6 between BRISK's
# own runs on two machines, the campaign's and Mittelmann's)
if objdiff > max(1e-4, 100.0 * max(maxerr(a), maxerr(b))): same = False
def rel(x, y):
    try: return abs(float(x) - float(y)) / max(1.0, abs(float(x)))
    except: return float("nan")
print(f"{name:14s} {'SAME' if same else 'DIFF'} status ref [{a['status']}] new [{b['status']}] | its {a['its']} -> {b['its']} | "
      f"pobj rel diff {rel(a['pobj'], b['pobj']):.1e} dobj {rel(a['dobj'], b['dobj']):.1e} | DIMACS ref [{a['dimacs']}] new [{b['dimacs']}] | "
      f"total {a['total']} -> {b['total']} s, chol/solve {a['chol']} -> {b['chol']} s")
