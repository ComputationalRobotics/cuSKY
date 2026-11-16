#!/usr/bin/env python3
"""How much of a logged complementarity error (DIMACS err6 = <X, C - A'y> / (1 + |<C,X>| + |b'y|)) is the summation's
rounding? BRISK's postsolve (ps_measure_xc) adds the n^2 products of a dense block one after another in column-major
order; tools/check_dimacs.py uses numpy's pairwise sum. This recomputes <X, Z> (Z = C - A'y from the written y, as the
checker builds it) three ways: sequential in BRISK's order, numpy's pairwise sum, and the correctly rounded sum of the
products (math.fsum), and prints each as err6 next to the log's value.
usage: xz_order.py <file.dat-s> <prefix of X/y/Z files> [--log run.log]"""
import argparse, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_dimacs import read_sdpa, read_blocks

ap = argparse.ArgumentParser(); ap.add_argument("dat"); ap.add_argument("prefix"); ap.add_argument("--log")
a = ap.parse_args()
P = read_sdpa(a.dat); m, sizes, b = P["m"], P["blocks"], P["c"]
X = read_blocks(a.prefix + ".X", sizes)
y = np.fromfile(a.prefix + ".y", sep=" ")
mat, blk, ii, jj, val = P["matno"], P["blk"], P["i"], P["j"], P["val"]
ui, uj = np.minimum(ii, jj), np.maximum(ii, jj); off = ui != uj
AX = np.zeros(m + 1)
for k, s in enumerate(sizes):
    sel = blk == k
    xv = X[k][ui[sel]] if s < 0 else X[k][ui[sel], uj[sel]] * np.where(off[sel], 2.0, 1.0)
    np.add.at(AX, mat[sel], val[sel] * xv)
CX, by = -AX[0], float(b @ y); den = 1 + abs(CX) + abs(by)
seq = pw = ex = 0.0; absum = 0.0
for k, s in enumerate(sizes):
    n = abs(s); sel = blk == k
    coef = np.where(mat[sel] == 0, -1.0, -y[np.maximum(mat[sel] - 1, 0)]) * val[sel]
    if s < 0:
        Zk = np.zeros(n); np.add.at(Zk, ui[sel], coef); p = X[k] * Zk
    else:
        Zk = np.zeros((n, n)); np.add.at(Zk, (ui[sel], uj[sel]), coef); Zk = Zk + np.triu(Zk, 1).T
        p = (X[k] * Zk).ravel(order="F")        # column-major: q = i + j n, BRISK's storage order
    seq += float(np.cumsum(p)[-1]) if p.size else 0.0   # np.cumsum adds strictly in sequence
    pw += float(np.sum(p)); ex += math.fsum(p.tolist()); absum += float(np.sum(np.abs(p)))
print(f"den {den:.6e}  sum |X_q Z_q| {absum:.3e}  (|C.X| {abs(CX):.3e})")
print(f"err6 sequential (BRISK's order) {seq / den:+.3e}   pairwise (numpy, the checker) {pw / den:+.3e}   correctly rounded {ex / den:+.3e}")
if a.log:
    mt = re.search(r"^  DIMACS errors: (.*)$", open(a.log, errors="replace").read(), re.M)
    if mt: print(f"err6 in the log {float(mt.group(1).split()[5]):+.3e}")
