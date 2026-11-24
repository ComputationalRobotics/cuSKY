#!/usr/bin/env python3
"""Unit tests of tools/dimacs_check.py's exact sums, free variables and many-block path (2026-11-23).

  * cancellation: a constraint whose terms cancel (1e16 + 1 - 1e16) has the exact residual (a running sum in double
    loses the 1); <C,X> likewise; an entry of C - A*(y) with the same cancellation is exact in extended precision;
  * free variables: a SeDuMi .mat with K.f, K.l and K.s (written with scipy.io.savemat) and a point (x as BRISK writes
    it for a SeDuMi input: one value per line, [x_f; x_l; vec(X_s)]) give the errors of the definitions, computed here
    independently with numpy: free variables have dual slack 0, so err3 = ||c_f - A_f'y||_2 / (1 + ||c||_max), and
    err2, err4, err6 involve only the LP and PSD blocks;
  * many blocks: 3000 PSD blocks of order 3 and 1 of order 5 against a per-block brute force; a "block i j value" file
    with its lines shuffled reads the same as in order.
usage: python3 tools/test_dimacs_check_exact.py      (exit status 0: all passed)"""
import math, os, sys, tempfile, time
import numpy as np
import scipy.io as sio
import scipy.sparse as sp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dimacs_check as dc  # noqa: E402

rng = np.random.default_rng(20261123)
fails = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)


def close(a, b, rtol=1e-12, atol=1e-14):
    return abs(a - b) <= atol + rtol * max(abs(a), abs(b))


def main():
    tmp = tempfile.mkdtemp(prefix="test_dimacs_check_exact_")
    # ---------------------------------------------------------------- cancellation (an LP block of 3, m = 2)
    # A_1 = diag(1e16, 1, -1e16), b_1 = 1, x = (1, 1, 1): A_1 x - b_1 = 0 exactly; a running sum gives -1
    # A_2 = diag(0, 1, 0), b_2 = 1.  C = diag(1e16, 1, -1e16): <C,x> = 1 exactly; a running sum gives 0
    # y = (1, 0.5): C - A*(y) = (1e16 - 1e16, 1 - 1 - 0.5, -1e16 + 1e16) = (0, -0.5, 0)
    con = np.array([-1, -1, -1, 0, 0, 0, 1]); blk = np.zeros(7, int); i = np.array([0, 1, 2, 0, 1, 2, 1]); j = i.copy()
    v = np.array([1e16, 1.0, -1e16, 1e16, 1.0, -1e16, 1.0])
    P = dc.Problem(2, [('l', 3)], [1.0, 1.0], con, blk, i, j, v, dict(format="test"))
    X = [np.array([1.0, 1.0, 1.0])]
    CX, rp, _ = P.residual(X)
    naive = float(np.bincount(np.array([0, 0, 0]), weights=np.array([1e16, 1.0, -1e16]))[0]) - 1.0
    ok(rp[0] == 0.0 and rp[1] == 0.0, f"cancellation: exact residual 0 (a running sum gives {naive})")
    ok(CX == 1.0, f"cancellation: <C,x> = 1 exactly (got {CX})")
    _, AXv, _ = P.AX(X)
    ok(AXv[0] == 1.0 and AXv[1] == 1.0, "AX: exactly rounded A(x)")
    Zr = P.zrecon([1.0, 0.5])[0]
    ok(np.array_equal(Zr, np.array([0.0, -0.5, 0.0])), f"C - A*(y) in extended precision: {Zr}")
    ok(dc.exact_dot([1e16, 1.0, -1e16], [1.0, 1.0, 1.0]) == 1.0, "exact_dot: 1e16 + 1 - 1e16 = 1")
    # ---------------------------------------------------------------- free variables (SeDuMi .mat)
    nf, nl, ns, m = 3, 2, [2, 3], 6
    N = nf + nl + sum(n * n for n in ns)
    A = np.zeros((m, N)); c = np.zeros(N)
    o = nf + nl
    A[:, :o] = rng.standard_normal((m, o)); c[:o] = rng.standard_normal(o)
    for n in ns:                                   # symmetric data on the PSD blocks (SeDuMi's column-major vec)
        for r in range(m):
            S = rng.standard_normal((n, n)); S = S + S.T; A[r, o:o + n * n] = S.ravel(order="F")
        S = rng.standard_normal((n, n)); c[o:o + n * n] = (S + S.T).ravel(order="F"); o += n * n
    b = rng.standard_normal(m)
    path = os.path.join(tmp, "free.mat")
    sio.savemat(path, dict(A=sp.csc_matrix(A), b=b.reshape(-1, 1), c=c.reshape(-1, 1),
                           K=dict(f=float(nf), l=float(nl), q=np.zeros((1, 0)), s=np.array([float(n) for n in ns]))))
    P = dc.read_problem(path)
    ok([k for k, n in P.blocks] == ['f', 'l', 's', 's'] and P.summary()["free_size"] == nf, f"K.f read: blocks {P.blocks}")
    x = rng.standard_normal(N); o = nf + nl
    for n in ns:                                   # a symmetric X with a negative eigenvalue
        S = rng.standard_normal((n, n)); x[o:o + n * n] = (S @ S.T - 0.3 * np.eye(n)).ravel(order="F"); o += n * n
    y = rng.standard_normal(m)
    np.savetxt(os.path.join(tmp, "free.X"), x, fmt="%.17g"); np.savetxt(os.path.join(tmp, "free.y"), y, fmt="%.17g")
    Xb, yb = dc.read_brisk(os.path.join(tmp, "free"), P)
    res = dc.check(P, Xb, yb)
    # the definitions, independently: z = c - A'y; free part is the dual residual; cones from z
    z = c - A.T @ y
    rpv = A @ x - b; bmax = np.max(np.abs(b)); cmax = np.max(np.abs(c)); b1 = np.sum(np.abs(b))
    lams_x, lams_z, xz = [], [], 0.0; o = nf
    for kind, n in [('l', nl)] + [('s', n) for n in ns]:
        if kind == 'l':
            lams_x.append(np.min(x[o:o + n])); lams_z.append(np.min(z[o:o + n])); xz += x[o:o + n] @ z[o:o + n]; o += n
        else:
            Xm = x[o:o + n * n].reshape(n, n, order="F"); Zm = z[o:o + n * n].reshape(n, n, order="F")
            lams_x.append(np.linalg.eigvalsh(Xm)[0]); lams_z.append(np.linalg.eigvalsh(Zm)[0]); xz += np.sum(Xm * Zm); o += n * n
    cx = c @ x; by = b @ y; den = 1 + abs(cx) + abs(by)
    # primary: Z := C - A*(y) on every variable; z_f must be 0 (cone {0}): -max|z_f| joins lambda_min, x_f'z_f joins <X,Z>
    want = [np.linalg.norm(rpv) / (1 + bmax), max(0, -min(lams_x)) / (1 + bmax), 0.0,
            max(0, -min(min(lams_z), -np.max(np.abs(z[:nf])))) / (1 + cmax), (cx - by) / den, (xz + x[:nf] @ z[:nf]) / den]
    got = res["dimacs_node3"]
    ok(all(close(a, w, 1e-10) for a, w in zip(got, want)), "free variables: the six errors (node3, Z := C - A*(y)) = the definitions:\n     got  "
       + " ".join(f"{a:.6e}" for a in got) + "\n     want " + " ".join(f"{w:.6e}" for w in want))
    # alternative: z_f := 0: the residual in err3 (2-norm), err4 and err6 over the cone blocks
    want0 = [want[0], want[1], np.linalg.norm(z[:nf]) / (1 + cmax), max(0, -min(lams_z)) / (1 + cmax), want[4], xz / den]
    got0 = res["free"]["zero_slack"]["dimacs_node3"]
    ok(all(close(a, w, 1e-10) for a, w in zip(got0, want0)), "free variables: the z_f := 0 convention:\n     got  "
       + " ".join(f"{a:.6e}" for a in got0) + "\n     want " + " ".join(f"{w:.6e}" for w in want0))
    ok(close(res["dimacs_brisk_norm"][0], np.linalg.norm(rpv) / (1 + b1), 1e-10), "free variables: sum-normalized err1")
    ok(close(res["free"]["dual_residual_max_abs"], np.max(np.abs(z[:nf])), 1e-10) and res["free"]["n"] == nf, "free variables: residual max")
    ok(close(res["free"]["xz_free"], x[:nf] @ z[:nf], 1e-10, 1e-12), "free variables: x_f'z_f")
    ok(res["max_abs_dimacs_node3"] == max(abs(v) for v in got), "max |DIMACS| (node3)")
    # the default (sum): the same errors with 1 + ||b||_1 and 1 + ||C||_1 (the checker's ||C||_1: the full symmetric matrices)
    nrm = res["norms"]; sb, sc = (1 + bmax) / (1 + nrm["b_1"]), (1 + cmax) / (1 + nrm["C_1"])
    want_s = [want[0] * sb, want[1] * sb, 0.0, want[3] * sc, want[4], want[5]]
    ok(res["normalization"] == "sum" and all(close(a, w, 1e-10) for a, w in zip(res["dimacs"], want_s)) and res["max_abs_dimacs"] == max(abs(v) for v in res["dimacs"]),
       "free variables: the six errors in the default (sum) normalization")
    want0_s = [want0[0] * sb, want0[1] * sb, want0[2] * sc, want0[3] * sc, want0[4], want0[5]]
    ok(all(close(a, w, 1e-10) for a, w in zip(res["free"]["zero_slack"]["dimacs"], want0_s)), "free variables: z_f := 0, default (sum) normalization")
    # a hand case where the free variable decides err4: K.f = 1, K.l = 1, A = [1 1], b = 1, c = (2, 3), x = (0.5, 0.5),
    # y = 1: z = c - A'y = (1, 2); z_f = 1 violates {0}: err4 = 1/(1 + 3); err6 = (0.5*1 + 0.5*2)/(1 + 2.5 + 1);
    # with z_f := 0: err3 = 1/(1 + 3), err4 = 0, err6 = 0.5*2/4.5
    p2 = os.path.join(tmp, "hand.mat")
    sio.savemat(p2, dict(A=sp.csc_matrix(np.array([[1.0, 1.0]])), b=np.array([[1.0]]), c=np.array([[2.0], [3.0]]),
                         K=dict(f=1.0, l=1.0, q=np.zeros((1, 0)), s=np.zeros((1, 0)))))
    P2 = dc.read_problem(p2)
    r2 = dc.check(P2, [np.array([0.5]), np.array([0.5])], np.array([1.0]))
    w2 = [0.0, 0.0, 0.0, 0.25, 1.5 / 4.5, 1.5 / 4.5]; w0 = [0.0, 0.0, 0.25, 0.0, 1.5 / 4.5, 1.0 / 4.5]
    ok(all(close(a, w) for a, w in zip(r2["dimacs_node3"], w2)) and all(close(a, w) for a, w in zip(r2["free"]["zero_slack"]["dimacs_node3"], w0)),
       f"hand case (node3): free variable decides err4: {r2['dimacs_node3']} / z_f := 0: {r2['free']['zero_slack']['dimacs_node3']}")
    # default (sum): ||b||_1 = 1, ||C||_1 = 2 + 3 = 5: err4 = 1/6; z_f := 0: err3 = 1/6
    w2s = [0.0, 0.0, 0.0, 1.0 / 6.0, 1.5 / 4.5, 1.5 / 4.5]; w0s = [0.0, 0.0, 1.0 / 6.0, 0.0, 1.5 / 4.5, 1.0 / 4.5]
    ok(all(close(a, w) for a, w in zip(r2["dimacs"], w2s)) and all(close(a, w) for a, w in zip(r2["free"]["zero_slack"]["dimacs"], w0s)),
       f"hand case (default, sum): {r2['dimacs']} / z_f := 0: {r2['free']['zero_slack']['dimacs']}")
    nz = dc.check_native(P, P.flat(Xb), [np.zeros(n) if k in 'lf' else np.zeros((n, n)) for k, n in P.blocks], None, {}, None)
    ok(nz.get("valid") is False and "free" in nz.get("reason", ""), "native Z with free variables: refused")
    # ---------------------------------------------------------------- many blocks
    orders = [3] * 3000 + [5]
    blocks = [('s', n) for n in orders]; m = 40
    con, blk, ii, jj, vv = [], [], [], [], []
    for k, n in enumerate(orders):
        for c_ in [-1] + list(rng.choice(m, size=3, replace=False)):
            for a in range(n):
                for b_ in range(a, n):
                    if rng.random() < 0.5: con.append(c_); blk.append(k); ii.append(a); jj.append(b_); vv.append(rng.standard_normal())
    bvec = rng.standard_normal(m)
    P = dc.Problem(m, blocks, bvec, np.array(con), np.array(blk), np.array(ii), np.array(jj), np.array(vv), dict(format="test"))
    Xs = []
    for n in orders: S = rng.standard_normal((n, n)); Xs.append(S @ S.T)
    yv = rng.standard_normal(m)
    t0 = time.time(); res = dc.check(P, Xs, yv); dt = time.time() - t0
    # brute force per block
    Cm = [np.zeros((n, n)) for n in orders]; Am = [[np.zeros((n, n)) for n in orders] for _ in range(m)]
    for c_, k, a, b_, val in zip(con, blk, ii, jj, vv):
        M = Cm[k] if c_ < 0 else Am[c_][k]; M[a, b_] += val
        if a != b_: M[b_, a] += val
    ax = np.array([sum(np.sum(Am[r][k] * Xs[k]) for k in range(len(orders))) for r in range(m)])
    Zb = [Cm[k] - sum(yv[r] * Am[r][k] for r in range(m)) for k in range(len(orders))]
    cxb = sum(np.sum(Cm[k] * Xs[k]) for k in range(len(orders))); byb = bvec @ yv; den = 1 + abs(cxb) + abs(byb)
    lz = min(np.linalg.eigvalsh(Z)[0] for Z in Zb); lx = min(np.linalg.eigvalsh(Xk)[0] for Xk in Xs)
    nr = P.norms()
    want = [np.linalg.norm(ax - bvec) / (1 + nr["b_max"]), max(0, -lx) / (1 + nr["b_max"]), 0.0, max(0, -lz) / (1 + nr["C_max"]),
            (cxb - byb) / den, sum(np.sum(Xs[k] * Zb[k]) for k in range(len(orders))) / den]
    ok(all(close(a, w, 1e-9, 1e-13) for a, w in zip(res["dimacs_node3"], want)), f"many blocks (3001): the six errors (node3) = per-block brute force ({dt:.2f} s)")
    C1b = sum(float(np.sum(np.abs(Cm[k]))) for k in range(len(orders))); b1b = float(np.sum(np.abs(bvec)))
    want_s = [np.linalg.norm(ax - bvec) / (1 + b1b), max(0, -lx) / (1 + b1b), 0.0, max(0, -lz) / (1 + C1b), want[4], want[5]]
    ok(all(close(a, w, 1e-9, 1e-13) for a, w in zip(res["dimacs"], want_s)), "many blocks: the six errors in the default (sum) normalization = brute force")
    ok(dt < 30, f"many blocks: check took {dt:.2f} s")
    # a "block i j value" file, lines shuffled
    lines = []
    for k, Xk in enumerate(Xs):
        n = Xk.shape[0]
        for a in range(n):
            for b_ in range(a, n): lines.append(f"{k + 1} {a + 1} {b_ + 1} {Xk[a, b_]:.17g}")
    rng.shuffle(lines)
    fp = os.path.join(tmp, "many.X"); open(fp, "w").write("\n".join(lines) + "\n")
    Xr = dc.read_brisk_blocks(fp, blocks)
    up = lambda M: np.triu(M) + np.triu(M, 1).T                # what the file holds: the upper triangle, mirrored
    ok(all(np.array_equal(Xr[k], up(Xs[k])) for k in range(len(Xs))), "shuffled block file reads exactly")
    print(f"test_dimacs_check_exact: {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
