#!/usr/bin/env python3
"""Independent check of a returned point on the ORIGINAL data (cuSKY accuracy contract, docs/ACCURACY.md).

Reads the SDPA file and the X, y, Z files BRISK writes (-x, -y, -z) and computes BRISK's six DIMACS errors with numpy
only (no BRISK code): err1 = |A(X)-b|_2/(1+|b|_1), err2 = max(0,-lmin(X))/(1+|b|_1), err3 = |A'y + Z - C|_F/(1+|C|_1),
err4 = max(0,-lmin(Z))/(1+|C|_1), err5 = (<C,X> - b'y)/(1+|<C,X>|+|b'y|), err6 = <X,Z>/(1+|<C,X>|+|b'y|), with
C = -F0, A_i = F_i, b = c of the file (BRISK's form, min <C,X>); |C|_1 sums |C_ij| over full symmetric matrices.
Evaluated with Z := C - A'y (BRISK's printed convention: err3 = 0) and with the written Z. Optionally compares with the
"DIMACS errors:" line of the run's log (err2, err4 there are bounds at a 1e-12 resolution, see below). Ported from the 2026-11-10 benchmark's scripts/validate.py and sdpa.py
(same definitions; the reader skips non-numeric lines such as neosfbr25's comment block).
usage: check_dimacs.py <file.dat-s> <prefix of X/y/Z files> [--log run.log] [--out result.json]"""
import argparse, json, math, re, sys, time
import numpy as np

_SEP = re.compile(r"[,{}()\s]+")
def _tok(line): return [t for t in _SEP.split(line.strip()) if t]
def _isint(t):
    try: int(t); return True
    except ValueError: return False

def read_sdpa(path):
    lines = open(path).read().splitlines()
    k = 0
    while k < len(lines) and (not lines[k].strip() or lines[k].lstrip()[:1] in ('"', '*')): k += 1
    m = int(_tok(lines[k])[0]); k += 1
    nb = int(_tok(lines[k])[0]); k += 1
    sizes = []
    while len(sizes) < nb: sizes += [int(float(t)) for t in _tok(lines[k])]; k += 1
    c = []
    while len(c) < m: c += [float(t.replace("D", "e").replace("d", "e")) for t in _tok(lines[k])]; k += 1
    rows = []
    for line in lines[k:]:
        t = _tok(line)
        if len(t) < 5 or not all(_isint(x) for x in t[:4]): continue
        rows.append((int(t[0]), int(t[1]), int(t[2]), int(t[3]), float(t[4].replace("D", "e").replace("d", "e"))))
    a = np.array(rows, dtype=float)
    return dict(m=m, blocks=sizes[:nb], c=np.array(c[:m]), matno=a[:, 0].astype(np.int64), blk=a[:, 1].astype(np.int64) - 1,
                i=a[:, 2].astype(np.int64) - 1, j=a[:, 3].astype(np.int64) - 1, val=a[:, 4])

def read_blocks(path, sizes):
    a = np.fromfile(path, sep=" ")
    if a.size % 4: raise ValueError(f"{path}: {a.size} numbers, not a multiple of 4")
    a = a.reshape(-1, 4); out = []
    for k, s in enumerate(sizes):
        n = abs(s); sel = a[:, 0] == k + 1
        i = a[sel, 1].astype(np.int64) - 1; j = a[sel, 2].astype(np.int64) - 1; v = a[sel, 3]
        if s < 0: x = np.zeros(n); x[i] = v; out.append(x)
        else: M = np.zeros((n, n)); M[i, j] = v; M[j, i] = v; out.append(M)
    return out

def lmin(B): return float(np.min(B)) if B.ndim == 1 else float(np.linalg.eigvalsh(B)[0])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dat"); ap.add_argument("prefix"); ap.add_argument("--log"); ap.add_argument("--out")
    a = ap.parse_args(); t0 = time.time()
    P = read_sdpa(a.dat); m, sizes, b = P["m"], P["blocks"], P["c"]
    X = read_blocks(a.prefix + ".X", sizes); Ze = read_blocks(a.prefix + ".Z", sizes)
    y = np.fromfile(a.prefix + ".y", sep=" ")
    if y.size != m: raise ValueError(f"y has {y.size} values, m = {m}")
    mat, blk, ii, jj, val = P["matno"], P["blk"], P["i"], P["j"], P["val"]
    ui, uj = np.minimum(ii, jj), np.maximum(ii, jj); off = ui != uj
    AX = np.zeros(m + 1)
    for k, s in enumerate(sizes):
        sel = blk == k
        xv = X[k][ui[sel]] if s < 0 else X[k][ui[sel], uj[sel]] * np.where(off[sel], 2.0, 1.0)
        np.add.at(AX, mat[sel], val[sel] * xv)
    CX, by = -AX[0], float(b @ y); rp = AX[1:] - b
    Zy, nC1 = [], 0.0
    for k, s in enumerate(sizes):
        n = abs(s); sel = blk == k
        coef = np.where(mat[sel] == 0, -1.0, -y[np.maximum(mat[sel] - 1, 0)]) * val[sel]
        c0 = mat[sel] == 0; cv = -val[sel][c0]
        if s < 0:
            z = np.zeros(n); np.add.at(z, ui[sel], coef); Zy.append(z); nC1 += float(np.sum(np.abs(cv)))
        else:
            Zk = np.zeros((n, n)); np.add.at(Zk, (ui[sel], uj[sel]), coef); Zy.append(Zk + np.triu(Zk, 1).T)
            nC1 += float(np.sum(np.abs(cv) * np.where(off[sel][c0], 2.0, 1.0)))
    nb1 = float(np.sum(np.abs(b))); den = 1 + abs(CX) + abs(by)
    rd = math.sqrt(sum(float(np.sum((Ze[k] - Zy[k]) ** 2)) for k in range(len(sizes))))
    lx = min(lmin(B) for B in X); lzy = min(lmin(B) for B in Zy); lze = min(lmin(B) for B in Ze)
    xz_y = sum(float(np.sum(X[k] * Zy[k])) for k in range(len(sizes))); xz_e = sum(float(np.sum(X[k] * Ze[k])) for k in range(len(sizes)))
    e_y = [float(np.linalg.norm(rp)) / (1 + nb1), max(0.0, -lx) / (1 + nb1), 0.0, max(0.0, -lzy) / (1 + nC1), (CX - by) / den, xz_y / den]
    e_z = [e_y[0], e_y[1], rd / (1 + nC1), max(0.0, -lze) / (1 + nC1), e_y[4], xz_e / den]
    res = dict(dat=a.dat, m=m, blocks=sizes, CX=CX, by=by, dimacs_Z_from_y=e_y, dimacs_Z_written=e_z,
               max_abs_Z_from_y=max(abs(v) for v in e_y), seconds=time.time() - t0)
    if a.log:
        mt = re.search(r"^  DIMACS errors: (.*)$", open(a.log, errors="replace").read(), re.M)
        if mt:
            lg = [float(v) for v in mt.group(1).split()]
            res["dimacs_log"] = lg
            # agreement: within a factor 3, or both below 1e-13. err2 and err4 are BOUNDS in BRISK's log: its postsolve
            # (ps_lammin_tol) reports lambda_min >= -delta, delta = 1e-12 (1 + norm), when M + delta I factors and M does
            # not, so the log prints 1e-12 where the exact error is smaller; a smaller exact value agrees.
            def agree(i, u, v):
                if abs(u - v) <= 2 * max(abs(u), abs(v)) / 3 + 1e-13 or (abs(u) < 1e-13 and abs(v) < 1e-13): return True
                return i in (1, 3) and u <= v * (1 + 1e-6) + 1e-15
            res["agrees_with_log"] = all(agree(i, u, v) for i, (u, v) in enumerate(zip(e_y, lg)))
    if a.out: json.dump(res, open(a.out, "w"), indent=1)
    print(f"check_dimacs: max |DIMACS| {res['max_abs_Z_from_y']:.2e} (Z = C - A'y): " + " ".join(f"{v:.1e}" for v in e_y)
          + (f" | log: " + " ".join(f"{v:.1e}" for v in res.get("dimacs_log", [])) + f" | agrees {res.get('agrees_with_log')}" if a.log else ""))

if __name__ == "__main__": main()
