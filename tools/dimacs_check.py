#!/usr/bin/env python3
"""Unified independent DIMACS check of a returned point on the ORIGINAL problem data (cuSKY vs cuLoRADS, bench/plato75).

No solver code is used. The same rules apply to every solver.

Problem data (the input file both solvers read):
  * SDPA sparse (.dat-s, also .dat): min <C,X> s.t. <A_i,X> = b_i, X in K, with C = -F0, A_i = F_i, b = the file's
    c vector (the SDPA dual, BRISK's reading). Negative block sizes are diagonal (LP) blocks.
  * SeDuMi MAT (.mat; v4/v5/v7 via scipy, v7.3 via h5py): A (m x N) or At (N x m), b, c, K with K.f, K.l and K.s
    (K.q, K.r are rejected: no instance has them). min c'x s.t. A x = b, x in K = R^f x R^l_+ x S^s_+ ...; a PSD block is
    vectorized column-major (n^2 entries) and symmetrized: <A_i,X> uses (A_i + A_i')/2 and <C,X> uses (C + C')/2.
    Free variables (K.f, 2026-11-23): no cone constraint on x_f (err2 does not involve them); their dual cone is {0}.
    The reconstructed convention below (Z := C - A*(y), err3 = 0, the same rule for every solver) defines Z on them too,
    z_f = c_f - A_f'y, which must be 0: its violation enters err4 as max_j |z_f,j| (lambda_min of the split pair
    (z_f, -z_f), as a solver that splits x_f = x+ - x- measures it: BRISK/cuSKY), and err6 = <X,Z> over all variables
    (x_f'z_f included). The alternative convention z_f := 0 (the slack a solver with native free variables returns: the
    residual c_f - A_f'y goes to err3 as a 2-norm, err4 and err6 over the cone blocks only) is reported under the key
    free.zero_slack. The two agree when c_f = A_f'y; their err6 differ by x_f'z_f / (1 + |<C,X>| + |b'y|).

Solutions:
  * --brisk PREFIX: the files PREFIX.X, PREFIX.y written by BRISK/cuSKY (-x, -y): lines "block i j value" (1-based).
  * --culorads FILE.out.mat: cuLoRADS 1.1.0's saved solution: primal_sdp (low-rank factors U_k, X_k = U_k U_k'),
    primal_lp, dual (y). --dual-sign: the sign that maps cuLoRADS's dual vector onto y of the form above (+1 for both
    .dat-s and SeDuMi .mat inputs, established on the smoke tests). --culorads-log LOG: the run's log; the saved dual
    is 10^j times the original problem's dual, j an integer with 0 <= j <= k after k re-optimization rounds (usually
    j = min(k,3); not always), so it is divided by 10^j, j identified from b'y_saved / (the log's dual objective)
    being an exact power of ten (fallback 10^min(k,3), flagged) and b'y / (the log's dual objective) is recorded as a cross-check ("dual_scale").

Errors (the six DIMACS errors of the 7th DIMACS Challenge):
  err1 = ||A(X) - b||_2 / (1 + ||b||_1)
  err2 = max(0, -lambda_min,K(X)) / (1 + ||b||_1)
  err3 = ||A*(y) + Z - C|| / (1 + ||C||_1)          = 0: Z := C - A*(y) for every solver
  err4 = max(0, -lambda_min,K(Z)) / (1 + ||C||_1)
  err5 = (<C,X> - b'y) / (1 + |<C,X>| + |b'y|)
  err6 = <X,Z> / (1 + |<C,X>| + |b'y|)
||b||_1 = sum_i |b_i| and ||C||_1 = sum_ij |C_ij| over the full symmetric matrices (LP and free parts as vectors): the
sum normalization, BRISK's (problem.c:1772 of BRISK 1.6.5), so the values reproduce cuSKY's printed errors.
lambda_min,K is the smallest eigenvalue over the PSD blocks and the smallest LP component. The DIMACS error of a point
is max_j |err_j|. The sum normalization is the default since revision 2026-11-24: the keys dimacs and max_abs_dimacs
(also in native_z and free.zero_slack) hold it, normalization = "sum" says so, and dimacs_brisk_norm /
max_abs_dimacs_brisk_norm keep the same values under their earlier names. Until 2026-11-23 dimacs and max_abs_dimacs
held the max-abs normalization of plato.asu.edu/dimacs/node3.html (||b||_max and ||C||_max, the largest absolute
entries), which is still reported as dimacs_node3 / max_abs_dimacs_node3; a reader of both revisions takes the node3
values as d.get("max_abs_dimacs_node3", d["max_abs_dimacs"]) (a file without the key normalization is the earlier
layout). Also reported: diagnostics: objectives, eigenvalue ranges, the rounding scale eps * n * max|lambda| of each
eigenvalue computation, sum |X_ij Z_ij| (the rounding scale of <X,Z>), traces, the input's SHA-256.

Two dual-slack conventions (2026-11-18, the Direct-IPM experiment):
  * reconstructed (all earlier results; the top-level keys dimacs, max_abs_dimacs, ...): Z := C - A*(y), so err3 = 0;
  * native (--native-z, cuSKY only; key native_z): the solver's own Z of the returned iterate, as exported with its
    metadata. Then err3 = ||C - A*(y) - Z||_F / (1 + ||C||_1) is evaluated from the data (Rd = C - A*(y) - Z, the full
    symmetric matrices, LP blocks as vectors), err4 and err6 use that Z, and err1, err2, err5 are unchanged. Z - Zr = -Rd
    exactly. The two conventions measure different notions of dual feasibility: a comparison of a native-Z result with
    a reconstructed-Z result (cuLoRADS, which has no Z) is asymmetric and is labelled so.
  The native check fails closed: without the metadata file, with native_z_available not true, with a block not
  marked native, or with a malformed matrix file, native_z.valid is false and no native errors are given.
The matrix readers fail closed on malformed files (wrong columns, out-of-range or non-integer block/index, off-diagonal
LP entry, duplicated entry, non-finite value); a well-formed file reads exactly as before.

Summation (2026-11-23; until then each sum was a running sum in input order, np.bincount, which on a dense problem with
cancellation loses more than it measures: biomedP after facial reduction, ||A(X) - b||_2 = 1.39e-7 where the exact
value is 2.8e-11):
  * <C,X>, each A_i(X) - b_i and b'y are exact: every product is split into its rounded value and its rounding error
    (Dekker's TwoProduct) and each constraint's terms are added with math.fsum, so each result is the exact value of
    the data and the point, rounded once;
  * C - A*(y) (the reconstructed Z, the native check's residual C - A*(y) - Z) is accumulated entry by entry in x87
    extended precision (eps 1.1e-19), products included, and rounded once; an a posteriori bound of that rounding is
    reported (Zr_rounding_bound_fro); <X,Z> is summed in extended precision.
  * the eigenvalues (err2, err4) are LAPACK's in double precision, as before (eig_rounding_*: eps * n * max|lambda|).
AX_rounding_scale keeps its meaning: eps * max_i sum_j |A_ij X_j|, the rounding a running sum would incur (the sums here
are exact). Blocks of equal order are processed together (problems with thousands of small blocks).

usage: dimacs_check.py PROBLEM (--brisk PREFIX [--native-z ZFILE [--native-z-meta META]] |
                                --culorads FILE.out.mat [--dual-sign +1|-1] [--culorads-log LOG])
                       [--out result.json] [--no-hash]
       dimacs_check.py PROBLEM --summary            (the problem's dimensions and norms only)"""
import argparse, hashlib, json, math, os, re, sys, time
import numpy as np

EPS = np.finfo(float).eps
LD = np.longdouble
EPS_LD = float(np.finfo(LD).eps)
_SPLIT = 134217729.0                                       # 2^27 + 1: Dekker's splitting constant for doubles
REVISION = "2026-11-28 (sum normalization; adaptive accurate dual reconstruction)"
NORMALIZATION = "sum"


def two_prod(a, b):
    """Dekker's TwoProduct, elementwise: (p, e) with p = fl(a*b) and a*b = p + e exactly (no fma needed; exact while
    |a|, |b| < 2^995 and no partial product underflows: true for any data of the benchmarks)."""
    p = a * b
    c = _SPLIT * a; ah = c - (c - a); al = a - ah
    c = _SPLIT * b; bh = c - (c - b); bl = b - bh
    return p, ((ah * bh - p) + ah * bl + al * bh) + al * bl


def _group_fsum(p, e, bounds, extra=None):
    """For each group g (the slice bounds[g]:bounds[g+1] of the terms p and their errors e, plus extra[g] if given): the
    exactly rounded sum (math.fsum)."""
    out = np.empty(len(bounds) - 1)
    for g in range(len(bounds) - 1):
        a, b = bounds[g], bounds[g + 1]
        t = p[a:b].tolist(); t += e[a:b].tolist()
        if extra is not None: t.append(float(extra[g]))
        out[g] = math.fsum(t)
    return out


def exact_dot(a, b):
    """The exactly rounded sum of a_i * b_i (TwoProduct + math.fsum)."""
    a, b = np.asarray(a, float).ravel(), np.asarray(b, float).ravel()
    with np.errstate(over="ignore", invalid="ignore", under="ignore"):
        p, e = two_prod(a, b)
    try:
        if np.all(np.isfinite(e)) and not np.any((a != 0) & (b != 0) & (np.abs(p) < 2.0**-968)):
            return math.fsum(np.concatenate((p, e)).tolist())
    except OverflowError:
        pass
    from fractions import Fraction
    return float(sum((Fraction(float(x)) * Fraction(float(y)) for x, y in zip(a, b)), Fraction()))



# ----------------------------------------------------------------------------------------------- problem readers
def _sum_duplicates(terms):
    try:
        return math.fsum(terms)
    except OverflowError:
        # The exact final sum may be finite even when a prefix overflows.
        from fractions import Fraction
        return float(sum(Fraction.from_float(float(t)) for t in terms))


class Problem:
    """min <C,X> s.t. A(X) = b, X in K. blocks: list of ('s', n) or ('l', n). Constraint and objective entries are
    upper-triangular (i <= j) coefficients of symmetric matrices: an off-diagonal entry v at (i,j) means v at (i,j)
    and at (j,i). con = -1 marks C."""
    def __init__(self, m, blocks, b, con, blk, i, j, v, source):
        self.m, self.blocks, self.b, self.source = m, blocks, np.asarray(b, float), source
        con, blk, i, j, v = (np.asarray(a) for a in (con, blk, i, j, v))
        lo, hi = np.minimum(i, j), np.maximum(i, j)
        # coalesce duplicates (summed) and drop explicit zeros
        key = np.lexsort((hi, lo, blk, con))
        con, blk, lo, hi, v = con[key], blk[key], lo[key], hi[key], v[key]
        if con.size:
            new = np.ones(con.size, bool)
            new[1:] = (con[1:] != con[:-1]) | (blk[1:] != blk[:-1]) | (lo[1:] != lo[:-1]) | (hi[1:] != hi[:-1])
            self.duplicates = int(con.size - new.sum())
            starts = np.flatnonzero(new)
            if self.duplicates:
                ends = np.r_[starts[1:], v.size]
                sums = v[starts].copy()
                for group in np.flatnonzero(ends - starts > 1):
                    sums[group] = _sum_duplicates(v[starts[group]:ends[group]])
                v = sums
            con, blk, lo, hi = con[starts], blk[starts], lo[starts], hi[starts]
        else:
            self.duplicates = 0
        nz = v != 0
        self.con, self.blk, self.i, self.j, self.v = con[nz].astype(np.int64), blk[nz].astype(np.int64), \
            lo[nz].astype(np.int64), hi[nz].astype(np.int64), v[nz].astype(float)
        # validation, vectorized (the problems have up to ~20,000 blocks): LP and free entries on the diagonal, indices
        # inside their block, constraint numbers in range
        self.kinds = np.array([kind for kind, n in blocks]) if blocks else np.zeros(0, dtype='<U1')
        self.ns = np.array([n for kind, n in blocks], dtype=np.int64)
        if self.con.size:
            if self.blk.min() < 0 or self.blk.max() >= len(blocks): raise ValueError("block number out of range")
            bk = self.kinds[self.blk]; bn = self.ns[self.blk]
            bad = np.flatnonzero((bk != 's') & (self.i != self.j))
            if bad.size: raise ValueError(f"{'LP' if bk[bad[0]] == 'l' else 'free'} block {self.blk[bad[0]] + 1} has off-diagonal entries")
            bad = np.flatnonzero((self.j >= bn) | (self.i < 0))
            if bad.size: raise ValueError(f"block {self.blk[bad[0]] + 1}: index out of range")
        if self.con.size and (self.con.max() >= m or self.con.min() < -1): raise ValueError("constraint index out of range")
        if self.con.size > 1 and np.any(np.diff(self.con) < 0): raise ValueError("internal: entries not ordered by constraint")
        # flat layout: block k occupies n (LP, free) or n*n (PSD: the full matrix, row-major) consecutive positions
        sizes = np.where(self.kinds == 's', self.ns * self.ns, self.ns) if blocks else np.zeros(0, np.int64)
        self.off = np.concatenate(([0], np.cumsum(sizes)))[:-1].astype(np.int64) if blocks else np.zeros(0, np.int64)
        self.flat_size = int(sizes.sum()) if blocks else 0
        if self.con.size:
            bk = self.kinds[self.blk]; bn = self.ns[self.blk]; ob = self.off[self.blk]
            self.offd = (bk == 's') & (self.i != self.j)
            self.fidx = ob + np.where(bk == 's', self.i * bn + self.j, self.i)       # each entry's (upper) position
            self.fidx_lo = (ob + self.j * bn + self.i)[self.offd]                     # the mirrored position
        else:
            self.offd = np.zeros(0, bool); self.fidx = np.zeros(0, np.int64); self.fidx_lo = np.zeros(0, np.int64)
        self.cbounds = np.searchsorted(self.con, np.arange(-1, m + 1))                # C, then constraints 0..m-1
        self.cone_pos = np.ones(self.flat_size, bool)                                 # positions of the LP and PSD blocks
        for k in np.flatnonzero(self.kinds == 'f'): self.cone_pos[self.off[k]:self.off[k] + self.ns[k]] = False

    # ---- the flat layout
    def flat(self, B):
        """Blocks (a list as the readers return: n x n arrays, vectors for LP and free) -> one flat double vector."""
        if len(B) != len(self.blocks): raise ValueError(f"{len(B)} blocks, the problem has {len(self.blocks)}")
        return np.concatenate([np.asarray(b, float).ravel() for b in B]) if B else np.zeros(0)

    def unflat(self, v):
        """A flat vector -> the list of blocks (views)."""
        return [v[o:o + n * n].reshape(n, n) if kind == 's' else v[o:o + n]
                for (kind, n), o in zip(self.blocks, self.off)]

    # ---- exact sums with the point X
    def _terms(self, xflat):
        w = np.where(self.offd, 2.0 * self.v, self.v)                                 # an off-diagonal entry counts twice
        return two_prod(w, xflat[self.fidx])

    def residual(self, X):
        """(<C,X>, A(X) - b, scale): exactly rounded (TwoProduct + math.fsum per constraint); scale_i = sum_j |A_ij X_j|
        (index 0: of C)."""
        p, e = self._terms(self.flat(X) if isinstance(X, list) else X)
        s = _group_fsum(p, e, self.cbounds, np.concatenate(([0.0], -self.b)))
        return s[0], s[1:], np.bincount(self.con + 1, weights=np.abs(p), minlength=self.m + 1)

    def AX(self, X):
        """(<C,X>, A(X), scale): exactly rounded (as residual, without b)."""
        p, e = self._terms(self.flat(X) if isinstance(X, list) else X)
        s = _group_fsum(p, e, self.cbounds)
        return s[0], s[1:], np.bincount(self.con + 1, weights=np.abs(p), minlength=self.m + 1)

    # ---- dense symmetric matrices from the data, accumulated in extended precision
    def dense_ld(self, weights_of_con):
        """sum over entries of w[con] * v on the flat layout (both triangles of a PSD block), in extended precision
        (products included); with each position's number of terms and sum of their absolute values (for the rounding
        bound). w is given per con: index 0 for C (con = -1), then constraints 0..m-1."""
        w = np.asarray(weights_of_con, float)[self.con + 1]
        t = w.astype(LD) * self.v.astype(LD)
        acc = np.zeros(self.flat_size, LD)
        np.add.at(acc, self.fidx, t); np.add.at(acc, self.fidx_lo, t[self.offd])
        a = np.abs(w * self.v)
        cnt = np.bincount(self.fidx, minlength=self.flat_size) + np.bincount(self.fidx_lo, minlength=self.flat_size)
        ab = np.bincount(self.fidx, weights=a, minlength=self.flat_size) + np.bincount(self.fidx_lo, weights=a[self.offd], minlength=self.flat_size)
        # A small long-double result can have lost all meaningful digits.
        # Group only ambiguous entries and recompute each from the original
        # binary64 factors, independently of the solver's implementation.
        bound = (cnt + 1) * EPS_LD * ab
        uncertain = (cnt > 1) & (bound > EPS * np.abs(acc)) & (ab > 0)
        selected = np.flatnonzero(uncertain[self.fidx])
        if selected.size:
            order = np.argsort(self.fidx[selected], kind="stable")
            selected = selected[order]
            positions = self.fidx[selected]
            starts = np.r_[0, np.flatnonzero(np.diff(positions)) + 1, selected.size]
            for start, end in zip(starts[:-1], starts[1:]):
                ix = selected[start:end]
                value = exact_dot(w[ix], self.v[ix])
                q = ix[0]
                acc[self.fidx[q]] = value
                if self.offd[q]:
                    # fidx_lo is compacted to off-diagonal entries.
                    acc[self.off[self.blk[q]] + self.j[q] * self.ns[self.blk[q]] + self.i[q]] = value
        return acc, cnt, ab

    def dense(self, weights_of_con):
        """Per block: the dense symmetric matrix (vector for LP and free blocks) sum over entries w[con] * v, accumulated
        in extended precision and rounded once (w given per con: index 0 for C, i.e. con = -1, then constraints 0..m-1)."""
        return self.unflat(self.dense_ld(weights_of_con)[0].astype(float))

    def C(self):
        w = np.zeros(self.m + 1); w[0] = 1.0
        return self.dense(w)

    def Aty(self, y):
        w = np.concatenate(([0.0], np.asarray(y, float)))
        return self.dense(w)

    def zrecon_ld(self, y):
        """C - A*(y) on the flat layout in extended precision, with the per-position term counts and sums of |terms|."""
        return self.dense_ld(np.concatenate(([1.0], -np.asarray(y, float).ravel())))

    def zrecon(self, y):
        """C - A*(y) per block (rounded once from the extended-precision sums)."""
        return self.unflat(self.zrecon_ld(y)[0].astype(float))

    def norms(self):
        Cv = self.v[self.con == -1]; off = (self.i != self.j)[self.con == -1]
        return dict(b_max=float(np.max(np.abs(self.b))) if self.m else 0.0, b_1=float(np.sum(np.abs(self.b))),
                    C_max=float(np.max(np.abs(Cv))) if Cv.size else 0.0,
                    C_1=float(np.sum(np.abs(Cv) * np.where(off, 2.0, 1.0))))

    def summary(self):
        s = [n for kind, n in self.blocks if kind == 's']; l = sum(n for kind, n in self.blocks if kind == 'l')
        f = sum(n for kind, n in self.blocks if kind == 'f')
        return dict(m=self.m, psd_blocks=len(s), psd_max=max(s) if s else 0, psd_sum=int(sum(s)),
                    psd_sizes=_compact(s), lp_size=int(l), free_size=int(f), nnz_C=int(np.sum(self.con == -1)),
                    nnz_A=int(np.sum(self.con >= 0)), duplicates_coalesced=self.duplicates, **self.norms())


def _compact(sizes):
    out, k = [], 0
    while k < len(sizes):
        r = k
        while r + 1 < len(sizes) and sizes[r + 1] == sizes[k]: r += 1
        out.append(f"{r - k + 1}x{sizes[k]}" if r > k else str(sizes[k])); k = r + 1
    return ",".join(out)


_SEP = re.compile(rb"[,{}()=\s]+")
_NUM = re.compile(rb"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eEdD][-+]?\d+)?")


def _nums(line):
    return [t.replace(b"D", b"e").replace(b"d", b"e") for t in _NUM.findall(line)]


def read_sdpa(path):
    data = open(path, "rb").read()
    pos, m, nb, sizes, c = 0, None, None, [], []
    # header: comment lines ('"' or '*'); m (first number of its line, trailing text such as "=mDIM" ignored);
    # the number of blocks (likewise); the block sizes; the m-vector (both may span lines)
    while m is None or nb is None or len(sizes) < nb or len(c) < m:
        if pos >= len(data): raise ValueError(f"{path}: truncated header")
        end = data.find(b"\n", pos); end = len(data) if end < 0 else end
        line = data[pos:end]; pos = end + 1
        s = line.strip()
        if not s or s[:1] in (b'"', b'*'): continue
        t = _nums(s)
        if not t: continue
        if m is None: m = int(float(t[0])); continue
        if nb is None: nb = int(float(t[0])); continue
        if len(sizes) < nb:
            take = t[:nb - len(sizes)]; sizes += [int(float(x)) for x in take]; t = t[len(take):]
        if len(sizes) == nb and t: c += [float(x) for x in t]
    c = np.array(c[:m])
    body = data[pos:].translate(bytes.maketrans(b",{}()=", b"      "))
    letters = re.search(rb"[A-CF-Za-cf-z]", body)   # anything but digits, signs, '.', e/E, d/D and spaces
    if letters or b"D" in body or b"d" in body or b'*' in body or b'"' in body:
        keep = []
        for ln in body.split(b"\n"):
            t = [x for x in _SEP.split(ln.strip()) if x]
            if len(t) >= 5 and all(re.fullmatch(rb"[-+]?\d+", x) for x in t[:4]):
                keep.append(b" ".join(t[:4] + [t[4].replace(b"D", b"e").replace(b"d", b"e")]))
        body = b"\n".join(keep)
    import io
    a = np.loadtxt(io.BytesIO(body), ndmin=2) if body.strip() else np.zeros((0, 5))
    if a.shape[1] < 5: raise ValueError(f"{path}: entry lines with {a.shape[1]} columns")
    a = a[:, :5]
    matno = a[:, 0].astype(np.int64); blk = a[:, 1].astype(np.int64) - 1
    i = a[:, 2].astype(np.int64) - 1; j = a[:, 3].astype(np.int64) - 1; v = a[:, 4].copy()
    blocks = [('l', -s) if s < 0 else ('s', s) for s in sizes]
    v[matno == 0] *= -1.0                                   # C = -F0
    return Problem(m, blocks, c, matno - 1, blk, i, j, v, dict(format="sdpa", file=path))


def _mat_load(path):
    head = open(path, "rb").read(128)
    if head.startswith(b"MATLAB 7.3"):
        import h5py
        f = h5py.File(path, "r")
        def get(name):
            if name not in f: return None
            o = f[name]
            if isinstance(o, h5py.Group) and "jc" in o:   # sparse: data, ir, jc (stored transposed for MATLAB)
                import scipy.sparse as sp
                jc, ir = o["jc"][()], o["ir"][()]
                dat = o["data"][()] if "data" in o else np.ones(ir.size)
                ncol = jc.size - 1; nrow = int(o.attrs.get("MATLAB_sparse", ir.max() + 1 if ir.size else 0))
                return sp.csc_matrix((dat, ir, jc), shape=(nrow, ncol))
            if isinstance(o, h5py.Group):
                return {k: get(name + "/" + k) for k in o.keys()}
            return np.array(o[()]).T
        out = {k: get(k) for k in ("A", "At", "b", "c", "K")}
        if out["c"] is None: out["c"] = get("C")
        f.close()
        return out
    import scipy.io as sio
    d = sio.loadmat(path, squeeze_me=False, struct_as_record=True)
    out = {k: d.get(k) for k in ("A", "At", "b", "c")}
    if out["c"] is None: out["c"] = d.get("C")
    K = d.get("K")
    if K is not None:
        out["K"] = {name: _sparse_vector(K[name][0, 0]) for name in K.dtype.names}
    return out


def _sparse_vector(v):
    """Read MATLAB column-major values without rounding repeated coordinates on conversion."""
    import scipy.sparse as sp
    if not sp.issparse(v):
        return np.asarray(v, dtype=float).ravel(order="F")
    if getattr(v, "has_canonical_format", False):
        return np.asarray(v.toarray(), dtype=float).ravel(order="F")
    if not v.dtype.isnative:
        v = v.copy()
        v.data = np.asarray(v.data, dtype=float)
    coo = v.tocoo()
    index = coo.row.astype(np.int64) + v.shape[0] * coo.col.astype(np.int64)
    order = np.argsort(index, kind="stable")
    index, data = index[order], coo.data[order]
    out = np.zeros(v.shape[0] * v.shape[1])
    if index.size:
        starts = np.r_[0, np.flatnonzero(np.diff(index)) + 1]
        out[index[starts]] = data[starts]
        ends = np.r_[starts[1:], index.size]
        for k in np.flatnonzero(ends - starts > 1):
            terms = data[starts[k]:ends[k]]
            out[index[starts[k]]] = _sum_duplicates(terms)
    return out


def read_sedumi(path):
    import scipy.sparse as sp
    d = _mat_load(path)
    K = {name: _sparse_vector(value) for name, value in (d["K"] or {}).items()}
    for name in ("q", "r"):
        x = np.asarray(K.get(name, np.zeros(0))).ravel()
        if x.size and np.any(x != 0): raise ValueError(f"{path}: K.{name} is not supported")
    one = lambda name: int(np.asarray(K.get(name, [0])).ravel()[0]) if np.asarray(K.get(name, [0])).size else 0
    nf, nl = one("f"), one("l")
    ks = [int(s) for s in np.asarray(K.get("s", [])).ravel() if int(s) > 0]
    N = nf + nl + sum(n * n for n in ks)
    b = _sparse_vector(d["b"])
    m = b.size
    A = d.get("At") if d.get("At") is not None else d.get("A")
    if A is None: raise ValueError(f"{path}: neither A nor At")
    A = sp.csc_matrix(A) if sp.issparse(A) else sp.csc_matrix(np.asarray(A, float))
    if A.shape == (N, m) and not (N == m and d.get("At") is None): pass                   # At: N x m
    elif A.shape == (m, N): A = A.T.tocsc()
    else: raise ValueError(f"{path}: A has shape {A.shape}, expected {N} x {m} or {m} x {N}")
    c = _sparse_vector(d["c"])
    if c.size != N: raise ValueError(f"{path}: c has {c.size} entries, N = {N}")
    A = A.tocoo()                                          # rows: positions in x, cols: constraints
    con_l, blk_l, i_l, j_l, v_l = [], [], [], [], []
    blocks, off = [], 0
    def add(rows, cons, vals, k, kind, n):
        if kind in ('l', 'f'):
            con_l.append(cons); blk_l.append(np.full(rows.size, k)); i_l.append(rows); j_l.append(rows); v_l.append(vals)
        else:
            r, q = rows % n, rows // n                      # column-major
            con_l.append(cons); blk_l.append(np.full(rows.size, k)); i_l.append(np.minimum(r, q)); j_l.append(np.maximum(r, q))
            v_l.append(np.where(r != q, 0.5, 1.0) * vals)  # (A + A')/2 on the upper triangle
    # SeDuMi's order of x: K.f, K.l, then the PSD blocks; one pass over A's rows (sorted), not one scan per block
    order = np.argsort(A.row, kind="stable"); Arow, Acol, Adat = A.row[order], A.col[order], A.data[order]
    for k, (kind, n, size) in enumerate(([('f', nf, nf)] if nf else []) + ([('l', nl, nl)] if nl else []) + [('s', n, n * n) for n in ks]):
        blocks.append((kind, n))
        a0, a1 = np.searchsorted(Arow, off), np.searchsorted(Arow, off + size)
        add(Arow[a0:a1] - off, Acol[a0:a1], Adat[a0:a1], k, kind, n)
        cz = np.flatnonzero(c[off:off + size])
        add(cz, np.full(cz.size, -1), c[off:off + size][cz], k, kind, n)
        off += size
    cat = lambda L: np.concatenate(L) if L else np.zeros(0)
    return Problem(m, blocks, b, cat(con_l), cat(blk_l), cat(i_l), cat(j_l), cat(v_l), dict(format="sedumi", file=path))


def read_problem(path):
    return read_sedumi(path) if path.endswith(".mat") else read_sdpa(path)


# ---------------------------------------------------------------------------------------------- solution readers
def read_brisk_blocks(path, blocks, *, require_nonempty=False):
    """The matrix files BRISK writes (-x, -z, and cuSKY's native Z): lines "block i j value" (1-based, upper triangle of
    each PSD block, i = j for LP blocks), or for a SeDuMi input one value per line. Fails closed (ValueError) on a file
    that is not such a file for these blocks: a wrong number of columns, a non-integer or out-of-range block or index,
    an off-diagonal LP entry, an entry given twice, a non-finite value (2026-11-18; a valid file reads as before)."""
    a = np.loadtxt(path, ndmin=2) if os.path.getsize(path) else np.zeros((0, 4))
    N = sum(n if kind in ('l', 'f') else n * n for kind, n in blocks)
    if require_nonempty and N and not a.size:
        raise ValueError(f"{path}: empty SeDuMi solution, expected {N} entries")
    if a.size and not np.all(np.isfinite(a)): raise ValueError(f"{path}: non-finite values")
    if a.size and a.shape[1] == 1:
        if a.shape[0] != N: raise ValueError(f"{path}: {a.shape[0]} values in one column, expected N = {N}")
        # a SeDuMi input: BRISK writes x of the problem as read, one value per line ([x_f; x_l; vec(X_1); ...],
        # column-major; x_f = x+ - x- of its split free variables)
        x, out, o = a[:, 0], [], 0
        for kind, n in blocks:
            if kind in ('l', 'f'): out.append(x[o:o + n].copy()); o += n
            else:
                M = x[o:o + n * n].reshape(n, n, order="F")
                if np.array_equal(M, M.T):
                    out.append(M.copy())
                else:
                    tol = 32 * np.finfo(float).eps * float(np.max(np.abs(M)))
                    if not np.allclose(M, M.T, rtol=0, atol=tol):
                        raise ValueError(f"{path}: nonsymmetric PSD block in solution vector")
                    out.append(0.5 * M + 0.5 * M.T)
                o += n * n
        return out
    if a.size and a.shape[1] != 4: raise ValueError(f"{path}: {a.shape[1]} columns ({a.shape[0]} lines, N = {N})")
    if a.size:
        if np.any(a[:, :3] != np.round(a[:, :3])): raise ValueError(f"{path}: non-integer block or index")
        bk = a[:, 0].astype(np.int64)
        if bk.min() < 1 or bk.max() > len(blocks): raise ValueError(f"{path}: block number outside 1..{len(blocks)}")
        a = a[np.argsort(bk, kind="stable")]                # one pass per block over its own lines (many-block problems)
    bnd = np.searchsorted(a[:, 0], np.arange(1, len(blocks) + 2)) if a.size else np.zeros(len(blocks) + 1, np.int64)
    out = []
    for k, (kind, n) in enumerate(blocks):
        sel = slice(bnd[k], bnd[k + 1])
        i = a[sel, 1].astype(np.int64) - 1; j = a[sel, 2].astype(np.int64) - 1; v = a[sel, 3]
        if i.size and (min(i.min(), j.min()) < 0 or max(i.max(), j.max()) >= n): raise ValueError(f"{path}: block {k + 1}: index outside 1..{n}")
        if kind in ('l', 'f'):
            if np.any(i != j): raise ValueError(f"{path}: {'LP' if kind == 'l' else 'free'} block {k + 1}: off-diagonal entry")
            if np.unique(i).size != i.size: raise ValueError(f"{path}: {'LP' if kind == 'l' else 'free'} block {k + 1}: an entry given twice")
            x = np.zeros(n); x[i] = v; out.append(x)
        else:
            lo, hi = np.minimum(i, j), np.maximum(i, j)
            if np.unique(lo * n + hi).size != lo.size: raise ValueError(f"{path}: block {k + 1}: an entry given twice")
            M = np.zeros((n, n)); M[i, j] = v; M[j, i] = v; out.append(M)
    return out


def read_brisk(prefix, P):
    X = read_brisk_blocks(prefix + ".X", P.blocks, require_nonempty=P.source.get("format") == "sedumi")
    y = np.loadtxt(prefix + ".y", ndmin=1)
    return X, y


def _h5_cell(f, ds):
    import h5py
    refs = ds[()]
    return [np.array(f[r][()]).T for r in np.asarray(refs).ravel()] if ds.dtype == h5py.ref_dtype else [np.array(refs).T]


def read_culorads(path, P, dual_sign):
    """X_k = U_k U_k' from primal_sdp (one factor per PSD block, in block order), primal_lp for the LP entries (block
    order), dual -> y (times dual_sign)."""
    head = open(path, "rb").read(128)
    if head.startswith(b"MATLAB 7.3"):
        import h5py
        f = h5py.File(path, "r")
        U = _h5_cell(f, f["primal_sdp"]) if "primal_sdp" in f else []
        # an empty MATLAB array is stored in v7.3 as its dimension vector with the attribute MATLAB_empty (cuLoRADS 1.1.0
        # writes primal_lp that way when there is no LP block)
        empty = lambda k: k not in f or bool(np.asarray(f[k].attrs.get("MATLAB_empty", 0)).ravel()[:1].sum())
        xl = np.zeros(0) if empty("primal_lp") else np.array(f["primal_lp"][()], float).ravel()
        y = np.zeros(0) if empty("dual") else np.array(f["dual"][()], float).ravel()
    else:
        import scipy.io as sio
        d = sio.loadmat(path, squeeze_me=False)
        ps = d.get("primal_sdp")
        U = [np.asarray(u) for u in ps.ravel()] if ps is not None and ps.dtype == object else ([np.asarray(ps)] if ps is not None else [])
        xl = np.asarray(d.get("primal_lp", np.zeros(0)), float).ravel(); y = np.asarray(d["dual"], float).ravel()
    if any(kind == 'f' for kind, n in P.blocks): raise ValueError(f"{path}: a problem with free variables (K.f): no cuLoRADS layout for them")
    s_blocks = [k for k, (kind, n) in enumerate(P.blocks) if kind == 's']
    l_blocks = [k for k, (kind, n) in enumerate(P.blocks) if kind == 'l']
    if len(U) != len(s_blocks): raise ValueError(f"{path}: {len(U)} factors for {len(s_blocks)} PSD blocks")
    X = [None] * len(P.blocks)
    for k, Uk in zip(s_blocks, U):
        n = P.blocks[k][1]
        Uk = np.asarray(Uk, float)
        if Uk.ndim == 1: Uk = Uk.reshape(n, -1)
        if Uk.shape[0] != n and Uk.shape[1] == n: Uk = Uk.T
        if Uk.shape[0] != n: raise ValueError(f"{path}: factor of shape {Uk.shape} for a block of order {n}")
        X[k] = Uk @ Uk.T
    nl = sum(P.blocks[k][1] for k in l_blocks)
    if xl.size != nl: raise ValueError(f"{path}: primal_lp has {xl.size} entries, LP size {nl}")
    o = 0
    for k in l_blocks:
        n = P.blocks[k][1]; X[k] = xl[o:o + n].astype(float); o += n
    rank = [int(np.asarray(Uk).shape[1] if np.asarray(Uk).shape[0] == P.blocks[k][1] else np.asarray(Uk).shape[0]) for k, Uk in zip(s_blocks, U)]
    return X, dual_sign * y, dict(factor_ranks=rank)


# ------------------------------------------------------------------------------------------------------ the check
def eig_info(B):
    if B.ndim == 1:
        return (float(np.min(B)) if B.size else 0.0), (float(np.max(np.abs(B))) if B.size else 0.0), 0.0
    w = np.linalg.eigvalsh(B)
    amax = float(np.max(np.abs(w)))
    return float(w[0]), amax, float(EPS * B.shape[0] * amax)


def eig_blocks(P, flat):
    """{block index: (lambda_min, max|lambda|, eps * n * max|lambda|)} for the LP and PSD blocks of the flat vector (an LP
    block: its smallest component, rounding 0; free blocks have no cone). PSD blocks of equal order are decomposed
    together (LAPACK in double precision, as eig_info)."""
    out = {}
    for k in np.flatnonzero(P.kinds == 'l'):
        o, n = P.off[k], P.ns[k]; v = flat[o:o + n]
        out[int(k)] = ((float(np.min(v)) if n else 0.0), (float(np.max(np.abs(v))) if n else 0.0), 0.0)
    sk = np.flatnonzero(P.kinds == 's')
    for n in np.unique(P.ns[sk]):
        ks = sk[P.ns[sk] == n]; step = max(1, int(2e7 // (n * n)))         # at most ~2e7 entries per batch
        for c0 in range(0, ks.size, step):
            kc = ks[c0:c0 + step]
            w = np.linalg.eigvalsh(flat[P.off[kc][:, None] + np.arange(n * n)[None, :]].reshape(kc.size, n, n))
            amax = np.max(np.abs(w), axis=1)
            for t, k in enumerate(kc): out[int(k)] = (float(w[t, 0]), float(amax[t]), float(EPS * n * amax[t]))
    return out


def _lmin_of(d):
    """(lambda_min, its block, that block's rounding scale, the largest |lambda|) over the blocks of eig_blocks' result."""
    if not d: return None, None, 0.0, 0.0
    k = min(d, key=lambda q: d[q][0])
    return d[k][0], k, d[k][2], max(v[1] for v in d.values())


def _errkeys(es, e3):
    """The result keys of one set of six errors: es in the sum normalization (the default: dimacs, max_abs_dimacs, and
    the same values under the earlier names dimacs_brisk_norm, max_abs_dimacs_brisk_norm), e3 in node3's max-abs one."""
    if not all(math.isfinite(v) for v in (*es, *e3)):
        raise ValueError("non-finite DIMACS residual")
    ms, m3 = max(abs(v) for v in es), max(abs(v) for v in e3)
    return dict(dimacs=list(es), max_abs_dimacs=ms, dimacs_node3=list(e3), max_abs_dimacs_node3=m3,
                dimacs_brisk_norm=list(es), max_abs_dimacs_brisk_norm=ms)


def check(P, X, y, Zn=None, zmeta=None):
    t0 = time.time()
    y = np.asarray(y, float).ravel()
    if y.size != P.m: raise ValueError(f"y has {y.size} entries, m = {P.m}")
    finite = all(np.all(np.isfinite(B)) for B in X) and np.all(np.isfinite(y))
    if not finite: return dict(valid=False, reason="non-finite values in the solution")
    nr = P.norms()
    if not all(math.isfinite(v) for v in nr.values()):
        raise ValueError("non-finite normalization on the input data")
    xflat = P.flat(X)
    CX, rp, AXscale = P.residual(xflat)                     # exact (one rounding each)
    by = exact_dot(y, P.b)
    zld, cnt, ab = P.zrecon_ld(y)                           # Zr = C - A*(y), extended precision
    zflat = zld.astype(float)
    cone = P.cone_pos
    zf = zld[~cone]                                         # free variables: z_f = c_f - A_f'y (its cone is {0})
    fr = float(np.sqrt(np.sum(zf * zf))) if zf.size else 0.0
    frmax = float(np.max(np.abs(zf))) if zf.size else 0.0
    zr_bound = EPS_LD * math.sqrt(float(np.sum(((cnt + 1.0) * ab) ** 2)))
    del cnt, ab
    lx = eig_blocks(P, xflat); lz = eig_blocks(P, zflat)
    XZc = float(np.sum(xflat[cone].astype(LD) * zld[cone]))          # over the LP and PSD blocks
    XZ = float(np.sum(xflat.astype(LD) * zld))                        # over all variables (x_f'z_f included)
    xz_abs = float(np.sum(np.abs(xflat * zflat)))
    lminX, kx, rX, amX = _lmin_of(lx); lminZc, kzc, rZ, amZ = _lmin_of(lz)
    # Z := C - A*(y) on every variable: a free variable's z_f must be 0; as the split pair (z_f, -z_f) its smallest
    # "eigenvalue" is -|z_f|, so lambda_min over the dual cone includes -max|z_f|
    lminZ, kz = lminZc, kzc
    if zf.size and (lminZ is None or -frmax < lminZ):
        lminZ, kz = -frmax, int(np.flatnonzero(P.kinds == 'f')[0]); rZ = 0.0
    den = 1.0 + abs(CX) + abs(by)
    from scipy.linalg.blas import dnrm2
    rpn = float(dnrm2(rp)) if rp.size else 0.0
    nz0 = lambda v: v if v is not None else 0.0
    def errs(bn, cn, e3, lz_, xz_):
        return [rpn / (1 + bn), max(0.0, -nz0(lminX)) / (1 + bn), e3 / (1 + cn), max(0.0, -nz0(lz_)) / (1 + cn), (CX - by) / den, xz_ / den]
    e3 = errs(nr["b_max"], nr["C_max"], 0.0, lminZ, XZ); eb = errs(nr["b_1"], nr["C_1"], 0.0, lminZ, XZ)
    res = dict(valid=True, CX=float(CX), by=float(by), normalization=NORMALIZATION, **_errkeys(eb, e3),
               lmin_X=lminX, lmin_X_block=(kx + 1 if kx is not None else None), eig_rounding_X=rX, lmax_abs_X=amX,
               lmin_Z=lminZ, lmin_Z_block=(kz + 1 if kz is not None else None), eig_rounding_Z=rZ, lmax_abs_Z=amZ,
               XZ=XZ, XZ_abs_sum=xz_abs, rp_norm2=rpn, rp_max_abs=float(np.max(np.abs(rp))) if rp.size else 0.0,
               AX_rounding_scale=float(EPS * np.max(AXscale)) if AXscale.size else 0.0, Zr_rounding_bound_fro=zr_bound,
               trace_X=float(sum(np.trace(B) if B.ndim == 2 else np.sum(B) for (kind, n), B in zip(P.blocks, X) if kind != 'f')),
               y_norm2=float(np.linalg.norm(y)), norms=nr, checker_revision=REVISION,
               summation="exact (TwoProduct + math.fsum): <C,X>, A(X) - b, b'y; extended precision: C - A*(y), <X,Z>")
    if not cone.all():
        xf = xflat[~cone]
        zs = dict(normalization=NORMALIZATION, **_errkeys(errs(nr["b_1"], nr["C_1"], fr, lminZc, XZc), errs(nr["b_max"], nr["C_max"], fr, lminZc, XZc)))
        zs.update(convention="z_f := 0 (dual cone {0}): c_f - A_f'y in err3 (2-norm); err4 and err6 over the LP and PSD blocks")
        res["free"] = dict(n=int(zf.size), dual_residual_norm2=fr, dual_residual_max_abs=frmax, xz_free=float(XZ - XZc),
                           x_free_norm2=float(np.linalg.norm(xf)), x_free_max_abs=float(np.max(np.abs(xf))),
                           lmin_Z_cones=lminZc, XZ_cones=XZc, zero_slack=zs,
                           note="primary (top level): Z := C - A*(y) on every variable, z_f = c_f - A_f'y must be 0: max|z_f| in err4 "
                                "(the split pair's lambda_min), x_f'z_f in err6, err3 = 0; zero_slack: the convention z_f := 0")
    res["seconds_check"] = time.time() - t0
    if Zn is not None:
        cm = P.con == -1
        cfro = math.sqrt(float(np.sum(P.v[cm] ** 2 * np.where(P.offd[cm], 2.0, 1.0))))
        res["native_z"] = check_native(P, xflat, Zn, zld, dict(CX=CX, by=by, rpn=rpn, lminX=lminX, lz=lz, XZ=XZ, den=den, nr=nr,
                                                               C_fro=cfro, zr_bound=zr_bound), zmeta)
        res["seconds_check"] = time.time() - t0
    return res


def check_native(P, xflat, Zn, zld, s, zmeta):
    """The six errors with a solver's own dual slack Z (cuSKY's native Z, 2026-11-18): the X terms (err1, err2) and err5
    are those above; err3 = ||C - A*(y) - Z||_F / (1 + ||C||_max) is the dual equality residual Rd = C - A*(y) - Z,
    evaluated here from the data (the definition's ||A^T y + Z - C||_F; the Frobenius norm of the full symmetric matrices, LP
    blocks as vectors; C - A*(y) in extended precision since 2026-11-23); err4 = max(0, -lambda_min(Z)) / (1 + ||C||_max);
    err6 = <X,Z> / (1 + |<C,X>| + |b'y|). The reconstructed slack Zr = C - A*(y) of the main check has Rd = 0 by
    construction, so Z - Zr = -Rd: the two conventions differ exactly by the dual residual, and err3, err4 and err6 measure
    different things under them."""
    if len(Zn) != len(P.blocks): return dict(valid=False, reason=f"native Z has {len(Zn)} blocks, the problem {len(P.blocks)}")
    if np.any(P.kinds == 'f'): return dict(valid=False, reason="free variables (K.f): a split free variable's native Z is not mapped")
    for k, (kind, n) in enumerate(P.blocks):
        want = (n,) if kind == 'l' else (n, n)
        if Zn[k].shape != want: return dict(valid=False, reason=f"native Z block {k + 1} has shape {Zn[k].shape}, expected {want}")
        if not np.all(np.isfinite(Zn[k])): return dict(valid=False, reason=f"native Z block {k + 1}: non-finite values")
    nr, den = s["nr"], s["den"]
    znf = P.flat(Zn)
    R = zld - znf.astype(LD)                                # Rd = C - A*(y) - Z
    r2 = R * R
    rdk = [float(v) for v in np.sqrt(np.add.reduceat(r2, P.off).astype(float))] if P.off.size else []
    rd = float(np.sqrt(np.sum(r2))); rdmax = float(np.max(np.abs(R))) if R.size else 0.0
    del R, r2
    lzn = eig_blocks(P, znf)
    XZn = float(np.sum(xflat.astype(LD) * znf.astype(LD)))
    xz_abs = float(np.sum(np.abs(xflat * znf)))
    zr = zld.astype(float); zn2 = float(np.sum(znf * znf)); zr2 = float(np.sum(zr * zr)); del zr
    lminZ, kz, rz, amz = _lmin_of(lzn)
    lminX = s["lminX"] if s["lminX"] is not None else 0.0
    def errs(bn, cn):
        return [s["rpn"] / (1 + bn), max(0.0, -lminX) / (1 + bn), rd / (1 + cn),
                max(0.0, -lminZ) / (1 + cn), (s["CX"] - s["by"]) / den, XZn / den]
    e3 = errs(nr["b_max"], nr["C_max"]); eb = errs(nr["b_1"], nr["C_1"])
    # the reconstructed-Z errors of the main check, for the differences (same X, y; err3 = 0 there by construction)
    lminZr = _lmin_of(s["lz"])[0]
    rec = lambda bn, cn: [s["rpn"] / (1 + bn), max(0.0, -lminX) / (1 + bn), 0.0, max(0.0, -lminZr) / (1 + cn), (s["CX"] - s["by"]) / den, s["XZ"] / den]
    er, er3 = rec(nr["b_1"], nr["C_1"]), rec(nr["b_max"], nr["C_max"])
    out = dict(valid=True, convention="native: Z as exported by the solver (asymmetric to Z := C - A*(y))",
               normalization=NORMALIZATION, **_errkeys(eb, e3),
               dimacs_minus_reconstructed=[a - b for a, b in zip(eb, er)], dimacs_node3_minus_reconstructed=[a - b for a, b in zip(e3, er3)],
               lmin_Z=lminZ, lmin_Z_block=kz + 1, eig_rounding_Z=rz, lmax_abs_Z=amz,
               err4_rounding_bound=rz / (1 + nr["C_1"]), err4_node3_rounding_bound=rz / (1 + nr["C_max"]),
               psd_pass=all(lo >= -10.0 * rounding for lo, _, rounding in lzn.values()), psd_margin_over_rounding=(lminZ / rz if rz > 0 else None),
               XZ=XZn, XZ_abs_sum=xz_abs,
               Rd_fro=rd, Rd_fro_blocks=rdk, Rd_max_abs=rdmax, Rd_rounding_bound_fro=s["zr_bound"],
               Zn_fro=math.sqrt(zn2), Zr_fro=math.sqrt(zr2), Rd_rel_to_Zr_fro=rd / max(math.sqrt(zr2), 1e-300),
               Rd_over_1_plus_Cmax=rd / (1 + nr["C_max"]), Rd_over_1_plus_C1=rd / (1 + nr["C_1"]),
               C_fro=s.get("C_fro"), Rd_over_1_plus_Cfro=(rd / (1 + s["C_fro"]) if s.get("C_fro") is not None else None),
               note="Zn - Zr = -Rd exactly, so ||Zn - Zr||_F = Rd_fro")
    if zmeta is not None: out["metadata"] = zmeta
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""): h.update(chunk)
    return h.hexdigest()


def culorads_log_info(path):
    """What the dual's scale needs from a cuLoRADS 1.1.0 log: the number of re-optimization rounds (each starts with a
    'Re-optimization Phase I: ALM' box) and the objectives of the last 'Solution Information' table (the solver's own,
    printed with 7 digits). Smoke tests (results/plato75/culorads_install/smoke-*) showed that the saved 'dual' vector
    equals 10^j times the dual of the original problem, j an integer, 0 <= j <= k after k re-optimization rounds
    (j = min(k,3) in 352 of the first 354 runs, k = 0..12; j = 2 with k = 3 and k = 6 in two), while the saved primal factors
    and the printed objectives are in the original scale."""
    t = open(path, encoding="utf-8", errors="replace").read()
    num = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
    po = re.findall(r"primal objective value\s*│\s*(" + num + r")", t)
    do = re.findall(r"dual objective value\s*│\s*(" + num + r")", t)
    return dict(reopt_rounds=t.count("Re-optimization Phase I: ALM"), log_pobj=float(po[-1]) if po else None,
                log_dobj=float(do[-1]) if do else None, log_time_limit=("Time Limit" in t), log=path)


class _Done(Exception):
    pass


def reduced_check(meta, nz):
    """cuSKY native-Z metadata v2 (2026-11-18): the native Z on the solved (reduced) problem and the captured point's X there.
    Reports lambda_min of the reduced native Z (its PSD-ness, the source of the lift's), <X_cap, Z_red> recomputed against
    the solver's value, and the complementarity of the returned X with the exported Z (native_z.XZ) against it: the lift and
    the exact maps keep <X, Z> for the same point, so the two agree unless the returned X is a polish of the point."""
    rd = meta["reduced"]
    blocks = [("s" if b["type"] == "sdp" else "l", int(b["n"])) for b in rd["blocks"]]
    out = dict(blocks=len(blocks))
    try:
        for key, fk, lk in (("Z", "z_file", "z_lines"), ("X", "x_file", "x_lines")):
            with open(rd[fk], "rb") as f: nl = sum(c.count(b"\n") for c in iter(lambda: f.read(1 << 24), b""))
            if nl != rd[lk]: return dict(valid=False, reason=f"{rd[fk]}: {nl} lines, metadata {rd[lk]}")
        Zr = read_brisk_blocks(rd["z_file"], blocks); Xc = read_brisk_blocks(rd["x_file"], blocks)
    except (OSError, ValueError, KeyError) as ex:
        return dict(valid=False, reason=f"{type(ex).__name__}: {ex}")
    lz = [eig_info(B) for B in Zr]; k = int(np.argmin([v[0] for v in lz])) if lz else 0
    comp = math.fsum(float(np.sum(a * b)) for a, b in zip(Xc, Zr))
    sol = (meta.get("complementarity") or {}).get("captured_point_reduced")
    out.update(valid=True, lmin_Z_reduced=(lz[k][0] if lz else None), eig_rounding_Z_reduced=(lz[k][2] if lz else None),
               psd_pass_reduced=(all(lo >= -10.0 * rounding for lo, _, rounding in lz) if lz else None),
               comp_captured_reduced=comp, comp_captured_solver=sol,
               comp_captured_rel_diff=(abs(comp - sol) / max(1e-300, abs(sol)) if sol not in (None, 0) else None),
               comp_returned_reduced_solver=(meta.get("complementarity") or {}).get("returned_x_reduced"))
    if nz and nz.get("valid") and "XZ" in nz:
        out.update(comp_returned_original=nz["XZ"], comp_returned_vs_captured_rel=(abs(nz["XZ"] - comp) / max(1e-300, abs(comp)) if comp else None))
    return out


def read_basis(path, nlines):
    """cuSKY native-Z v5 basis file: lines "block_o row_orig col_cur value" (1-based). Returns {block_o: (rows, cols, vals)}
    (0-based indices); fails closed on a line count other than the metadata's."""
    with open(path, "rb") as f: nl = sum(c.count(b"\n") for c in iter(lambda: f.read(1 << 24), b""))
    if nl != nlines: raise ValueError(f"{path}: {nl} lines, metadata {nlines}")
    a = np.loadtxt(path, ndmin=2) if nl else np.zeros((0, 4))
    if a.size and a.shape[1] != 4: raise ValueError(f"{path}: {a.shape[1]} columns")
    out = {}
    for o in (np.unique(a[:, 0]).astype(int) if a.size else []):
        s = a[:, 0] == o
        out[int(o)] = (a[s, 1].astype(np.int64) - 1, a[s, 2].astype(np.int64) - 1, a[s, 3])
    return out


def basis_check(meta, P, X, Zn, y=None):
    """Independent check of the facial-reduction lift (cuSKY native-Z v5) where the postsolve's problem is the problem as
    read (no later stage): from the exported basis T (X_o = T X~ T'), the reduced native Z~ and the captured point's X~,
    per block of the problem as read:
      lift identity   max|T' Z_o T - Z~| / max|Z~|            (the lift reproduces the reduced slack on the face);
      formula         max|Z_o - T G^{-1} Z~ G^{-1} T'| / max|Z_o|, G = T'T (solves, no inverse);
      off the face    max|Z_o - Q Q' Z_o Q Q'| / max|Z_o|, Q an orthonormal basis of range(T) (Z_o v = 0 for v orthogonal);
      orientation     max|T X~cap T' - X_o| / max|X_o|, X_o the returned X (0 up to rounding when the returned X is the
                      captured point's own: x_native true and not polished);
    identity blocks: Z_o = Z~ and X_o = X~cap exactly; a removed block: Z_o = 0; an LP selection: z_o = z~ / t.
    With y: the dual equality residual Rd = C - A*(y) - Z_o of each lifted block split by the orthogonal projector QQ' onto
    range(T): on the face ||Q' Rd Q||_F (the reduced problem's own residual, in orthonormal coordinates) and off it
    (the rest, sqrt(||Rd||_F^2 - ||Q' Rd Q||_F^2): the part the reduced problem does not determine), and ||T' Rd T||_F (the
    reduced residual in the solver's coordinates)."""
    if not (meta.get("basis") or {}).get("written") or meta.get("postsolve_problem_is_file") is not True:
        return dict(applicable=False, reason="no basis file, or the postsolve's problem is not the problem as read (later stages: the in-solver self-checks apply)")
    rd = meta.get("reduced") or {}
    try:
        T = read_basis(meta["basis"]["file"], int(meta["basis"]["lines"]))
        rblocks = [("s" if b["type"] == "sdp" else "l", int(b["n"])) for b in rd["blocks"]]
        Zr = read_brisk_blocks(rd["z_file"], rblocks); Xc = read_brisk_blocks(rd["x_file"], rblocks)
    except (OSError, ValueError, KeyError) as ex:
        return dict(applicable=True, valid=False, reason=f"{type(ex).__name__}: {ex}")
    lb = {int(b["block"]): b for b in meta.get("lift_blocks", [])}
    t0 = time.time(); worst = dict(lift_identity=0.0, formula=0.0, off_face=0.0, orientation=0.0, identity_blocks=0.0, lp_selection=0.0)
    Zrec = None
    if y is not None:
        Zrec = P.zrecon(np.asarray(y, float).ravel())         # C - A*(y), extended precision, rounded once
    split = dict(Rd_on_face_fro2=0.0, Rd_off_face_fro2=0.0, Rd_reduced_TtRdT_fro2=0.0)
    blocks = []
    rel = lambda a, s: float(a) / s if s > 0 else float(a)
    for o, (kind, n) in enumerate(P.blocks, start=1):
        b = lb.get(o)
        if b is None:                                       # identity block: the reduced block of the same order, same position
            continue
        k = int(b["cur_block"])
        if k == 0:
            v = float(np.max(np.abs(Zn[o - 1]))) if Zn[o - 1].size else 0.0
            worst["identity_blocks"] = max(worst["identity_blocks"], v); blocks.append(dict(block=o, method="removed", max_abs_Z=v)); continue
        rows, cols, vals = T.get(o, (np.zeros(0, int), np.zeros(0, int), np.zeros(0)))
        nc = rblocks[k - 1][1]
        if kind == 'l':
            z = np.zeros(n); x = np.zeros(n)
            for r, c, v in zip(rows, cols, vals): z[r] = Zr[k - 1][c] / v; x[r] = Xc[k - 1][c] * v
            e = rel(np.max(np.abs(z - Zn[o - 1])), np.max(np.abs(Zn[o - 1])) if Zn[o - 1].size else 0)
            worst["lp_selection"] = max(worst["lp_selection"], e); blocks.append(dict(block=o, method="lp selection", rel=e)); continue
        Td = np.zeros((n, nc)); Td[rows, cols] = vals
        Zo, Zt, Xt = Zn[o - 1], Zr[k - 1], Xc[k - 1]
        G = Td.T @ Td
        li = rel(np.max(np.abs(Td.T @ Zo @ Td - Zt)), np.max(np.abs(Zt)))
        W = np.linalg.solve(G, np.linalg.solve(G, Zt).T)          # G^{-1} Z~ G^{-1} (G, Z~ symmetric)
        fo = rel(np.max(np.abs(Zo - Td @ W @ Td.T)), np.max(np.abs(Zo)))
        Q, _ = np.linalg.qr(Td)
        PZP = Q @ ((Q.T @ Zo @ Q) @ Q.T)
        of = rel(np.max(np.abs(Zo - PZP)), np.max(np.abs(Zo)))
        rsplit = {}
        if Zrec is not None:
            Rd = Zrec[o - 1] - Zo; tot = float(np.sum(Rd * Rd)); on = Q.T @ Rd @ Q; on2 = float(np.sum(on * on)); tr = Td.T @ Rd @ Td
            rsplit = dict(Rd_fro=math.sqrt(tot), Rd_on_face_fro=math.sqrt(on2), Rd_off_face_fro=math.sqrt(max(0.0, tot - on2)), Rd_TtRdT_fro=float(np.linalg.norm(tr)))
            split["Rd_on_face_fro2"] += on2; split["Rd_off_face_fro2"] += max(0.0, tot - on2); split["Rd_reduced_TtRdT_fro2"] += float(np.sum(tr * tr))
            del Rd, on, tr
        orr = rel(np.max(np.abs(Td @ Xt @ Td.T - X[o - 1])), np.max(np.abs(X[o - 1])))
        for key, v in (("lift_identity", li), ("formula", fo), ("off_face", of), ("orientation", orr)): worst[key] = max(worst[key], v)
        blocks.append(dict(block=o, n_orig=n, n_cur=nc, cur_block=k, method=b.get("method"), max_abs_TtT_minus_I=float(np.max(np.abs(G - np.eye(nc)))),
                           lift_identity=li, formula=fo, off_face=of, orientation=orr, **rsplit))
        del Td, G, W, Q, PZP
    # the identity blocks: the remaining reduced blocks in order against the remaining blocks of the problem as read
    lifted = set(lb); used = {int(b["cur_block"]) for b in lb.values() if int(b["cur_block"]) > 0}
    rest_o = [o for o in range(1, len(P.blocks) + 1) if o not in lifted]; rest_k = [k for k in range(1, len(rblocks) + 1) if k not in used]
    if len(rest_o) == len(rest_k):
        for o, k in zip(rest_o, rest_k):
            if Zn[o - 1].shape != Zr[k - 1].shape: worst["identity_blocks"] = float("inf"); continue
            worst["identity_blocks"] = max(worst["identity_blocks"], float(np.max(np.abs(Zn[o - 1] - Zr[k - 1]))) if Zr[k - 1].size else 0.0)
    else:
        worst["identity_blocks"] = float("inf")
    out = dict(applicable=True, valid=True, worst=worst, blocks=blocks, x_native=meta.get("x_native"), x_polished=meta.get("x_polished"),
               seconds=time.time() - t0)
    if Zrec is not None:
        out["residual_split_lifted_blocks"] = dict(Rd_on_face_fro=math.sqrt(split["Rd_on_face_fro2"]), Rd_off_face_fro=math.sqrt(split["Rd_off_face_fro2"]),
                                                   Rd_TtRdT_fro=math.sqrt(split["Rd_reduced_TtRdT_fro2"]))
    return out


def read_native_z(path, meta_path, P):
    """(Z blocks, metadata, None) or (None, metadata or None, the reason): the native Z is used only when its metadata
    file exists, parses, says native_z_available true and marks no block other than native, and the matrix file reads
    as a complete set of blocks of this problem."""
    try:
        meta = json.load(open(meta_path))
    except (OSError, ValueError) as ex:
        return None, None, f"native-Z metadata missing or unreadable ({type(ex).__name__}: {ex})"
    if meta.get("native_z_available") is not True:
        return None, meta, f"native-Z unavailable: {meta.get('reason', 'the metadata does not say native_z_available true')}"
    bad = [b for b in meta.get("blocks", []) if b.get("native") is not True]
    if bad: return None, meta, f"native-Z unavailable for {len(bad)} block(s), e.g. block {bad[0].get('block')}: {bad[0].get('map', '?')}"
    if "blocks" in meta and len(meta["blocks"]) != len(P.blocks):
        return None, meta, f"native-Z metadata lists {len(meta['blocks'])} blocks, the problem has {len(P.blocks)}"
    # a truncated file would read as zeros (unlisted entries are 0): the writer records its line count, which must match
    if not isinstance(meta.get("file_lines"), int):
        return None, meta, "native-Z metadata without file_lines (the line count the writer wrote)"
    try:
        with open(path, "rb") as f: nl = sum(chunk.count(b"\n") for chunk in iter(lambda: f.read(1 << 24), b""))
    except OSError as ex:
        return None, meta, f"native-Z file unreadable ({type(ex).__name__}: {ex})"
    if nl != meta["file_lines"]:
        return None, meta, f"native-Z file has {nl} lines, its metadata says {meta['file_lines']} (truncated or replaced)"
    try:
        Z = read_brisk_blocks(path, P.blocks)
    except (OSError, ValueError, IndexError) as ex:
        return None, meta, f"native-Z file unreadable ({type(ex).__name__}: {ex})"
    return Z, meta, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("problem")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--brisk", metavar="PREFIX"); g.add_argument("--culorads", metavar="OUT_MAT")
    g.add_argument("--summary", action="store_true")
    ap.add_argument("--dual-sign", type=float, default=1.0)
    ap.add_argument("--culorads-log", metavar="LOG", help="the run's log: the saved dual is divided by 10^j, the exact power of ten b'y_saved / (the log's dual objective), 0 <= j <= its "
                    "number of re-optimization rounds; b'y of the saved dual over the log's dual objective is recorded as a cross-check")
    ap.add_argument("--native-z", metavar="ZFILE", help="with --brisk: the solver's own dual slack (CUSKY_ZNATIVE, the -x format); the "
                    "errors are then also computed with it (result key native_z). Fails closed: a missing, malformed or "
                    "unvouched file (see --native-z-meta) gives native_z.valid = false")
    ap.add_argument("--native-z-meta", metavar="META", help="its metadata (default ZFILE.meta.json): it must exist and state "
                    "native_z_available true and every block native, otherwise the native check is not made")
    ap.add_argument("--out"); ap.add_argument("--no-hash", action="store_true")
    a = ap.parse_args()
    if a.native_z and not a.brisk: ap.error("--native-z needs --brisk")
    t0 = time.time()
    P = read_problem(a.problem); t_read = time.time() - t0
    res = dict(problem=a.problem, problem_sha256=None if a.no_hash else sha256(a.problem), problem_summary=P.summary(),
               seconds_read=t_read)
    if a.brisk or a.culorads:
        try:
            if a.brisk:
                X, y = read_brisk(a.brisk, P); res.update(solver_format="brisk", solution=a.brisk)
                if a.native_z:
                    Zn, zmeta, why = read_native_z(a.native_z, a.native_z_meta or a.native_z + ".meta.json", P)
                    if Zn is None:
                        res.update(check(P, X, y)); res["native_z"] = dict(valid=False, reason=why, metadata=zmeta, file=a.native_z)
                    else:
                        res.update(check(P, X, y, Zn, zmeta)); res["native_z"]["file"] = a.native_z
                    if zmeta and (zmeta.get("reduced") or {}).get("available"):
                        res["native_z"]["reduced_check"] = reduced_check(zmeta, res.get("native_z"))
                        if Zn is not None and zmeta.get("lift_blocks") is not None:
                            res["native_z"]["basis_check"] = basis_check(zmeta, P, X, Zn, y)
                    raise _Done
            else:
                X, y, extra = read_culorads(a.culorads, P, a.dual_sign)
                res.update(solver_format="culorads", solution=a.culorads, dual_sign=a.dual_sign, **extra)
                by_saved = math.fsum(np.asarray(y, float).ravel() * P.b) if np.asarray(y).size == P.m else None
                ds = dict(rule="none (no log given)", factor=1.0, by_saved=by_saved)
                if a.culorads_log:
                    li = culorads_log_info(a.culorads_log); k = li["reopt_rounds"]
                    alpha = by_saved / li["log_dobj"] if by_saved is not None and li["log_dobj"] else None
                    # the factor is an exact power of ten 10^j, 0 <= j <= k: identified from b'y_saved / (the log's dual
                    # objective) when that ratio is a power of ten to 1e-4 in log10; otherwise (ratio undefined or not a
                    # power of ten: flagged) the fallback 10^min(k,3), the factor of 352 of the first 354 runs
                    j = None
                    if alpha is not None and alpha > 0:
                        la = math.log10(alpha); jr = int(round(la))
                        if abs(la - jr) < 1e-4 and 0 <= jr <= k: j = jr
                    fac = 10.0 ** (j if j is not None else min(k, 3))
                    ds.update(li, k=k, j=j, factor=fac, alpha_by_saved_over_log_dobj=alpha,
                              rule=("saved dual / 10^j, 10^j = b'y_saved / log dual objective (exact power of ten, 0 <= j <= k)" if j is not None
                                    else "saved dual / 10^min(k,3) (fallback: the ratio is undefined or not a power of ten)"),
                              j_equals_min_k_3=(None if j is None else j == min(k, 3)),
                              consistent=(None if alpha is None or abs(li["log_dobj"]) < 1e-12 else bool(abs(alpha / fac - 1) < 1e-3)))
                    y = np.asarray(y, float) / fac
                res["dual_scale"] = ds
            res.update(check(P, X, y))
        except _Done:
            pass
        except (OSError, ValueError, KeyError, IndexError, OverflowError) as ex:
            res.update(valid=False, reason=f"{type(ex).__name__}: {ex}")
            if a.native_z: res["native_z"] = dict(valid=False, reason=f"the solution itself is invalid ({type(ex).__name__}: {ex})", file=a.native_z)
    res["seconds_total"] = time.time() - t0
    if a.out:
        # Unrepresentable optional diagnostics are unavailable in JSON.
        # Scored fields have already been checked for finiteness by _errkeys.
        def json_value(value):
            if isinstance(value, dict): return {k: json_value(v) for k, v in value.items()}
            if isinstance(value, (tuple, list)): return [json_value(v) for v in value]
            if isinstance(value, float) and not math.isfinite(value): return None
            return value
        with open(a.out, "w") as output:
            json.dump(json_value(res), output, indent=1, allow_nan=False)
    if "native_z" in res:
        nz = res["native_z"]
        print("dimacs_check: native Z: " + (f"DIMACS error {nz['max_abs_dimacs']:.2e}: " + " ".join(f"{v:.2e}" for v in nz["dimacs"])
              + f" | ||Rd||_F {nz['Rd_fro']:.3e} | lambda_min(Z) {nz['lmin_Z']:.3e}" if nz.get("valid") else f"INVALID ({nz.get('reason')})"))
    if "dimacs" in res:
        scale = res.get("dual_scale", {})
        scale_text = ""
        if scale.get("k") is not None:
            ratio = scale.get("alpha_by_saved_over_log_dobj")
            ratio_text = "unavailable" if ratio is None else f"{ratio:.6g}"
            scale_text = f" | dual /{scale['factor']:g} (b'y_saved/log dobj {ratio_text}, consistent {scale['consistent']})"
        print(f"dimacs_check: DIMACS error {res['max_abs_dimacs']:.2e}: " + " ".join(f"{v:.2e}" for v in res["dimacs"])
              + f" | node3 (max-abs) normalization {res['max_abs_dimacs_node3']:.2e} | <C,X> {res['CX']:.10e} b'y {res['by']:.10e}"
              + (f" | free: ||c_f - A_f'y|| {res['free']['dual_residual_norm2']:.2e} (max {res['free']['dual_residual_max_abs']:.2e}),"
                 f" with z_f := 0 DIMACS error {res['free']['zero_slack']['max_abs_dimacs']:.2e}" if "free" in res else "")
              + scale_text)
    elif a.summary:
        print(json.dumps(res["problem_summary"]))
    else:
        print(f"dimacs_check: INVALID ({res.get('reason')})")


    return 1 if res.get("valid") is False else 0


if __name__ == "__main__":
    sys.exit(main())
