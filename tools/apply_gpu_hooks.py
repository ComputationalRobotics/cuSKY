#!/usr/bin/env python3
"""Applies cuSKY's GPU hooks to BRISK 1.6.5's solver.c and main.c (stage 2: dense Schur factor/solve/products).

Every edit is an exact-text replacement that must match the expected number of times, so a changed upstream
file fails loudly instead of being patched in the wrong place. All new code is under #ifdef CUSKY_GPU: built
without that macro, the patched files compile to BRISK's own behaviour.
usage: python3 apply_gpu_hooks.py <pristine brisk dir> <output brisk dir>
"""
import sys, pathlib

def edit(text, old, new, count=1, what=""):
    n = text.count(old)
    if n != count:
        sys.exit(f"apply_gpu_hooks: expected {count} match(es) for {what!r}, found {n}")
    return text.replace(old, new)

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
s = (src / "solver.c").read_text()

# 1. the backend's interface
s = edit(s, '#include "socp.h"\n',
 '#include "socp.h"\n#ifdef CUSKY_GPU\n#include "cusky_gpu.h"     /* cuSKY: the dense Schur complement on the GPU (gpu/cusky_dense.cu) */\n#endif\n',
 what="include")

# 2. the device state in the Schur structure
s = edit(s, "    struct LrCorr *lr;        /* (NULL: none) */\n} Schur;",
 "    struct LrCorr *lr;        /* (NULL: none) */\n"
 "    void *gpu;                /* cuSKY: device state of the dense Schur complement (CuskyDense), or NULL */\n"
 "    int gpu_up;               /* cuSKY: the device holds the M now assembled on the host */\n} Schur;",
 what="Schur struct")

# 3. products with M: the device copy when it is current
s = edit(s, "    else if (!S->mT_ok || S->low_M) par_symv('L', m, alpha, S->M, x, beta, y);\n",
 "#ifdef CUSKY_GPU\n"
 "    else if (S->gpu && S->gpu_up && cusky_mv_on_gpu()) cusky_dense_mv((CuskyDense *)S->gpu, 1, alpha, x, beta, y);\n"
 "#endif\n"
 "    else if (!S->mT_ok || S->low_M) par_symv('L', m, alpha, S->M, x, beta, y);\n",
 what="schur_mv_ dense")

# 4. a new assembly makes the device copy stale
s = edit(s, "static void schur_zero(Schur *S) {\n    S->mv_ok = 0;\n",
 "static void schur_zero(Schur *S) {\n    S->mv_ok = 0;\n    S->gpu_up = 0;                  /* cuSKY */\n",
 what="schur_zero")

# 5. the dense factorization on the device (BRISK's rules, see schur_factor_gpu)
s = edit(s, "static int schur_factor_(Schur *S) {\n    if (S->SC) {\n",
 r'''#ifdef CUSKY_GPU
/* cuSKY: BRISK's dense factorization (schur_factor_ below) with the factor on the device. The host M stays as
 * assembled (lower triangle, low_M = 1, mT_ok = 0), so every host-side use of M remains valid. The rules are
 * BRISK's, unchanged: D = diag(M)^-1/2; the FP32 attempt when allow_float and not want_double, kept when the
 * smallest squared pivot is >= 1e-6 (BRISK_FLPMIN); otherwise FP64 from the regularization hint, the pivot test
 * against pivtol, the floor schur_reg_floor, x100 per failure, ten attempts. Not supported on the device:
 * BRISK_DTINY (the tiny-pivot mode; the device is not used when it is set). */
static int schur_factor_gpu(Schur *S) {
    CuskyDense *G = (CuskyDense *)S->gpu;
    const int m = S->m;
    int info = 0;
    cusky_dense_upload(G, S->M);
    S->gpu_up = 1;
    for (int i = 0; i < m; i++) S->Md[i] = S->M[i + (size_t)i * m];
    for (int i = 0; i < m; i++) { const double d = S->Md[i]; S->D[i] = d > 0 ? 1.0 / sqrt(d) : 1.0; }
    if (S->allow_float && !S->want_double) {
        double pmin = 0;
        info = cusky_dense_factor_f(G, S->D, &pmin);
        if (info == 0) {
            static double fl_pmin = -1; if (fl_pmin < 0) { const char *e = getenv("BRISK_FLPMIN"); fl_pmin = e ? atof(e) : 1e-6; }
            if (getenv("BRISK_FACTDBG")) printf("       [spotrf (GPU) m %d pmin %.2e]\n", m, pmin);
            if (pmin >= fl_pmin) { S->is_float = 1; S->reg = 0; S->nfloat++; return 0; }
        }
        S->want_double = 1;
    }
    S->is_float = 0;
    double reg = S->reg_hint ? fmax(schur_reg_floor(S), 0.01 * S->reg_ok) : 0;
    for (int attempt = 0; attempt < 10; attempt++) {
        double pmin = 1.0;
        const double tpf = wtime();
        info = cusky_dense_factor_d(G, S->D, reg, &pmin);
        if (getenv("BRISK_FACTDBG")) printf("       [dpotrf (GPU) m %d reg %.0e info %d %.3fs]\n", m, reg, info, wtime() - tpf);
        if (info == 0) {
            if (pmin >= S->pivtol || reg >= schur_reg_floor(S)) {
                S->reg = reg; if (reg > 0) S->nreg++;
                S->min_pivot = pmin;
                if (S->use_hint) { S->reg_hint = reg > 0; S->reg_ok = reg; }
                return 0;
            }
            reg = fmax(schur_reg_floor(S), reg * 100);
            continue;
        }
        reg = (reg == 0) ? schur_reg_first(S) : reg * 100;
    }
    return info;
}
#endif
static int schur_factor_(Schur *S) {
    if (S->SC) {
''', what="schur_factor_ head")
s = edit(s, "    if (S->E) return schur_factor_env(S);\n    int m = S->m, info = 0;\n",
 "    if (S->E) return schur_factor_env(S);\n#ifdef CUSKY_GPU\n    if (S->gpu) return schur_factor_gpu(S);\n#endif\n    int m = S->m, info = 0;\n",
 what="schur_factor_ dense entry")

# 6. one right-hand side: the device factor
s = edit(s, "        env_solve(E, S->e1);\n        for (int i = 0; i < m; i++) { int o = E->perm[i]; z[o] = S->e1[i] * S->D[o]; }\n        return;\n    }\n    if (S->is_float) {\n",
 "        env_solve(E, S->e1);\n        for (int i = 0; i < m; i++) { int o = E->perm[i]; z[o] = S->e1[i] * S->D[o]; }\n        return;\n    }\n"
 "#ifdef CUSKY_GPU\n    if (S->gpu) { cusky_dense_prec((CuskyDense *)S->gpu, 1, r, z); return; }\n#endif\n    if (S->is_float) {\n",
 what="schur_prec_")

# 7. several right-hand sides
s = edit(s, "    if (S->SC || S->E) { for (int c = 0; c < k; c++) schur_prec(S, R + (size_t)c * m, Zo + (size_t)c * m); return; }\n",
 "    if (S->SC || S->E) { for (int c = 0; c < k; c++) schur_prec(S, R + (size_t)c * m, Zo + (size_t)c * m); return; }\n"
 "#ifdef CUSKY_GPU\n    if (S->gpu) { const double tg0 = wtime(); cusky_dense_prec((CuskyDense *)S->gpu, k, R, Zo); g_solprof_p[0] += wtime() - tg0; g_solprof_p[1] += k; return; }\n#endif\n",
 what="schur_prec_multi")
s = edit(s, "    if (!S->mT_ok || S->low_M) { xsymm(\"L\", \"L\", &m, &k, &alpha, S->M, &m, X, &m, &beta, Y, &m); return; }\n",
 "#ifdef CUSKY_GPU\n    if (S->gpu && S->gpu_up && cusky_mv_on_gpu()) { const double tg0 = wtime(); cusky_dense_mv((CuskyDense *)S->gpu, k, alpha, X, beta, Y); g_solprof_p[2] += wtime() - tg0; g_solprof_p[3] += k; return; }\n#endif\n"
 "    if (!S->mT_ok || S->low_M) { xsymm(\"L\", \"L\", &m, &k, &alpha, S->M, &m, X, &m, &beta, Y, &m); return; }\n",
 what="schur_mv_multi")

# 8. the NT line search's triangular solves with the factor
s = edit(s, "    for (int i = 0; i < m; i++) w[i] = v[i] * S->D[i];\n    BL(dtrsv_)(\"L\", \"N\", \"N\", &m, S->Mc, &m, w, &IONE);\n}\n",
 "#ifdef CUSKY_GPU\n    if (S->gpu) { cusky_dense_lhatN((CuskyDense *)S->gpu, v, w); return; }\n#endif\n"
 "    for (int i = 0; i < m; i++) w[i] = v[i] * S->D[i];\n    BL(dtrsv_)(\"L\", \"N\", \"N\", &m, S->Mc, &m, w, &IONE);\n}\n",
 what="lhat_solveN")
s = edit(s, "static void lhat_solveT(Schur *S, const double *z, double *y) {\n    const int m = S->m;\n",
 "static void lhat_solveT(Schur *S, const double *z, double *y) {\n    const int m = S->m;\n"
 "#ifdef CUSKY_GPU\n    if (S->gpu && !S->E) { cusky_dense_lhatT((CuskyDense *)S->gpu, z, y); return; }\n#endif\n",
 what="lhat_solveT")

# 9. the QR-factor experiment writes its own factor into Mc: not with the device factor
s = edit(s, "    if (Sc->SC || Sc->E || Sc->bF || Sc->is_float || !Sc->Mc || !Sc->D) return 1;\n",
 "    if (Sc->SC || Sc->E || Sc->bF || Sc->is_float || !Sc->Mc || !Sc->D) return 1;\n#ifdef CUSKY_GPU\n    if (Sc->gpu) return 1;\n#endif\n",
 what="hsd_qr_factor guard")

# 10. device state with the host array (both dense allocations: the main IPM and the dual method), freed before it
s = edit(s, "        Sc.M = amalloc(sizeof(double) * (size_t)m * m);\n        Sc.Mc = Sc.M;                                   /* 4.26: the factor in place */\n        Sc.Md = malloc(sizeof(double) * (m + 1)); Sc.low_M = 1;\n",
 "        Sc.M = amalloc(sizeof(double) * (size_t)m * m);\n        Sc.Mc = Sc.M;                                   /* 4.26: the factor in place */\n        Sc.Md = malloc(sizeof(double) * (m + 1)); Sc.low_M = 1;\n"
 "#ifdef CUSKY_GPU\n        { const char *dt = getenv(\"BRISK_DTINY\"); if (cusky_gpu_wanted(m) && !(dt && atoi(dt))) Sc.gpu = cusky_dense_create(m); }\n#endif\n",
 count=2, what="dense allocation")
s = edit(s, "    free(Sc.M); free(Sc.Md); free(Sc.Mf);",
 "#ifdef CUSKY_GPU\n    cusky_dense_destroy((CuskyDense *)Sc.gpu); Sc.gpu = NULL;\n#endif\n    free(Sc.M); free(Sc.Md); free(Sc.Mf);",
 count=2, what="dense free")
(dst / "solver.c").write_text(s)

m = (src / "main.c").read_text()
m = edit(m, '        printf("BRISK %s interior-point SDP solver\\n", BRISK_VERSION);\n',
 '        printf("BRISK %s interior-point SDP solver\\n", BRISK_VERSION);\n'
 '#ifdef CUSKY_GPU\n        printf("cuSKY 0.1: the dense Schur complement on the GPU (factor, solves, products; CUSKY_GPU=%s, CUSKY_GPU_MINM=%s)\\n",\n'
 '               getenv("CUSKY_GPU") ? getenv("CUSKY_GPU") : "1", getenv("CUSKY_GPU_MINM") ? getenv("CUSKY_GPU_MINM") : "1000");\n#endif\n',
 what="banner")
(dst / "main.c").write_text(m)
print("apply_gpu_hooks: solver.c and main.c patched")
