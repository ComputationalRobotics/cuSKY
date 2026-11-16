#!/usr/bin/env python3
"""Cross-check of two returned points on the ORIGINAL data: the primal point of one run against the dual point of another.

For min <C,X> s.t. A(X) = b, X psd (SDPA's sense, as BRISK reports <C,X> and b'y), and any X and y:
    <C,X_P> - b'y_D = <Z_D, X_P> + y_D'(A(X_P) - b),   Z_D = C - A'y_D,
so with Z_D psd and X_P feasible the left side is >= 0 (weak duality): b'y_D bounds the optimum from below. A returned
primal value below another point's dual value shows which point's small DIMACS errors hide an objective error; the two
terms say where it comes from (X_P's negative eigenvalues against Z_D, or y_D times X_P's equality residual).
usage: cross_bound.py problem.dat-s primal_prefix dual_prefix [--out file.json]   (prefix.X, prefix.y as BRISK writes)
Run on a compute node (dense eigendecompositions)."""
import argparse, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_dimacs import read_sdpa, read_blocks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dat"); ap.add_argument("primal"); ap.add_argument("dual"); ap.add_argument("--out")
    a = ap.parse_args(); t0 = time.time()
    P = read_sdpa(a.dat); m, sizes, b = P["m"], P["blocks"], P["c"]
    X = read_blocks(a.primal + ".X", sizes)
    y = np.fromfile(a.dual + ".y", sep=" ")
    if y.size != m: raise ValueError(f"y has {y.size} values, m = {m}")
    mat, blk, ii, jj, val = P["matno"], P["blk"], P["i"], P["j"], P["val"]
    ui, uj = np.minimum(ii, jj), np.maximum(ii, jj); off = ui != uj
    AX = np.zeros(m + 1)
    for k, s in enumerate(sizes):
        sel = blk == k
        xv = X[k][ui[sel]] if s < 0 else X[k][ui[sel], uj[sel]] * np.where(off[sel], 2.0, 1.0)
        np.add.at(AX, mat[sel], val[sel] * xv)
    CX, by = -AX[0], float(b @ y); rp = AX[1:] - b
    out = dict(dat=a.dat, primal=a.primal, dual=a.dual, m=m, blocks=sizes, CX_primal=CX, by_dual=by, gap=CX - by,
               term_y_residual=float(y @ rp), norm_b1=float(np.sum(np.abs(b))), norm_y2=float(np.linalg.norm(y)),
               norm_yinf=float(np.max(np.abs(y))), norm_rp2=float(np.linalg.norm(rp)), blocks_detail=[])
    zx = 0.0
    for k, s in enumerate(sizes):
        n = abs(s); sel = blk == k
        coef = np.where(mat[sel] == 0, -1.0, -y[np.maximum(mat[sel] - 1, 0)]) * val[sel]
        if s < 0:
            z = np.zeros(n); np.add.at(z, ui[sel], coef); x = X[k]
            neg = np.minimum(x, 0.0)
            d = dict(block=k + 1, n=n, kind="lp", lmin_X=float(x.min()), tr_X=float(x.sum()), lmin_Z=float(z.min()),
                     tr_Z=float(z.sum()), ZX=float(z @ x), ZX_negative_part=float(z @ neg), n_negative_X=int((x < 0).sum()))
        else:
            Zk = np.zeros((n, n)); np.add.at(Zk, (ui[sel], uj[sel]), coef); Zk = Zk + np.triu(Zk, 1).T
            wx, V = np.linalg.eigh(X[k]); wz = np.linalg.eigvalsh(Zk)
            negi = wx < 0; Vn = V[:, negi]
            zneg = float(np.sum(wx[negi] * np.einsum("ij,ij->j", Vn, Zk @ Vn))) if negi.any() else 0.0
            d = dict(block=k + 1, n=n, kind="sdp", lmin_X=float(wx[0]), lmax_X=float(wx[-1]), tr_X=float(np.trace(X[k])),
                     n_negative_X=int(negi.sum()), sum_negative_X=float(wx[negi].sum()), lmin_Z=float(wz[0]),
                     lmax_Z=float(wz[-1]), tr_Z=float(np.trace(Zk)), ZX=float(np.sum(Zk * X[k])), ZX_negative_part=zneg,
                     eig_rounding_Z=float(np.finfo(float).eps * n * max(abs(wz[0]), abs(wz[-1]))))
        zx += d["ZX"]; out["blocks_detail"].append(d)
    out["term_ZX"] = zx; out["identity_residual"] = out["gap"] - (zx + out["term_y_residual"])
    out["relative_gap"] = out["gap"] / (1 + abs(CX) + abs(by)); out["seconds"] = time.time() - t0
    txt = json.dumps(out, indent=1)
    if a.out: open(a.out, "w").write(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
