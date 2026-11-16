#!/usr/bin/env python3
"""Stage 4, first step (cuSKY): BRISK's large dense block kernels offered to the GPU (gpu/cusky_dn.cu) before BRISK's
own CPU code runs. One line at the top of each kernel's body, under #ifdef CUSKY_DENSE, after the stage-4 profiling
timer when there is one (so the timer includes the GPU's time); the kernel returns when the GPU did the work.
Run time switch: CUSKY_DENSE=1 (off by default). Kernels: pdgemm, pdsymm, pdtrsm, pdtrmm, brisk_dpotrf,
brisk_dpotri_full, brisk_dsytrd_low (sparsechol.c) and the dsyevd path of sym_eig (solver.c).
usage: python3 apply_dense_hooks.py <brisk dir>   (in place, after apply_prof_hooks.py; idempotent)"""
import re, sys, pathlib
d = pathlib.Path(sys.argv[1])
HOOKS = {
    "sparsechol.c": {
        "pdgemm": "if (cusky_dn_gemm(ta, tb, *m_, *n_, *k_, *alpha, A, *lda_, B, *ldb_, *beta, C, *ldc_)) return;",
        "pdsymm": "if (cusky_dn_symm(side, uplo, *m_, *n_, *alpha, A, *lda_, B, *ldb_, *beta, C, *ldc_)) return;",
        "pdtrsm": "if (cusky_dn_trsm(side, uplo, ta, diag, *m_, *n_, *alpha, A, *lda_, B, *ldb_)) return;",
        "pdtrmm": "if (cusky_dn_trmm(side, uplo, ta, diag, *m_, *n_, *alpha, A, *lda_, B, *ldb_)) return;",
        "brisk_dpotrf": "{ int info_; if (cusky_dn_potrf(n, A, lda, &info_)) return info_; }",
        "brisk_dpotri_full": "{ int info_; if (cusky_dn_potri_full(n, A, lda, &info_)) return info_; }",
        "brisk_dsytrd_low": "{ int info_; if (cusky_dn_sytrd(n, A, lda, d, e, tau, &info_)) return info_; }",
    },
}
def body_start(s, f):
    defs = []
    for mt in re.finditer(r"^(?:static )?(?:inline )?(?:int|void) " + re.escape(f) + r"\(", s, re.M):
        k, depth = mt.end(), 1
        while depth:
            c = s[k]; depth += (c == "(") - (c == ")"); k += 1
        if s[k:k + 200].lstrip().startswith("{"): defs.append(s.index("{", k) + 1)
    if len(defs) != 1: sys.exit(f"apply_dense_hooks: {f}: {len(defs)} definitions found")
    b = defs[0]
    m = re.match(r"\n#ifdef CUSKY_PROF\n[^\n]*\n#endif", s[b:])
    return b + (m.end() if m else 0)
for fn, hooks in HOOKS.items():
    p = d / fn
    s = p.read_text()
    if "cusky_dn.h" in s:
        print(f"apply_dense_hooks: {fn}: already applied"); continue
    i = s.index("#include"); j = s.index("\n", i) + 1
    s = s[:j] + '#ifdef CUSKY_DENSE\n#include "cusky_dn.h"      /* cuSKY stage 4: dense block kernels on the GPU */\n#endif\n' + s[j:]
    for f, line in hooks.items():
        b = body_start(s, f)
        s = s[:b] + f"\n#ifdef CUSKY_DENSE\n    {line}\n#endif" + s[b:]
    p.write_text(s)
    print(f"apply_dense_hooks: {fn}: {len(hooks)} hook(s)")
# solver.c: sym_eig's dsyevd path (after its small-order Jacobi branch)
p = d / "solver.c"
s = p.read_text()
if "cusky_dn_syevd" not in s:
    i = s.index("#include"); j = s.index("\n", i) + 1
    s = s[:j] + '#ifdef CUSKY_DENSE\n#include "cusky_dn.h"      /* cuSKY stage 4: dense block kernels on the GPU */\n#endif\n' + s[j:]
    old = "    if (g_smalleig && n <= SMALLEIG_N) return sym_eig_jacobi(n, A, lda, w);\n    int lwork = 1 + 6 * n + 2 * n * n, liwork = 3 + 5 * n, info = 0;\n"
    if s.count(old) != 1: sys.exit("apply_dense_hooks: sym_eig anchor")
    s = s.replace(old, "    if (g_smalleig && n <= SMALLEIG_N) return sym_eig_jacobi(n, A, lda, w);\n"
                       "#ifdef CUSKY_DENSE\n    { int info_; if (n > 16 && cusky_dn_syevd(n, A, lda, w, &info_)) return info_; }\n#endif\n"
                       "    int lwork = 1 + 6 * n + 2 * n * n, liwork = 3 + 5 * n, info = 0;\n")
    # prod_pat (Zi F R on a constraint pattern): routes 0 and 1 are serial loops on the main thread; on the GPU two
    # DGEMMs from order CUSKY_DENSE_MINN (after the sparse-Z route, which keeps its own)
    old2 = "    if (pt->route == 2) { prod3(n, s->Zi, F, Rm, s->W, out); return; }\n"
    if s.count(old2) != 1: sys.exit("apply_dense_hooks: prod_pat anchor")
    s = s.replace(old2, "#ifdef CUSKY_DENSE\n    if (cusky_dn_prod3(n, s->Zi, F, Rm, out)) return;\n#endif\n" + old2)
    # aug_maxstep (the end phase's step length: the eigenvalues of an n x n matrix by LAPACK's dsyev, one thread)
    old3 = "    double *ev = malloc(sizeof(double) * (n + 1)), wq; int lw = -1, info = 0;\n    BL(dsyev_)(\"N\", \"L\", &n, wk, &n, ev, &wq, &lw, &info);\n"
    if s.count(old3) != 1: sys.exit("apply_dense_hooks: aug_maxstep anchor")
    s = s.replace(old3, "    double *ev = malloc(sizeof(double) * (n + 1)), wq; int lw = -1, info = 0;\n"
                        "#ifdef CUSKY_DENSE\n    if (cusky_dn_syev_n(n, wk, ev, &info)) { if (info == 0 && ev[0] < 0) a = -1.0 / ev[0]; free(ev); return info == 0 ? a : 0.0; }\n#endif\n"
                        "    BL(dsyev_)(\"N\", \"L\", &n, wk, &n, ev, &wq, &lw, &info);\n")
    # sdp_maxstep_lam: the Lanczos operator L^-1 D L^-T on the device (where BRISK's own parallel operator would run)
    old4 = "    int kk = 0;\n    double scale = 0, theta = 0, res = 0;\n    for (int j = 0; j < K; j++) {\n        double *qj = Q + (size_t)j * n;\n        memcpy(s->v1, qj, sizeof(double) * n);\n        if (L == ZSP_L) zsp_op(n, s, D, qj, w);\n        else if (par) {\n"
    if s.count(old4) != 1: sys.exit("apply_dense_hooks: lanczos anchor")
    s = s.replace(old4, "    int kk = 0;\n    double scale = 0, theta = 0, res = 0;\n"
                        "#ifdef CUSKY_DENSE\n    const int lz_gpu = L && L != ZSP_L && par && cusky_dn_lz_begin(n, L, D);\n#else\n    const int lz_gpu = 0;\n#endif\n"
                        "    for (int j = 0; j < K; j++) {\n        double *qj = Q + (size_t)j * n;\n        memcpy(s->v1, qj, sizeof(double) * n);\n        if (L == ZSP_L) zsp_op(n, s, D, qj, w);\n"
                        "#ifdef CUSKY_DENSE\n        else if (lz_gpu && cusky_dn_lz_op(qj, w)) { }\n#endif\n        else if (par) {\n")
    old5 = "    res = ritz_bound(kk, alpha, beta, &theta);\n    if (qw && warm_on && res < 1e299) {"
    if s.count(old5) != 1: sys.exit("apply_dense_hooks: lanczos end anchor")
    s = s.replace(old5, "#ifdef CUSKY_DENSE\n    if (lz_gpu) cusky_dn_lz_end();\n#endif\n    (void)lz_gpu;\n" + old5)
    p.write_text(s)
    print("apply_dense_hooks: solver.c: sym_eig, prod_pat, aug_maxstep and Lanczos hooks")
# the sparse-Z route (BRISK 5.12: Z as a sparse Cholesky factor, X and Z^-1 dense): Z^-1 F R by DGEMMs against a device
# copy of the dense Z^-1 BRISK forms every iteration (CUSKY_ZSP=1); the copy is tied to the factor's count of
# factorizations (schol_fgen), so a product for any other factor state runs BRISK's sparse solves
p = d / "sparsechol.c"
s = p.read_text()
if "schol_fgen" not in s:
    s += "\n/* cuSKY: the number of factorizations of S so far (the sparse-Z route ties its device copy of the inverse to it) */\nlong schol_fgen(const SChol *S) { return S ? S->fgen : -1; }\n"
    p.write_text(s)
    print("apply_dense_hooks: sparsechol.c: schol_fgen")
p = d / "solver.c"
s = p.read_text()
if "cusky_zsp_prod" not in s:
    inc = '#ifdef CUSKY_DENSE\n#include "cusky_dn.h"      /* cuSKY stage 4: dense block kernels on the GPU */\n#endif\n'
    if s.count(inc) != 1: sys.exit("apply_dense_hooks: solver.c include anchor")
    s = s.replace(inc, '#ifdef CUSKY_DENSE\n#include "cusky_dn.h"      /* cuSKY stage 4: dense block kernels on the GPU */\nlong schol_fgen(const SChol *S);\n#endif\n')
    # helpers before prod_zsp: the probe (CUSKY_ZSP_PROBE=k: every product runs BRISK's sparse solves, and the first k
    # are also computed on the GPU and compared)
    anchor = "static void prod_zsp(int n, BS *s, const double *F, const double *Rm, double *out) {\n"
    if s.count(anchor) != 1: sys.exit("apply_dense_hooks: prod_zsp anchor")
    helpers = r"""#ifdef CUSKY_DENSE
static __thread int g_zsp_cpu_;          /* (the probe's own call of BRISK's path) */
static int zsp_probe_k(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_ZSP_PROBE"); v = e ? atoi(e) : 0; } return v; }
static int zsp_probe_take(void) { static int k = 0; int t = 0;
    _Pragma("omp critical(cusky_zsp_probe)")
    { if (k < zsp_probe_k()) { k++; t = k; } }
    return t; }
static void zsp_probe_cmp(int t, int n, const double *cpu, const double *gpu, const char *what) {
    double md = 0, mc = 0;
    for (size_t i = 0; i < (size_t)n * n; i++) { const double d = fabs(cpu[i] - gpu[i]), c = fabs(cpu[i]); if (d > md) md = d; if (c > mc) mc = c; }
    fprintf(stderr, "   [cuSKY sparse-Z probe %d (%s, n %d): max |GPU - CPU| %.3e, max |CPU| %.3e, relative %.3e]\n", t, what, n, md, mc, mc > 0 ? md / mc : md);
}
#endif
"""
    s = s.replace(anchor, helpers + anchor)
    b = body_start(s, "prod_zsp")
    s = s[:b] + r"""
#ifdef CUSKY_DENSE
    if (!g_zsp_cpu_) {
        if (zsp_probe_k() > 0) {
            const int t_ = zsp_probe_take();
            double *g_ = t_ ? malloc(sizeof(double) * (size_t)n * n) : NULL;
            if (g_ && cusky_zsp_prod(s->zf, schol_fgen(s->zf), n, F, Rm, NULL, NULL, g_)) {
                g_zsp_cpu_ = 1; prod_zsp(n, s, F, Rm, out); g_zsp_cpu_ = 0;
                zsp_probe_cmp(t_, n, out, g_, "prod_zsp"); free(g_); return;
            }
            free(g_);
        } else if (cusky_zsp_prod(s->zf, schol_fgen(s->zf), n, F, Rm, NULL, NULL, out)) return;
    }
#endif""" + s[b:]
    b = body_start(s, "prod_zsp2")
    s = s[:b] + r"""
#ifdef CUSKY_DENSE
    if (!g_zsp_cpu_) {
        if (zsp_probe_k() > 0) {
            const int t_ = zsp_probe_take();
            double *g_ = t_ ? malloc(sizeof(double) * (size_t)n * n) : NULL;
            if (g_ && cusky_zsp_prod(s->zf, schol_fgen(s->zf), n, F1, R1, f2, R2, g_)) {
                g_zsp_cpu_ = 1; prod_zsp2(n, s, F1, R1, f2, R2, out); g_zsp_cpu_ = 0;
                zsp_probe_cmp(t_, n, out, g_, "prod_zsp2"); free(g_); return;
            }
            free(g_);
        } else if (cusky_zsp_prod(s->zf, schol_fgen(s->zf), n, F1, R1, f2, R2, out)) return;
    }
#endif""" + s[b:]
    old = "                } else schol_inverse(s->zf, s->Zi, n);\n"
    if s.count(old) != 2: sys.exit(f"apply_dense_hooks: schol_inverse anchors ({s.count(old)})")
    s = s.replace(old, old + "#ifdef CUSKY_DENSE\n                (void)cusky_zsp_zi(s->zf, schol_fgen(s->zf), n, s->zcp, s->zri, s->Zi);\n#endif\n")
    old = "        schol_free(s->zf); free(s->zcp); free(s->zri);"
    if s.count(old) != 2: sys.exit(f"apply_dense_hooks: schol_free anchors ({s.count(old)})")
    s = s.replace(old, "#ifdef CUSKY_DENSE\n        cusky_zsp_forget(s->zf);\n#endif\n" + old)
    p.write_text(s)
    print("apply_dense_hooks: solver.c: sparse-Z products, inverse uploads, forget")
# the end phase's direct LAPACK calls (BRISK runs OpenBLAS on one thread: these run on one core at the block's order):
# sqrt_restore's X^{1/2} by dsyrk and its trial Choleskys, polish_xmetric's Z^-1 by dpotrf + dpotri
p = d / "solver.c"
s = p.read_text()
if "cusky_dn_syrk" not in s:
    old = '            BL(dsyrk_)("L", "N", &n, &n, &DONE, Q, &n, &DZERO, D[k], &n);\n            lower_to_full(n, D[k]);\n'
    if s.count(old) != 1: sys.exit("apply_dense_hooks: sqrt_restore dsyrk anchor")
    s = s.replace(old, '#ifdef CUSKY_DENSE\n            if (!cusky_dn_syrk("L", "N", n, n, 1.0, Q, n, 0.0, D[k], n))\n#endif\n' + old)
    old = '                BL(dpotrf_)("L", &n, Fk[k], &n, &info);\n                if (info == 0) break;\n'
    if s.count(old) != 1: sys.exit("apply_dense_hooks: sqrt_restore dpotrf anchor")
    s = s.replace(old, '#ifdef CUSKY_DENSE\n                if (!cusky_dn_potrf(n, Fk[k], n, &info))\n#endif\n' + old)
    old = '        BL(dpotrf_)("L", &n, Zi[k], &n, &info);\n        if (info == 0) BL(dpotri_)("L", &n, Zi[k], &n, &info);\n'
    if s.count(old) != 1: sys.exit("apply_dense_hooks: polish_xmetric anchor")
    s = s.replace(old, '#ifdef CUSKY_DENSE\n        if (!cusky_dn_potrf(n, Zi[k], n, &info))\n#endif\n'
                       '        BL(dpotrf_)("L", &n, Zi[k], &n, &info);\n'
                       '#ifdef CUSKY_DENSE\n        if (info == 0 && cusky_dn_potri_full(n, Zi[k], n, &info)) { }\n        else\n#endif\n'
                       '        if (info == 0) BL(dpotri_)("L", &n, Zi[k], &n, &info);\n')
    p.write_text(s)
    print("apply_dense_hooks: solver.c: sqrt_restore and polish_xmetric's direct LAPACK calls")
# postsolve.c: its direct LAPACK/BLAS calls (one thread each): the recovery's Cholesky ladder (chol_reg), the lambda_min
# ladders (ps_lammin), the recovery's triangular solves, products and rank-k updates. Every call becomes
# "GPU if the layer takes it (order >= CUSKY_DENSE_MINN, outside parallel regions), else the same LAPACK call".
import re as _re
p = d / "postsolve.c"
s = p.read_text()
if "cusky_dn.h" not in s:
    i = s.index("#include"); j = s.index("\n", i) + 1
    s = s[:j] + '#ifdef CUSKY_DENSE\n#include "cusky_dn.h"      /* cuSKY stage 4: dense block kernels on the GPU */\n#endif\n' + s[j:]
    def args(a):
        out, depth, cur = [], 0, ""
        for ch in a:
            if ch == "," and depth == 0: out.append(cur.strip()); cur = ""; continue
            depth += (ch == "(") - (ch == ")"); cur += ch
        out.append(cur.strip()); return out
    def val(x): return x[1:] if x.startswith("&") else "*(" + x + ")"
    MAP = {"dpotrf_": (5, lambda A: f"cusky_dn_potrf({val(A[1])}, {A[2]}, {val(A[3])}, {A[4]})" if A[0] == '"L"' else None),
           "dtrsm_": (11, lambda A: f"cusky_dn_trsm({A[0]}, {A[1]}, {A[2]}, {A[3]}, {val(A[4])}, {val(A[5])}, {val(A[6])}, {A[7]}, {val(A[8])}, {A[9]}, {val(A[10])})"),
           "dgemm_": (13, lambda A: f"cusky_dn_gemm({A[0]}, {A[1]}, {val(A[2])}, {val(A[3])}, {val(A[4])}, {val(A[5])}, {A[6]}, {val(A[7])}, {A[8]}, {val(A[9])}, {val(A[10])}, {A[11]}, {val(A[12])})"),
           "dsyrk_": (10, lambda A: f"cusky_dn_syrk({A[0]}, {A[1]}, {val(A[2])}, {val(A[3])}, {val(A[4])}, {A[5]}, {val(A[6])}, {val(A[7])}, {A[8]}, {val(A[9])})" if A[0] == '"L"' else None)}
    n_hooked = 0
    def sub(mt):
        global n_hooked
        name, a = mt.group(1), args(mt.group(2))
        na, f = MAP[name]
        if len(a) != na: sys.exit(f"apply_dense_hooks: postsolve.c: {name} with {len(a)} arguments")
        g = f(a)
        if g is None: return mt.group(0)
        n_hooked += 1
        return "{\n#ifdef CUSKY_DENSE\n if (!" + g + ")\n#endif\n " + mt.group(0) + " }"
    s = _re.sub(r"BL\((dpotrf_|dtrsm_|dgemm_|dsyrk_)\)\(([^;]*)\);", sub, s)
    p.write_text(s)
    print(f"apply_dense_hooks: postsolve.c: {n_hooked} direct LAPACK/BLAS calls offered to the GPU")
