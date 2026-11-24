#!/usr/bin/env python3
"""The reduced-problem check (2026-11-20): an accurate recomputation of the six DIMACS errors of one problem and point,
to separate the checker's own rounding from the point's true errors.

Why: tools/dimacs_check.py accumulates <C,X>, each A_i(X) and each entry of C and of A*(y) with np.bincount, a running
sum in input order. On a dense problem with cancellation (biomedP after facial reduction: 21M entries in C~ and in A~,
about 3,000 per constraint) that sum's rounding exceeds the true residual: the checker found ||A~(X~) - b~||_2 =
1.39e-7 where the exact value is 2.8e-11. Its other sums are accurate (<b,y>: math.fsum; <X,Z>: numpy's pairwise sum;
the eigenvalues: LAPACK with the rounding scale eps*n*max|lambda| reported).

What is recomputed (same files, read with the checker's own readers, same coalescing of duplicate entries):
  <C,X>, A_i(X) - b_i   exact: every product v*x (times 2 off the diagonal, exact) split into its rounded value and its
                        exact error (Dekker's TwoProduct), each constraint's terms added with math.fsum (one rounding)
  <b,y>                 exact in the same way
  C - A*(y) - Z         each entry accumulated in extended precision (x87 80-bit long double, eps 1.1e-19), products
                        included, with an a-posteriori bound eps_ld * ||(terms + 2) * sum|terms| ||_F; the same bound with
                        the double eps is reported for the checker's own computation
  <X,Z>                 in extended precision, for the native Z and for Z := C - A*(y) (extended-precision Zr)
Taken from the checker's result (--checker): lambda_min(X), lambda_min(Z) (native; and of the checker's double Zr,
with ||Zr_double - Zr_ld||_F, which bounds its error by Weyl's inequality), the norms.
Errors (node3, max normalization; and BRISK's, 1 + ||b||_1, 1 + ||C||_1):
  native: err1 = ||A(X) - b||_2/(1+bn), err2 = max(0,-lmin X)/(1+bn), err3 = ||C - A*y - Z||_F/(1+cn),
          err4 = max(0,-lmin Z)/(1+cn), err5 = (<C,X> - <b,y>)/(1+|<C,X>|+|<b,y>|), err6 = <X,Z>/(same)
  recon (Z := C - A*(y)): err3 = 0, err4 and err6 with that Z
With --trace-bound-rhs R > 0 (BRISK's trace-bound row tr(X) + s = R in the reduced problem): err1 and err2 exclude
R from max|b| and measure the row relative to R (as tb_variant.py, BRISK's convention); BRISK's ||b||_1 excludes R.
usage: exact_recheck.py <problem .dat-s> <solution prefix (.X, .y)> --checker <checker json> [--native-z ZFILE]
                        [--trace-bound-rhs R] --out <json>"""
import argparse, json, math, os, sys, time
import numpy as np

sys.path.insert(0, os.path.expanduser("~/cuSKY/tools"))
import dimacs_check as dc   # noqa: E402

SPLIT = 134217729.0   # 2^27 + 1
LD = np.longdouble
EPS = float(np.finfo(float).eps); EPS_LD = float(np.finfo(LD).eps)


def two_prod(a, b):
    p = a * b
    c = SPLIT * a; ah = c - (c - a); al = a - ah
    c = SPLIT * b; bh = c - (c - b); bl = b - bh
    return p, ((ah * bh - p) + ah * bl + al * bh) + al * bl


def accum_ld(P, k, sel, wts):
    """Block k: the dense symmetric matrix (vector for LP) of the sum over the entries sel of wts * v, accumulated in
    extended precision; with the number of terms per entry and the sum of |terms| (double)."""
    kind, n = P.blocks[k]
    size = n if kind == 'l' else n * n
    idx = P.i[sel] if kind == 'l' else P.i[sel] * n + P.j[sel]
    acc = np.zeros(size, dtype=LD)
    np.add.at(acc, idx, wts[sel].astype(LD) * P.v[sel].astype(LD))
    cnt = np.bincount(idx, minlength=size).astype(float)
    ab = np.bincount(idx, weights=np.abs(wts[sel] * P.v[sel]), minlength=size)
    if kind != 'l':
        acc = acc.reshape(n, n); acc += np.triu(acc, 1).T
        cnt = cnt.reshape(n, n); cnt += np.triu(cnt, 1).T
        ab = ab.reshape(n, n); ab += np.triu(ab, 1).T
    return acc, cnt, ab


def main():
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument("dat"); ap.add_argument("prefix"); ap.add_argument("--checker", required=True)
    ap.add_argument("--native-z"); ap.add_argument("--trace-bound-rhs", type=float, default=0.0); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    chk = json.load(open(a.checker))
    if not chk.get("valid"): sys.exit(f"exact_recheck: the checker's result is not valid: {chk.get('reason')}")
    P = dc.read_problem(a.dat)
    X, y = dc.read_brisk(a.prefix, P)
    y = np.asarray(y, float).ravel()
    Zn = dc.read_brisk_blocks(a.native_z, P.blocks) if a.native_z else None
    t_read = time.time() - t0
    # <C,X> and A(X) - b exactly
    x = np.empty(P.v.size)
    is_s = np.array([kind == 's' for kind, n in P.blocks])
    for k, (kind, n) in enumerate(P.blocks):
        sel = np.flatnonzero(P.blk == k)
        x[sel] = X[k][P.i[sel]] if kind == 'l' else X[k][P.i[sel], P.j[sel]]
    w = P.v * np.where((P.i != P.j) & is_s[P.blk], 2.0, 1.0)
    p, e = two_prod(w, x)
    order = np.argsort(P.con, kind="stable"); bounds = np.searchsorted(P.con[order], np.arange(-1, P.m + 1))
    ex = np.empty(P.m + 1)
    for g in range(P.m + 1):
        s = order[bounds[g]:bounds[g + 1]]
        terms = np.concatenate((p[s], e[s])).tolist()
        if g > 0: terms.append(-float(P.b[g - 1]))
        ex[g] = math.fsum(terms)
    CX = ex[0]; rp = ex[1:]
    pb, eb = two_prod(P.b, y)
    by = math.fsum(np.concatenate((pb, eb)).tolist())
    del p, e, x, w, pb, eb, order
    # C - A*(y) and C - A*(y) - Z in extended precision
    wts = np.where(P.con >= 0, y[np.maximum(P.con, 0)], 1.0)
    rd2 = LD(0); bnd_ld2 = 0.0; bnd_d2 = 0.0; zrd2 = 0.0; xzn = LD(0); xzr = LD(0)
    for k, (kind, n) in enumerate(P.blocks):
        inblk = P.blk == k
        C_ld, cC, aC = accum_ld(P, k, np.flatnonzero(inblk & (P.con == -1)), wts)
        A_ld, cA, aA = accum_ld(P, k, np.flatnonzero(inblk & (P.con >= 0)), wts)
        Zr_ld = C_ld - A_ld; del C_ld, A_ld
        # the checker's double Zr (np.bincount, as dimacs_check.Problem.dense) against the extended one
        sel = np.flatnonzero(inblk); idx = P.i[sel] if kind == 'l' else P.i[sel] * n + P.j[sel]
        Zr_d = np.bincount(idx, weights=np.where(P.con[sel] == -1, 1.0, -wts[sel]) * P.v[sel], minlength=(n if kind == 'l' else n * n))
        if kind != 'l': Zr_d = Zr_d.reshape(n, n); Zr_d = Zr_d + np.triu(Zr_d, 1).T
        # (the checker forms C and A*(y) separately and subtracts; the difference of the two orders is itself rounding)
        zrd2 += float(np.sum((Zr_d.astype(LD) - Zr_ld) ** 2)); del Zr_d
        Xk = X[k].astype(LD)
        xzr += np.sum(Xk * Zr_ld)
        if Zn is not None:
            Zk = Zn[k].astype(LD)
            R = Zr_ld - Zk
            rd2 += np.sum(R * R); del R
            xzn += np.sum(Xk * Zk)
            S = aC + aA + np.abs(Zn[k]); T = cC + cA + 2.0
            del Zk
        else:
            S = aC + aA; T = cC + cA + 1.0
        f = float(np.sum((T * S) ** 2)); bnd_ld2 += f; bnd_d2 += f
        del Xk, Zr_ld, S, T, cC, aC, cA, aA
    rd = float(np.sqrt(rd2)); bnd_ld = EPS_LD * math.sqrt(bnd_ld2); bnd_d = EPS * math.sqrt(bnd_d2)
    nr = chk["norms"]; R = a.trace_bound_rhs
    rows = np.flatnonzero(P.b == R) if R > 0 else np.array([], dtype=np.int64)
    oth = np.ones(P.m, bool); oth[rows] = False
    bmax = float(np.max(np.abs(P.b[oth]))) if oth.any() else 0.0
    b1 = float(np.sum(np.abs(P.b[oth])))
    rpn = math.sqrt(math.fsum((rp[oth] ** 2).tolist()))
    e1 = max(rpn / (1 + bmax), (float(np.max(np.abs(rp[rows]))) / (1 + R)) if rows.size else 0.0)
    e1b = max(rpn / (1 + b1), (float(np.max(np.abs(rp[rows]))) / (1 + R)) if rows.size else 0.0)
    lminX = chk["lmin_X"]; den = 1.0 + abs(CX) + abs(by)
    cm, c1 = nr["C_max"], nr["C_1"]
    def errs(bn, cn, e1v, e3, lminZ, xz):
        return [e1v, max(0.0, -lminX) / (1 + bn), e3 / (1 + cn), max(0.0, -lminZ) / (1 + cn), (CX - by) / den, float(xz) / den]
    rec = dict(dimacs=errs(bmax, cm, e1, 0.0, chk["lmin_Z"], xzr), dimacs_brisk_norm=errs(b1, c1, e1b, 0.0, chk["lmin_Z"], xzr))
    rec["max_abs_dimacs"] = max(abs(v) for v in rec["dimacs"])
    rec.update(lmin_Z_checker=chk["lmin_Z"], Zr_double_vs_ld_fro=math.sqrt(zrd2), XZ_ld=float(xzr), XZ_checker=chk.get("XZ"),
               note="lambda_min of the checker's double Zr; its distance to the extended-precision Zr (Frobenius) bounds the error of that eigenvalue")
    res = dict(problem=a.dat, solution=a.prefix, checker=a.checker, native_z_file=a.native_z, m=int(P.m), nnz=int(P.v.size),
               trace_bound_rhs=R, trace_bound_rows=[int(r) + 1 for r in rows],
               CX_exact=CX, CX_checker=chk["CX"], CX_rel_diff=abs(chk["CX"] - CX) / max(abs(CX), 1e-300),
               by_exact=by, by_checker=chk["by"],
               rp_norm2_exact=float(math.sqrt(math.fsum((rp ** 2).tolist()))), rp_norm2_checker=chk["rp_norm2"],
               rp_max_abs_exact=float(np.max(np.abs(rp))) if P.m else 0.0, b_max_used=bmax, b_1_used=b1,
               err1_node3_exact=e1, recon=rec,
               eig_rounding_X=chk.get("eig_rounding_X"), lmin_X=lminX)
    if Zn is not None:
        nzc = chk.get("native_z") or {}
        if not nzc.get("valid"): sys.exit("exact_recheck: the checker's native result is not valid")
        nat = dict(dimacs=errs(bmax, cm, e1, rd, nzc["lmin_Z"], xzn), dimacs_brisk_norm=errs(b1, c1, e1b, rd, nzc["lmin_Z"], xzn))
        nat["max_abs_dimacs"] = max(abs(v) for v in nat["dimacs"])
        nat["max_abs_dimacs_brisk_norm"] = max(abs(v) for v in nat["dimacs_brisk_norm"])
        nat.update(Rd_fro_ld=rd, Rd_fro_checker=nzc.get("Rd_fro"), Rd_ld_rounding_bound=bnd_ld, Rd_double_rounding_bound=bnd_d,
                   XZ_ld=float(xzn), XZ_checker=nzc.get("XZ"), lmin_Z=nzc["lmin_Z"], eig_rounding_Z=nzc.get("eig_rounding_Z"),
                   checker_dimacs=nzc.get("dimacs_node3", nzc.get("dimacs")), checker_max_abs_dimacs=nzc.get("max_abs_dimacs_node3", nzc.get("max_abs_dimacs")))
        res["native_z"] = nat
    else:
        res["Zr_rounding_bound_double"] = bnd_d
    res.update(seconds_read=t_read, seconds_total=time.time() - t0)
    json.dump(res, open(a.out, "w"), indent=1)
    n_ = res.get("native_z") or {}
    print(f"exact_recheck: {os.path.basename(a.dat)}: CX {CX:.15e} (checker rel diff {res['CX_rel_diff']:.1e}), ||rp|| {res['rp_norm2_exact']:.3e} "
          f"(checker {chk['rp_norm2']:.3e}); native E {n_.get('max_abs_dimacs', float('nan')):.3e} (checker {n_.get('checker_max_abs_dimacs')}), "
          f"Rd {n_.get('Rd_fro_ld', float('nan')):.3e} (checker {n_.get('Rd_fro_checker')}, double bound {bnd_d:.1e}); recon E {rec['max_abs_dimacs']:.3e}; {res['seconds_total']:.0f} s")


if __name__ == "__main__":
    main()
