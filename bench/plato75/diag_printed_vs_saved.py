#!/usr/bin/env python3
"""Diagnose a run whose printed errors differ from the checker's errors on its saved solution.

For one cuLoRADS run: read the problem and the saved solution as tools/dimacs_check.py does (X_k = U_k U_k', the dual
divided by 10^j), then print the residual's largest entries, the spectrum of Z = C - A*(y) (lambda_min, the number of
negative eigenvalues, ||Z_-||_F, the Frobenius norm of Z's negative part), and the candidate normalized measures next
to the values the log printed.

usage: diag_printed_vs_saved.py PROBLEM OUT_MAT LOG"""
import math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools"))
import dimacs_check as dc

prob, outmat, log = sys.argv[1:4]
P = dc.read_problem(prob)
X, y, extra = dc.read_culorads(outmat, P, 1.0)
li = dc.culorads_log_info(log)
t = open(log, encoding="utf-8", errors="replace").read()
num = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
pr = lambda name: (re.findall(name + r"\s*│\s*(" + num + r")", t) or [None])[-1]
p_pinf, p_dinf, p_gap = pr(r"primal infeasibility \(DIMACS\)"), pr(r"dual infeasibility \(DIMACS\)"), pr(r"primal dual gap \(DIMACS\)")
by_saved = math.fsum(y * P.b)
k = li["reopt_rounds"]
alpha = by_saved / li["log_dobj"] if li["log_dobj"] else None
j = None
if alpha and alpha > 0:
    la = math.log10(alpha); jr = int(round(la))
    if abs(la - jr) < 1e-4 and 0 <= jr <= k: j = jr
y = y / 10.0 ** (j if j is not None else min(k, 3))
nr = P.norms()
CX, AXv, _ = P.AX(X)
rp = AXv - P.b
top = np.argsort(-np.abs(rp))[:5]
print(f"{os.path.basename(log)}: m {P.m}, blocks {P.summary()['psd_sizes']}, factor ranks {extra['factor_ranks']}, re-opt rounds k {k}, j {j}")
print(f"  primal: ||A(X)-b||_2 {np.linalg.norm(rp):.4e}; /(1+sum|b|) {np.linalg.norm(rp) / (1 + nr['b_1']):.4e}; "
      f"/(1+max|b|) {np.linalg.norm(rp) / (1 + nr['b_max']):.4e}; printed {p_pinf}")
rest = np.delete(rp, top[0])
print(f"  without the largest residual's row {top[0] + 1}: ||.||_2/(1+sum|b|) {np.linalg.norm(rest) / (1 + nr['b_1']):.4e}")
print("  largest residuals: " + ", ".join(f"row {i + 1}: {rp[i]:+.3e} (b {P.b[i]:+.3e})" for i in top))
Cd = P.C(); Ay = P.Aty(y)
lmin, negF, nneg, lmax, blocksum = math.inf, 0.0, 0, 0.0, 0.0
for kk, (kind, n) in enumerate(P.blocks):
    Z = Cd[kk] - Ay[kk]
    w = Z if Z.ndim == 1 else np.linalg.eigvalsh(Z)
    lmin = min(lmin, float(w.min())); lmax = max(lmax, float(np.abs(w).max()))
    blocksum += max(0.0, -float(w.min())) if Z.ndim == 2 else float(np.sum(np.maximum(0.0, -w)))
    neg = w[w < 0]; negF += float(np.sum(neg ** 2)); nneg += int(np.sum(w < -1e-12 * max(1.0, float(np.abs(w).max()))))
negF = math.sqrt(negF)
d1 = 1 + nr["C_1"]
print(f"  dual: lambda_min(Z) {lmin:.4e}, negative eigenvalues {nneg}, ||Z_-||_F {negF:.4e}, max|lambda| {lmax:.3e}")
print(f"        -lambda_min/(1+sum|C|) {max(0, -lmin) / d1:.4e}; ||Z_-||_F/(1+sum|C|) {negF / d1:.4e}; "
      f"sum over blocks of max(0,-lambda_min(Z_k))/(1+sum|C|) {blocksum / d1:.4e}; printed {p_dinf}")
by = math.fsum(y * P.b)
print(f"  gap: <C,X> {CX:.8e}, b'y {by:.8e}, (<C,X>-b'y)/(1+|.|+|.|) {(CX - by) / (1 + abs(CX) + abs(by)):.4e}; printed {p_gap}; "
      f"log objectives {li['log_pobj']} {li['log_dobj']}")
