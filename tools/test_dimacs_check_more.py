#!/usr/bin/env python3
"""More regression tests of tools/dimacs_check.py (2026-11-23, the structured Direct-IPM task, P4):

  * a biomedP-like dense constraint (one block of order 60, 1,830 distinct terms of mixed magnitude that cancel to a
    residual ~1e-11 of their size): the checker's A_1(X) - b_1 equals the exact rational value (fractions.Fraction)
    rounded once, where a running sum in double does not;
  * sparse duplicates: a problem whose entries are split into duplicates (dyadic values, so the sums are exact) checks
    bitwise like the coalesced one, and reports duplicates_coalesced; a solution file with an entry given twice is
    refused (fail closed);
  * zero norms: b = 0 and C = 0 give the denominators 1 (node3 and sum normalizations), the errors of the definitions;
  * PSD eigenvalue rounding: X = v v' (exactly PSD, rank one): err2 stays within the reported eigenvalue rounding scale;
    X - 1e-6 I gives err2 = 1e-6 / (1 + max|b|) to the rounding scale;
  * values next to the thresholds: max |DIMACS| = t (1 -/+ 1e-6) for t = 1e-4, 1e-6, 1e-8 is computed to better than
    1e-12 relative, so the verdict max |DIMACS| <= t (bench/plato75/scoring.py) is the designed one on both sides.
usage: python3 tools/test_dimacs_check_more.py      (exit status 0: all passed)"""
import json, math, os, subprocess, sys, tempfile
from pathlib import Path
from fractions import Fraction
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dimacs_check as dc  # noqa: E402

rng = np.random.default_rng(20261124)
fails = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)


def lp_problem(Arows, b, c):
    """an LP block of len(c) variables: min c'x, A x = b"""
    con, blk, i, j, v = [], [], [], [], []
    for q, cv in enumerate(c):
        if cv != 0: con.append(-1); blk.append(0); i.append(q); j.append(q); v.append(cv)
    for r, row in enumerate(Arows):
        for q, a in enumerate(row):
            if a != 0: con.append(r); blk.append(0); i.append(q); j.append(q); v.append(a)
    return dc.Problem(len(b), [('l', len(c))], b, np.array(con), np.array(blk), np.array(i), np.array(j), np.array(v, float), dict(format="test"))


def main():
    tmp = tempfile.mkdtemp(prefix="test_dimacs_check_more_")
    with tempfile.TemporaryDirectory() as fixture_dir:
        root = Path(fixture_dir)
        f = root / "comments.dat-s"
        f.write_text('1\n" 98 header revisions\n1\n-1\n* previous value 42\n0\n'
                     '1 1 1 1 1e16\n* 2 3 4 5 6\n1 1 1 1 1\n1 1 1 1 -1e16\n')
        prob = dc.read_sdpa(str(f))
        ok(prob.b.tolist() == [0.0] and prob.v.tolist() == [1.0] and prob.duplicates == 2,
           "SDPA comments and cancellation in duplicate entries")
        f.write_text('1\n2\n2 -1\n0\n1 1 1 1 1\n0 1 1 1 2\n0 1 2 2 -1e16\n0 2 1 1 1\n')
        prob = dc.read_sdpa(str(f))
        Z = [np.diag([-2.0, 1e16]), np.array([-1.0])]
        X = [np.zeros((2, 2)), np.zeros(1)]
        ok(not dc.check(prob, X, np.zeros(1), Zn=Z)["native_z"]["psd_pass"],
           "native slack checks each cone at its own rounding scale")
        zfile, xfile = root / "z", root / "x"
        zfile.write_text("1 1 1 -2\n1 2 2 1e16\n2 1 1 -1\n")
        xfile.write_text("1 1 1 0\n")
        rd = dict(blocks=[dict(type="sdp", n=2), dict(type="lp", n=1)],
                  z_file=str(zfile), x_file=str(xfile), z_lines=3, x_lines=1)
        ok(dc.reduced_check({"reduced": rd}, None)["psd_pass_reduced"] is False,
           "reduced slack checks each cone at its own rounding scale")
        from scipy.io import savemat
        f.write_text('1\n1\n1\n1\n1 1 1 1 1\n')
        mat, log, report = root / "point.mat", root / "run.log", root / "check.json"
        savemat(mat, dict(primal_sdp=np.array([[1.0]]), dual=np.array([0.])))
        log.write_text("dual objective value │ 0.000000e+00\n")
        cmd = [sys.executable, str(Path(HERE) / "dimacs_check.py"), str(f), "--culorads",
               str(mat), "--culorads-log", str(log), "--out", str(report)]
        run = subprocess.run(cmd, capture_output=True, text=True)
        ok(run.returncode == 0 and "unavailable" in run.stdout and json.loads(report.read_text())["valid"],
           "checker CLI prints an undefined log-objective ratio")
    # ---------------------------------------------------------------- a biomedP-like dense cancelling constraint
    n = 60
    iu, ju = np.triu_indices(n)
    mag = 10.0 ** rng.uniform(-2, 4, iu.size)
    A1 = rng.standard_normal(iu.size) * mag
    S = rng.standard_normal((n, n)); X = S @ S.T
    xu = X[iu, ju]
    w = np.where(iu == ju, 1.0, 2.0)                             # off-diagonal entries count twice in <A_1, X>
    exact = sum((Fraction(float(a)) * Fraction(float(wt)) * Fraction(float(x)) for a, wt, x in zip(A1, w, xu)), Fraction(0))
    b1 = float(exact) + 3e-11 * float(np.sum(np.abs(A1 * w * xu)) / iu.size)   # a residual far below the terms
    want = exact - Fraction(b1)
    P = dc.Problem(1, [('s', n)], [b1], np.zeros(iu.size, int), np.zeros(iu.size, int), iu, ju, A1, dict(format="test"))
    CX, rp, _ = P.residual(P.flat([X]))
    naive = float(np.sum(A1 * w * xu)) - b1
    ok(rp[0] == float(want), f"dense cancellation: A_1(X) - b_1 = {rp[0]:.17g}, exact {float(want):.17g} (running sum {naive:.3g})")
    ok(rp[0] != naive or abs(naive - float(want)) == 0, "dense cancellation: the running sum differs (the defect this guards)")
    # ---------------------------------------------------------------- duplicates
    m, nb = 3, 4
    con = np.array([-1, -1, 0, 0, 1, 2, 2]); blk = np.zeros(7, int); i = np.array([0, 1, 0, 2, 1, 3, 2]); j = np.array([0, 2, 0, 3, 1, 3, 3])
    v = np.array([1.5, -0.25, 2.0, 0.5, 1.0, 0.75, -1.25])
    P0 = dc.Problem(m, [('s', nb)], [1.0, 2.0, -0.5], con, blk, i, j, v, dict(format="test"))
    # the same with three entries split into two (0.75 = 0.5 + 0.25, 2.0 = 1.5 + 0.5, -0.25 = -0.125 - 0.125)
    con2 = np.concatenate((con, [2, 0, -1])); blk2 = np.zeros(10, int)
    i2 = np.concatenate((i, [3, 0, 1])); j2 = np.concatenate((j, [3, 0, 2]))
    v2 = v.copy(); v2[5] = 0.5; v2[2] = 1.5; v2[1] = -0.125
    v2 = np.concatenate((v2, [0.25, 0.5, -0.125]))
    P1 = dc.Problem(m, [('s', nb)], [1.0, 2.0, -0.5], con2, blk2, i2, j2, v2, dict(format="test"))
    S = rng.standard_normal((nb, nb)); Xd = S @ S.T; yd = rng.standard_normal(m)
    r0 = dc.check(P0, [Xd], yd); r1 = dc.check(P1, [Xd], yd)
    ok(r0["dimacs"] == r1["dimacs"] and r0["dimacs_brisk_norm"] == r1["dimacs_brisk_norm"] and r0["CX"] == r1["CX"],
       "duplicates: summed, the check identical to the coalesced problem")
    ok(P1.duplicates == 3 and P1.summary()["duplicates_coalesced"] == 3, f"duplicates: reported ({P1.duplicates})")
    fp = os.path.join(tmp, "dup.X")
    open(fp, "w").write("1 1 1 2.0\n1 1 2 0.5\n1 2 2 3.0\n1 1 2 0.5\n1 3 3 1.0\n1 4 4 1.0\n")
    try:
        dc.read_brisk_blocks(fp, [('s', nb)]); ok(False, "solution file with an entry given twice: refused")
    except ValueError as e:
        ok("twice" in str(e), f"solution file with an entry given twice: refused ({e})")
    # ---------------------------------------------------------------- zero norms: b = 0, C = 0
    Pz = lp_problem([[1.0, -1.0]], [0.0], [0.0, 0.0])
    xz = np.array([1.0, 1.0 + 2.0 ** -20]); yz = np.array([0.5])
    rz = dc.check(Pz, [xz], yz)
    nr = Pz.norms()
    e1 = 2.0 ** -20; e4 = 0.5; e6 = (-0.5 * 1.0 + 0.5 * (1.0 + 2.0 ** -20))
    want = [e1, 0.0, 0.0, e4, 0.0, e6]
    ok(nr["b_max"] == 0 and nr["C_max"] == 0 and all(abs(a - w_) <= 1e-15 * max(1, abs(w_)) for a, w_ in zip(rz["dimacs_node3"], want)),
       f"zero norms: node3 errors {rz['dimacs_node3']} = {want}")
    ok(all(abs(a - w_) <= 1e-15 * max(1, abs(w_)) for a, w_ in zip(rz["dimacs"], want)) and rz["dimacs"] == rz["dimacs_brisk_norm"],
       "zero norms: the default (sum) errors equal (denominators 1)")
    # ---------------------------------------------------------------- PSD eigenvalue rounding
    n = 40
    vv = rng.standard_normal(n); Xr = np.outer(vv, vv)
    iu, ju = np.triu_indices(n)
    A = rng.standard_normal(iu.size)
    Pp = dc.Problem(1, [('s', n)], [float(np.sum(np.where(iu == ju, 1, 2) * A * Xr[iu, ju]))], np.zeros(iu.size, int), np.zeros(iu.size, int), iu, ju, A, dict(format="test"))
    rp_ = dc.check(Pp, [Xr], np.array([0.0]))
    bm = Pp.norms()["b_max"]
    ok(rp_["dimacs_node3"][1] * (1 + bm) <= rp_["eig_rounding_X"] + 1e-300, f"rank-one PSD X: err2 {rp_['dimacs_node3'][1]:.2e} within the rounding scale {rp_['eig_rounding_X']:.2e} / (1 + max|b|)")
    Xm = Xr - 1e-6 * np.eye(n)
    rm = dc.check(Pp, [Xm], np.array([0.0]))
    ok(abs(rm["dimacs_node3"][1] * (1 + bm) - 1e-6) <= rm["eig_rounding_X"] + 1e-300, f"X - 1e-6 I: err2 (1 + max|b|) = {rm['dimacs_node3'][1] * (1 + bm):.6e} = 1e-6 to the rounding scale")
    b1p = Pp.norms()["b_1"]
    ok(abs(rm["dimacs"][1] * (1 + b1p) - 1e-6) <= rm["eig_rounding_X"] + 1e-300, f"X - 1e-6 I, default (sum): err2 (1 + sum|b|) = {rm['dimacs'][1] * (1 + b1p):.6e} = 1e-6")
    # ---------------------------------------------------------------- next to the thresholds
    for t in (1e-4, 1e-6, 1e-8):
        for side, f in (("below", 1 - 1e-6), ("above", 1 + 1e-6)):
            # A = [1], b = 1, c = 0, y = 0: err1 = |x - 1| / 2 and all other errors 0
            Pt = lp_problem([[1.0]], [1.0], [0.0])
            x = 1.0 + 2.0 * t * f
            rt = dc.check(Pt, [np.array([x])], np.array([0.0]))
            exact_e = (x - 1.0) / 2.0                            # x - 1 is exact (Sterbenz), so is / 2
            mx = rt["max_abs_dimacs"]
            ok(mx == exact_e and (mx <= t) == (side == "below") and rt["max_abs_dimacs_brisk_norm"] == exact_e and rt["max_abs_dimacs_node3"] == exact_e,
               f"threshold {t:g}, {side}: max |DIMACS| {mx:.17g} -> qualifies {mx <= t}")
    scale = 1e170
    value = scale * (1 + 1e-6)
    scaled = dc.check(lp_problem([[1.0]], [scale], [0.0]), [np.array([value])], np.array([0.0]))
    ok(scaled["valid"] and scaled["max_abs_dimacs"] == abs(value - scale) / (1 + scale),
       "scaled primal residual stays finite when squaring would overflow")
    print(f"test_dimacs_check_more: {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
