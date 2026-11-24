#!/usr/bin/env python3
"""Rank and tightness analysis of one returned point of the random-POP benchmark (bench/random_pop), from the original
SDP data and the solution files only (no solver code), next to the independent DIMACS check (tools/dimacs_check.py,
whose readers it reuses).

The moment matrix M (order s = C(n+2,2), basis v = monomials of degree <= 2 in the dataset's order, v_1 = 1,
v_{1+i} = x_i):
  _moment.mat: M = X, the primal matrix (cuSKY: the -x file; cuLoRADS: U U' of the saved factor);
  _sos.mat:    M = Z = C - A*(y), the dual slack (C = E_11, no constraint touches entry (1,1): M_11 = 1; the dataset's
               README: the moments are y_a = -y(a-1)).
Reported: the eigenvalues (largest five, smallest), lambda_2 / lambda_1, the numerical rank #{lambda_i > r lambda_1} for
r = 1e-2, 1e-4, 1e-6, 1e-8, and the relative rank-one residual ||M - lambda_1 u_1 u_1'||_F / ||M||_F.
The candidate minimizer x_hat = M(1, 2:n+1) / M(1,1) (first-order moments), and x_eig from the leading eigenvector
(u_1(2:n+1) / u_1(1)); f at both, evaluated exactly from the sidecar's coefficients (_pop.mat: f(x) = sum x_i^4 + sum_t
g_coef(t) prod_k x_{g_terms(t,k)}), in the variant's own scale and in the original one (f_raw(alpha z) = alpha^4 f(z)).
Objectives (the check's <C,X> and b'y, the problem as read): moment f = <C,X> (primal) and b'y (dual); SOS
f = f0 - <C,X> (primal) and f0 - b'y (dual); in the original scale times alpha^4.
usage: tightness.py PROBLEM.mat POP.mat (--brisk PREFIX | --culorads OUT.mat) --check CHECK.json --out OUT.json"""
import argparse, json, math, os, sys, time
import numpy as np
import scipy.io as sio
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import dimacs_check as dc  # noqa: E402


def pop_scalar(p, k):
    return float(np.asarray(p[k], float).ravel()[0])


def poly_value(p, x):
    """f(x) = sum_i x_i^4 + sum_t g_coef(t) prod_k x_{g_terms(t,k)} (0 = none), math.fsum of the terms."""
    x = np.asarray(x, float).ravel()
    T = np.asarray(p["g_terms"], np.int64); g = np.asarray(p["g_coef"], float).ravel()
    xe = np.concatenate(([1.0], x))                       # index 0 = none -> factor 1
    terms = g * xe[T[:, 0]] * xe[T[:, 1]] * xe[T[:, 2]]
    return math.fsum(np.concatenate((x ** 4, terms)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem"); ap.add_argument("pop")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--brisk"); g.add_argument("--culorads")
    ap.add_argument("--check", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    form = "sos" if a.problem.endswith("_sos.mat") else "moment"
    p = sio.loadmat(a.pop)
    n = int(pop_scalar(p, "n")); alpha = pop_scalar(p, "alpha"); f0 = pop_scalar(p, "f0"); flocal = pop_scalar(p, "f_local")
    basis = np.asarray(p["basis"], np.int64)
    res = dict(problem=a.problem, pop=a.pop, form=form, n=n, alpha=alpha, f0=f0, f_local_variant=flocal,
               f_local_raw=alpha ** 4 * flocal, solution=a.brisk or a.culorads, solver=("cusky" if a.brisk else "culorads"))
    try:
        chk = json.load(open(a.check))
    except (OSError, ValueError) as ex:
        chk = {}; res["check_note"] = f"check unreadable: {ex}"
    try:
        # the basis must start with 1, x_1, ..., x_n for x_hat = M(1, 2:n+1)
        if not (np.all(basis[0] == 0) and np.all(basis[1:n + 1, 0] == np.arange(1, n + 1)) and np.all(basis[1:n + 1, 1:] == 0)):
            raise ValueError("unexpected basis order")
        P = dc.read_problem(a.problem)
        if a.brisk:
            X, y = dc.read_brisk(a.brisk, P)
        else:
            X, y, _ = dc.read_culorads(a.culorads, P, 1.0)
            fac = (chk.get("dual_scale") or {}).get("factor")
            if fac: y = np.asarray(y, float) / fac          # the check's dual rescaling (only b'y below would use it)
        if form == "moment":
            M = np.asarray(X[0], float)
        else:
            M = np.asarray(P.C()[0] - P.Aty(np.asarray(y, float))[0], float)
        if not np.all(np.isfinite(M)): raise ValueError("non-finite moment matrix")
        M = (M + M.T) / 2
        w, V = np.linalg.eigh(M)
        w = w[::-1]; V = V[:, ::-1]
        l1 = float(w[0])
        tot = float(np.sqrt(np.sum(w * w)))
        rest = float(np.sqrt(np.sum(w[1:] * w[1:])))
        u1 = V[:, 0]
        res.update(valid=True, M11=float(M[0, 0]), trace=float(np.trace(M)), lambda_top=[float(v) for v in w[:5]], lambda_min=float(w[-1]),
                   lambda1=l1, lambda2=float(w[1]), ratio21=(float(w[1]) / l1 if l1 > 0 else None),
                   rank={f"{r:.0e}": int(np.sum(w > r * l1)) for r in (1e-2, 1e-4, 1e-6, 1e-8)} if l1 > 0 else None,
                   rank1_resid=(rest / tot if tot > 0 else None), eig_rounding=float(dc.EPS * M.shape[0] * max(abs(w[0]), abs(w[-1]))))
        xh = M[0, 1:n + 1] / M[0, 0] if M[0, 0] != 0 else np.full(n, np.nan)
        xe = u1[1:n + 1] / u1[0] if u1[0] != 0 else np.full(n, np.nan)
        res["x_hat"] = [float(v) for v in xh]
        for key, x in (("x_hat", xh), ("x_eig", xe)):
            if np.all(np.isfinite(x)):
                fv = poly_value(p, x)
                res[f"f_variant_at_{key}"] = fv; res[f"f_raw_at_{key}"] = alpha ** 4 * fv
                res[f"norm_{key}_raw"] = float(alpha * np.linalg.norm(x))
            else:
                res[f"f_variant_at_{key}"] = None; res[f"f_raw_at_{key}"] = None
    except (OSError, ValueError, KeyError, IndexError) as ex:
        res.update(valid=False, reason=f"{type(ex).__name__}: {ex}")
    if chk.get("valid"):
        CX, by = chk["CX"], chk["by"]
        fp, fd = (CX, by) if form == "moment" else (f0 - CX, f0 - by)
        res.update(f_primal_variant=fp, f_dual_variant=fd, f_primal_raw=alpha ** 4 * fp, f_dual_raw=alpha ** 4 * fd)
    res["seconds"] = time.time() - t0
    json.dump(res, open(a.out, "w"), indent=1)
    print(f"tightness: {os.path.basename(a.problem)} " + (f"lambda2/lambda1 {res['ratio21']:.2e} rank(1e-6) {res['rank']['1e-06']} "
          f"f_raw(x_hat) {res.get('f_raw_at_x_hat')} f_primal_raw {res.get('f_primal_raw')} f_local_raw {res['f_local_raw']}" if res.get("valid") else f"INVALID ({res.get('reason')})"))


if __name__ == "__main__":
    main()
