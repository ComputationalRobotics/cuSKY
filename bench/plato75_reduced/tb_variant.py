#!/usr/bin/env python3
"""The reduced-problem check (2026-11-20): a sensitivity variant for a reduced problem that contains BRISK's trace-bound
row (tr(X) + s = R, added by the presolve before facial reduction, R a large a-priori bound: 1.7e7 to 2e9 on PLATO).
Taken literally, node3's err1 and err2 divide by 1 + max|b| = 1 + R there, which makes them meaningless. BRISK itself
excludes R from its norms and measures that row relative to R (problem.c, 4.30). The variant does the same:
  err1_tb = max( ||(A(X) - b)_i, i not the row||_2 / (1 + max_{i not the row} |b_i|),  |(A(X) - b)_row| / (1 + R) )
  err2_tb = max(0, -lambda_min(X)) / (1 + max_{i not the row} |b_i|)
err3 to err6 are the checker's (their normalizations do not involve b). Same data, same point, same native Z~ as the
checker's result (<checks>/<config>/<instance>.red.json), whose values are reused; only err1 and err2 are recomputed.
usage: tb_variant.py <problem .dat-s> <solution prefix (.X, .y)> <reduced meta.json> <checker .red.json> --out <json>"""
import json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.expanduser("~/cuSKY/tools"))
import dimacs_check as dc   # noqa: E402  (the same readers and AX as the check)


def main():
    if len(sys.argv) != 7 or sys.argv[5] != "--out": sys.exit(__doc__)
    dat, pre, metaf, chkf, _, out = sys.argv[1:]
    meta = json.load(open(metaf)); chk = json.load(open(chkf))
    R = float((meta.get("problem") or {}).get("trace_bound_rhs") or 0.0)
    res = dict(problem=dat, solution=pre, trace_bound_rhs=R)
    if R == 0.0:
        res.update(applicable=False); json.dump(res, open(out, "w"), indent=1); return
    P = dc.read_problem(dat)
    X, y = dc.read_brisk(pre, P)
    CX, AXv, scale = P.AX(X)
    rp = AXv - P.b
    rows = np.flatnonzero(P.b == R)
    oth = np.ones(P.m, bool); oth[rows] = False
    bmax = float(np.max(np.abs(P.b[oth]))) if oth.any() else 0.0
    e1_rows = float(np.linalg.norm(rp[oth])) / (1.0 + bmax)
    e1_tb = float(np.max(np.abs(rp[rows]))) / (1.0 + R) if rows.size else 0.0
    lminX = min(dc.eig_info(B)[0] for B in X)
    e2 = max(0.0, -lminX) / (1.0 + bmax)
    nz = chk.get("native_z") or {}
    out_n = None
    if nz.get("valid"):
        e = list(nz.get("dimacs_node3", nz["dimacs"])); e[0] = max(e1_rows, e1_tb); e[1] = e2
        out_n = dict(dimacs=e, max_abs_dimacs=max(abs(v) for v in e))
    er = list(chk.get("dimacs_node3", chk.get("dimacs")) or [0.0] * 6); er[0] = max(e1_rows, e1_tb); er[1] = e2
    res.update(applicable=True, rows=[int(r) + 1 for r in rows], b_max_without_row=bmax, b_max_literal=float(np.max(np.abs(P.b))),
               err1_other_rows=e1_rows, err1_row_relative_to_R=e1_tb, row_residual=[float(rp[r]) for r in rows],
               lmin_X=lminX, err2=e2, native_z=out_n, reconstructed=dict(dimacs=er, max_abs_dimacs=max(abs(v) for v in er)),
               literal=dict(native=nz.get("max_abs_dimacs_node3", nz.get("max_abs_dimacs")), reconstructed=chk.get("max_abs_dimacs_node3", chk.get("max_abs_dimacs"))))
    json.dump(res, open(out, "w"), indent=1)
    print(f"tb_variant: R {R:.3e}, rows {res['rows']}: err1 {e1_rows:.2e} (other rows) / {e1_tb:.2e} (the row / R), err2 {e2:.2e}; "
          f"native E {out_n['max_abs_dimacs'] if out_n else float('nan'):.2e} (literal {nz.get('max_abs_dimacs_node3', nz.get('max_abs_dimacs'))})")


if __name__ == "__main__":
    main()
