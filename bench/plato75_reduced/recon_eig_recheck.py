#!/usr/bin/env python3
"""The reduced-problem check (2026-11-20): lambda_min of Z := C - A*(y) formed in extended precision (exact_recheck's
accumulation) and rounded once to double, against the checker's lambda_min of its double Zr (np.bincount sums), for
the cells where the difference of the two Zr could move err4 across the threshold.
usage: recon_eig_recheck.py <problem> <solution prefix> <checker json> --out <json>"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.expanduser("~/cuSKY/tools")); sys.path.insert(0, os.path.expanduser("~/cuSKY/bench/plato75_reduced"))
import dimacs_check as dc          # noqa: E402
from exact_recheck import accum_ld  # noqa: E402

dat, pre, chkf, _, out = sys.argv[1:]
chk = json.load(open(chkf)); P = dc.read_problem(dat); X, y = dc.read_brisk(pre, P); y = np.asarray(y, float).ravel()
wts = np.where(P.con >= 0, y[np.maximum(P.con, 0)], 1.0)
lmins = []
for k, (kind, n) in enumerate(P.blocks):
    inblk = P.blk == k
    C_ld = accum_ld(P, k, np.flatnonzero(inblk & (P.con == -1)), wts)[0]; A_ld = accum_ld(P, k, np.flatnonzero(inblk & (P.con >= 0)), wts)[0]
    Zr = (C_ld - A_ld).astype(float)
    lmins.append(float(np.min(Zr)) if kind == 'l' else float(np.linalg.eigvalsh(Zr)[0]))
cm = chk["norms"]["C_max"]; lmin = min(lmins)
res = dict(problem=dat, solution=pre, lmin_Zr_ld=lmin, lmin_Zr_checker=chk["lmin_Z"], err4_ld=max(0.0, -lmin) / (1 + cm),
           err4_checker=max(0.0, -chk["lmin_Z"]) / (1 + cm), lmin_per_block=lmins)
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res))
