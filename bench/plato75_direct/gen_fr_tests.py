#!/usr/bin/env python3
"""Small SDPA problems on which BRISK applies facial reduction, for the tests of the PSD-lifted native Z (2026-11-18).
Each is built from a feasible point on the face, with C positive definite (bounded, strictly dual feasible), and has a
known property of the lift:
  fr1: one block, X_11 = 0 (a deletion: T selects, orthonormal): the lifted Z is the reduced Z embedded, row/column 1 zero;
  fr2: one block, X_11 = 0 and (e2 - e3)' X (e2 - e3) = 0 (a rank-one face: T not orthonormal): the lifted Z annihilates
       u = e2 - e3 and e1 (Z u = 0, Z e1 = 0);
  fr3: two SDP blocks with a deletion each and an LP block with x_2 = 0 (LP selection): Z of the deleted indices zero;
  fr4: two reduction steps: X_11 = 0 exposes e1 at depth 1; u'Xu + 2 e1'Xu = 0 (u = e2 - e3, indefinite before the
       first step) becomes u'Xu = 0 on the face and exposes u at depth 2 (a rank-one face: T not orthonormal);
  fr5: symmetry with facial reduction: order 8, every matrix a symmetric circulant (the dihedral group of order 16),
       <J, X> = 0 (X 1 = 0); with -symmin 1 the reduction splits the block into Fourier pieces and the facial reduction
       removes the trivial one: Z 1 = 0;
  fr6: an index no data touches (the 5th; C_5j = 0): the presolve removes the unused index (a deletion; the residual is 0
       there), and with -dualize 1 the dual form's facial reduction removes it from the dual form's primal (= Z).
usage: gen_fr_tests.py OUTDIR      (writes fr1..fr6.dat-s and fr_tests.json with the expected properties)"""
import json, os, sys
import numpy as np

rng = np.random.default_rng(20261118)


def sym(n):
    A = rng.standard_normal((n, n)); return (A + A.T) / 2


def write(path, blocks, rows, b, C):
    """blocks: [('s', n) | ('l', n)]; rows: list of per-block matrices (vectors for LP); C: per block (SDPA F0 = -C)"""
    m = len(rows)
    with open(path, "w") as f:
        f.write(f"\"facial-reduction test\n{m}\n{len(blocks)}\n" + " ".join(str(-n if t == 'l' else n) for t, n in blocks) + "\n")
        f.write(" ".join(f"{v:.17g}" for v in b) + "\n")
        for c, mats in enumerate([[-x for x in C]] + rows):
            for k, (t, n) in enumerate(blocks):
                M = mats[k]
                if t == 'l':
                    for i in range(n):
                        if M[i] != 0: f.write(f"{c} {k + 1} {i + 1} {i + 1} {M[i]:.17g}\n")
                else:
                    for i in range(n):
                        for j in range(i, n):
                            if M[i, j] != 0: f.write(f"{c} {k + 1} {i + 1} {j + 1} {M[i, j]:.17g}\n")


def psd_on(n, zero_dirs):
    """a random positive definite matrix on the orthogonal complement of zero_dirs (trace 1)"""
    Q = np.eye(n)
    for u in zero_dirs:
        u = u / np.linalg.norm(u); Q = Q - np.outer(u, u)
    w, V = np.linalg.eigh(Q); B = V[:, w > 0.5]
    G = rng.standard_normal((B.shape[1], B.shape[1])); X = B @ (G @ G.T + np.eye(B.shape[1])) @ B.T
    return X / np.trace(X)


def problem(blocks, faces, nrand):
    """faces: per block, the face constraints: SDP a list of vectors u (u'Xu = 0), LP a list of indices (x_i = 0)"""
    X0 = []
    for (t, n), fz in zip(blocks, faces):
        if t == 'l': x = np.abs(rng.standard_normal(n)) + 0.5; x[list(fz)] = 0; X0.append(x / x.sum())
        else: X0.append(psd_on(n, fz))
    rows, b = [], []
    for k, ((t, n), fz) in enumerate(zip(blocks, faces)):           # the face constraints
        for u in fz:
            mats = [np.zeros(nn) if tt == 'l' else np.zeros((nn, nn)) for tt, nn in blocks]
            if t == 'l': mats[k][u] = 1.0
            else: mats[k] = np.outer(u, u)
            rows.append(mats); b.append(0.0)
    mats = [np.ones(nn) if tt == 'l' else np.eye(nn) for tt, nn in blocks]   # the trace of each block = its point's
    for k in range(len(blocks)):
        mk = [np.zeros(nn) if tt == 'l' else np.zeros((nn, nn)) for tt, nn in blocks]; mk[k] = mats[k]
        rows.append(mk); b.append(float(np.sum(X0[k]) if blocks[k][0] == 'l' else np.trace(X0[k])))
    for _ in range(nrand):                                             # random constraints through the point
        mk = [np.abs(rng.standard_normal(nn)) * (rng.random(nn) < 0.6) if tt == 'l' else sym(nn) for tt, nn in blocks]
        rows.append(mk); b.append(float(sum(np.sum(mk[k] * X0[k]) for k in range(len(blocks)))))
    C = [np.ones(nn) + 0.2 * np.abs(rng.standard_normal(nn)) if tt == 'l' else np.eye(nn) + 0.15 * sym(nn) for tt, nn in blocks]
    return rows, b, C


def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    e = lambda n, i: np.eye(n)[i]
    spec = {}
    blocks = [('s', 5)]; faces = [[e(5, 0)]]
    rows, b, C = problem(blocks, faces, 3); write(os.path.join(out, "fr1.dat-s"), blocks, rows, b, C)
    spec["fr1"] = dict(zero_dirs={"1": [list(e(5, 0))]})
    blocks = [('s', 5)]; u = e(5, 1) - e(5, 2); faces = [[e(5, 0), u]]
    rows, b, C = problem(blocks, faces, 3); write(os.path.join(out, "fr2.dat-s"), blocks, rows, b, C)
    spec["fr2"] = dict(zero_dirs={"1": [list(e(5, 0)), list(u)]})
    blocks = [('s', 4), ('s', 3), ('l', 3)]; faces = [[e(4, 3)], [e(3, 0)], [1]]
    rows, b, C = problem(blocks, faces, 3); write(os.path.join(out, "fr3.dat-s"), blocks, rows, b, C)
    spec["fr3"] = dict(zero_dirs={"1": [list(e(4, 3))], "2": [list(e(3, 0))]}, lp_zero={"3": [1]})
    # fr4: depth 2
    n = 5; u = e(n, 1) - e(n, 2); X0 = psd_on(n, [e(n, 0), u])
    A1 = np.outer(e(n, 0), e(n, 0)); A2 = np.outer(u, u) + np.outer(e(n, 0), u) + np.outer(u, e(n, 0))
    rows = [[A1], [A2], [np.eye(n)]]; b = [0.0, 0.0, float(np.trace(X0))]
    for _ in range(3):
        M = sym(n); rows.append([M]); b.append(float(np.sum(M * X0)))
    C = [np.eye(n) + 0.15 * sym(n)]
    write(os.path.join(out, "fr4.dat-s"), [('s', n)], rows, b, C)
    spec["fr4"] = dict(zero_dirs={"1": [list(e(n, 0)), list(u)]}, depth=2)
    # fr5: dihedral symmetry, X 1 = 0
    n = 8; S = np.roll(np.eye(n), 1, axis=1); B = S + S.T; B2 = S @ S + (S @ S).T
    lam = np.array([0, 1.0, 0.7, 0.5, 0.9, 0.5, 0.7, 1.0])          # lam_k = lam_{n-k}: a real symmetric circulant
    F = np.array([[np.exp(2j * np.pi * j * k / n) for k in range(n)] for j in range(n)]) / np.sqrt(n)
    X0 = np.real(F @ np.diag(lam) @ F.conj().T); X0 = (X0 + X0.T) / 2; X0 /= np.trace(X0)
    rows = [[np.ones((n, n))], [np.eye(n)], [B]]; b = [0.0, 1.0, float(np.sum(B * X0))]
    C = [np.eye(n) + 0.3 * B + 0.1 * B2]
    write(os.path.join(out, "fr5.dat-s"), [('s', n)], rows, b, C)
    spec["fr5"] = dict(zero_dirs={"1": [list(np.ones(n))]}, options="-symmin 1")
    # fr6: the 5th index untouched by the data
    n = 5; X0 = np.zeros((n, n)); X0[:4, :4] = psd_on(4, [])
    rows, b = [], []
    I4 = np.zeros((n, n)); I4[:4, :4] = np.eye(4); rows.append([I4]); b.append(float(np.trace(X0)))
    for _ in range(4):
        M = np.zeros((n, n)); M[:4, :4] = sym(4); rows.append([M]); b.append(float(np.sum(M * X0)))
    Cm = np.zeros((n, n)); Cm[:4, :4] = np.eye(4) + 0.15 * sym(4)
    write(os.path.join(out, "fr6.dat-s"), [('s', n)], rows, b, [Cm])
    spec["fr6"] = dict(zero_dirs={"1": [list(e(n, 4))]}, options_dual="-dualize 1")
    json.dump(spec, open(os.path.join(out, "fr_tests.json"), "w"), indent=1)
    print("written:", sorted(spec))


if __name__ == "__main__":
    main()
