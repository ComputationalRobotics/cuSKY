#!/usr/bin/env python3
"""Unit tests of tools/dimacs_check.py's native-Z check and its fail-closed readers (2026-11-18, Direct-IPM experiment).

A small SDPA problem with two PSD blocks and an LP block is written to a temporary directory together with a point
(X, y) and a dual slack Z = C - A*(y) - Rd with a chosen, nonzero dual residual Rd. The tests check that
  * the reconstructed-Z errors are those of the formulas (err3 = 0),
  * the native-Z errors use the given Z: err3 = ||Rd||_F / (1 + ||C||_max), err4 and err6 with Z, err1, err2, err5 as
    in the reconstructed check, Rd recovered exactly,
  * every fail-closed case gives native_z.valid = false (missing or unvouched metadata, a block not native, a malformed
    or incomplete matrix file) or an invalid solution (malformed X).
usage: python3 tools/test_dimacs_check.py      (exit status 0: all passed)"""
import json, math, os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dimacs_check as dc  # noqa: E402

rng = np.random.default_rng(20261118)
fails = []


def ok(cond, name):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)


def sym(n):
    A = rng.standard_normal((n, n)); return (A + A.T) / 2


def write_sdpa(path, m, blocks, b, F):
    """F[c][k]: matrix (or LP vector) of constraint c (0 = F0) on block k; SDPA: C = -F0."""
    with open(path, "w") as f:
        f.write(f"\"test problem\n{m}\n{len(blocks)}\n" + " ".join(str(-n if kind == 'l' else n) for kind, n in blocks) + "\n")
        f.write(" ".join(f"{v:.17g}" for v in b) + "\n")
        for c in range(m + 1):
            for k, (kind, n) in enumerate(blocks):
                M = F[c][k]
                if kind == 'l':
                    for i in range(n):
                        if M[i] != 0: f.write(f"{c} {k + 1} {i + 1} {i + 1} {M[i]:.17g}\n")
                else:
                    for i in range(n):
                        for j in range(i, n):
                            if M[i, j] != 0: f.write(f"{c} {k + 1} {i + 1} {j + 1} {M[i, j]:.17g}\n")


def write_blocks(path, blocks, B, lines_extra=()):
    with open(path, "w") as f:
        for k, (kind, n) in enumerate(blocks):
            if kind == 'l':
                for i in range(n): f.write(f"{k + 1} {i + 1} {i + 1} {B[k][i]:.17g}\n")
            else:
                for i in range(n):
                    for j in range(i, n): f.write(f"{k + 1} {i + 1} {j + 1} {B[k][i, j]:.17g}\n")
        for ln in lines_extra: f.write(ln + "\n")


def main():
    d = tempfile.mkdtemp(prefix="test_dimacs_check_")
    blocks = [('s', 4), ('s', 3), ('l', 2)]
    m = 5
    F = []
    for c in range(m + 1):
        F.append([sym(4), sym(3), rng.standard_normal(2)])
    b = rng.standard_normal(m)
    prob = os.path.join(d, "p.dat-s"); write_sdpa(prob, m, blocks, b, F)
    P = dc.read_problem(prob)
    C = [-F[0][0], -F[0][1], -F[0][2]]
    # a point: X PSD (with a slightly negative eigenvalue in block 2), y, and Z = C - A*(y) - Rd
    G = rng.standard_normal((4, 4)); X1 = G @ G.T
    w, V = np.linalg.eigh(sym(3)); X2 = V @ np.diag(np.abs(w) - np.array([1e-3, 0, 0])) @ V.T
    X = [X1, X2, np.abs(rng.standard_normal(2))]
    y = rng.standard_normal(m)
    Aty = [sum(y[i] * F[i + 1][k] for i in range(m)) for k in range(3)]
    Zr = [C[k] - Aty[k] for k in range(3)]
    Rd = [1e-3 * sym(4), 2e-3 * sym(3), 1e-3 * rng.standard_normal(2)]
    Zn = [Zr[k] - Rd[k] for k in range(3)]
    pre = os.path.join(d, "sol"); write_blocks(pre + ".X", blocks, X)
    np.savetxt(pre + ".y", y, fmt="%.17g")
    zf = os.path.join(d, "sol.Zn"); write_blocks(zf, blocks, Zn)
    nlines = lambda p: sum(1 for _ in open(p))
    meta = dict(format="cusky-native-z/1", native_z_available=True, source=dict(test=True), file_lines=nlines(zf),
                blocks=[dict(block=k + 1, native=True, map="identity (test)") for k in range(3)])
    json.dump(meta, open(zf + ".meta.json", "w"))

    # --- the formulas
    Xr = dc.read_brisk_blocks(pre + ".X", P.blocks); yr = np.loadtxt(pre + ".y")
    Zread, zm, why = dc.read_native_z(zf, zf + ".meta.json", P)
    ok(why is None and Zread is not None, "native Z with its metadata reads")
    r = dc.check(P, Xr, yr, Zread, zm)
    nr = P.norms(); Cmax = nr["C_max"]; bmax = nr["b_max"]
    CX = sum(np.sum(C[k] * X[k]) for k in range(3)); by = float(b @ y); den = 1 + abs(CX) + abs(by)
    AX = np.array([sum(np.sum(F[i + 1][k] * X[k]) for k in range(3)) for i in range(m)])
    e1 = np.linalg.norm(AX - b) / (1 + bmax)
    lminX = min(np.linalg.eigvalsh(X1)[0], np.linalg.eigvalsh(X2)[0], X[2].min()); e2 = max(0.0, -lminX) / (1 + bmax)
    rdf = math.sqrt(sum(np.sum(R * R) for R in Rd)); e3 = rdf / (1 + Cmax)
    lminZn = min(np.linalg.eigvalsh(Zn[0])[0], np.linalg.eigvalsh(Zn[1])[0], Zn[2].min()); e4 = max(0.0, -lminZn) / (1 + Cmax)
    e5 = (CX - by) / den; e6 = sum(np.sum(X[k] * Zn[k]) for k in range(3)) / den
    lminZr = min(np.linalg.eigvalsh(Zr[0])[0], np.linalg.eigvalsh(Zr[1])[0], Zr[2].min())
    e6r = sum(np.sum(X[k] * Zr[k]) for k in range(3)) / den
    close = lambda a, bb, t=1e-10: abs(a - bb) <= t * max(1.0, abs(bb))
    ok(r["valid"] and r["dimacs"][2] == 0.0, "reconstructed: err3 = 0")
    ok(all(close(a, bb) for a, bb in zip(r["dimacs"], [e1, e2, 0.0, max(0.0, -lminZr) / (1 + Cmax), e5, e6r])), "reconstructed: the six formulas")
    nz = r["native_z"]
    ok(nz["valid"], "native: valid")
    ok(all(close(a, bb) for a, bb in zip(nz["dimacs"], [e1, e2, e3, e4, e5, e6])), "native: the six formulas (err3 = ||Rd||_F/(1+||C||_max))")
    ok(close(nz["Rd_fro"], rdf, 1e-12), "native: ||Rd||_F recovered from the data")
    ok(nz["dimacs"][2] > 0, "native: nonzero err3 with a nonzero Rd")
    ok(close(nz["dimacs_brisk_norm"][2], rdf / (1 + nr["C_1"])), "native: sum-normalized err3")
    ok(close(nz["max_abs_dimacs"], max(abs(v) for v in [e1, e2, e3, e4, e5, e6])), "native: max |err|")
    # Z equal to the reconstruction: native = reconstructed, err3 = 0
    zf0 = os.path.join(d, "sol0.Zn"); write_blocks(zf0, blocks, Zr); json.dump(dict(meta, file_lines=nlines(zf0)), open(zf0 + ".meta.json", "w"))
    Z0, zm0, _ = dc.read_native_z(zf0, zf0 + ".meta.json", P); r0 = dc.check(P, Xr, yr, Z0, zm0)
    ok(r0["native_z"]["Rd_fro"] < 1e-12 and all(close(a, bb, 1e-9) for a, bb in zip(r0["native_z"]["dimacs"], r0["dimacs"])),
       "native Z = C - A*(y): the native errors equal the reconstructed ones")

    # --- fail closed (native)
    def nat_invalid(zpath, mpath, name):
        Zx, _, w = dc.read_native_z(zpath, mpath, P); ok(Zx is None and bool(w), f"fail closed: {name} ({w})")
    nat_invalid(zf, os.path.join(d, "missing.json"), "no metadata file")
    for name, mm in [("native_z_available false", dict(meta, native_z_available=False, reason="facial reduction")),
                     ("native_z_available missing", {k: v for k, v in meta.items() if k != "native_z_available"}),
                     ("a block not native", dict(meta, blocks=[dict(block=1, native=True), dict(block=2, native=False, map="FR: not unique"), dict(block=3, native=True)])),
                     ("block count mismatch", dict(meta, blocks=meta["blocks"][:2])),
                     ("no file_lines", {k: v for k, v in meta.items() if k != "file_lines"})]:
        p = os.path.join(d, "m_" + name.replace(" ", "_") + ".json"); json.dump(mm, open(p, "w")); nat_invalid(zf, p, name)
    bad = {"5 columns": ["1 1 1 1 0.5"], "block out of range": ["4 1 1 0.5"], "index out of range": ["1 5 5 0.5"],
           "LP off-diagonal": ["3 1 2 0.5"], "duplicate entry": ["1 2 1 0.5"], "NaN": ["1 1 2 nan"], "non-integer index": ["1 1.5 2 0.5"]}
    for name, extra in bad.items():
        p = os.path.join(d, "bad_" + name.replace(" ", "_") + ".Zn"); write_blocks(p, blocks, Zn, extra)
        mp = p + ".meta.json"; json.dump(dict(meta, file_lines=nlines(p)), open(mp, "w"))   # (the line count matches: the content fails)
        nat_invalid(p, mp, name)
    p = os.path.join(d, "trunc.Zn"); open(p, "w").write("".join(open(zf).readlines()[:7]))   # a truncated copy
    nat_invalid(p, zf + ".meta.json", "truncated file (line count differs from the metadata)")
    p = os.path.join(d, "short.Zn"); open(p, "w").write("1 1 1 0.5\n")      # a lone line, vouched for: unlisted entries are 0
    Zt, _, wt = dc.read_native_z(p, p + ".meta.json", P) if json.dump(dict(meta, file_lines=1), open(p + ".meta.json", "w")) is None else (None, None, None)
    ok(Zt is not None, "a complete sparse file (unlisted entries zero, line count vouched) reads")
    nat_invalid(os.path.join(d, "nofile.Zn"), zf + ".meta.json", "no matrix file")

    # --- the command line: native requested, metadata missing -> native_z.valid false, the reconstructed check stands
    py = sys.executable
    out = os.path.join(d, "cli.json")
    subprocess.run([py, "-I", os.path.join(HERE, "dimacs_check.py"), prob, "--brisk", pre, "--native-z", zf, "--native-z-meta",
                    os.path.join(d, "missing.json"), "--out", out, "--no-hash"], check=True, capture_output=True)
    rc = json.load(open(out))
    ok(rc["valid"] and rc["native_z"]["valid"] is False and "metadata" in rc["native_z"]["reason"], "CLI: metadata missing -> native invalid, reconstructed valid")
    subprocess.run([py, "-I", os.path.join(HERE, "dimacs_check.py"), prob, "--brisk", pre, "--native-z", zf, "--out", out, "--no-hash"],
                   check=True, capture_output=True)
    rc = json.load(open(out))
    ok(rc["native_z"]["valid"] and close(rc["native_z"]["dimacs"][2], e3), "CLI: native check with the default metadata path")
    # a malformed X: the whole check is invalid (and the native one with it)
    write_blocks(pre + "bad.X", blocks, X, ["9 1 1 1.0"]); np.savetxt(pre + "bad.y", y)
    subprocess.run([py, "-I", os.path.join(HERE, "dimacs_check.py"), prob, "--brisk", pre + "bad", "--native-z", zf, "--out", out, "--no-hash"],
                   check=True, capture_output=True)
    rc = json.load(open(out))
    ok(rc["valid"] is False and rc["native_z"]["valid"] is False, "CLI: malformed X -> invalid, native invalid")
    print(f"test_dimacs_check: {len(fails)} failure(s)" + (": " + "; ".join(fails) if fails else ""))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
