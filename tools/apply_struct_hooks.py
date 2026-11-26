#!/usr/bin/env python3
"""cuSKY structured Direct IPM, 2026-11-23 (build d11; d10 and x1-x6 were development builds): the structure-aware Newton solver's hooks in BRISK's sparse Schur
path. All of it is off unless switched on at run time; off, the solver's arithmetic and output are BRISK's/cuSKY's as
before (checked bitwise against build d9).

Switches (environment):
  CUSKY_STRUCT=1             the structured path: detection on the Schur pattern (gpu/cusky_struct.c), the structured
                             order when its symbolic flops are below CUSKY_STRUCT_ORDER_FACTOR (1.0) x BRISK's own
                             order, the memory-scaled pattern cap, the GPU numeric factorization and solves
  CUSKY_STRUCT_ORDER=0       (with CUSKY_STRUCT) the structured order not considered (ablation)
  CUSKY_SPGPU=0|1            the GPU factorization and solves (default: = CUSKY_STRUCT); CUSKY_SPGPU_SOLVE=0: solves on
                             the CPU; CUSKY_SPGPU_GRAPH=0:
                             no CUDA graph for the one-column solve; CUSKY_SPGPU_CHECK=1: a residual probe of every GPU
                             factor against M (b = M v, x = M^-1 b, |b - M x| / (|M||x| + |b|) <= 1e-9, else the CPU
                             refactors); CUSKY_SPGPU_RECHECK=0: no CPU re-check of failed solves (below);
                             CUSKY_SPGPU_MV=0: the products with M (residual checks, refinement) on the CPU (default: on
                             the GPU from a device copy of the factored values, until the next host write or unrestricted
                             access to its storage; CUSKY_SPGPU_MVCHECK=1: the CPU's product too,
                             compared); CUSKY_SPGPU_MINFLOPS (1e11) and CUSKY_SPGPU_MINSN (1e8 per supernode): the factors
                             the GPU path takes; CUSKY_SPGPU_LAZY=0: the factor downloaded after every factorization;
                             CUSKY_SPGPU_REGISTER=0: the values not pinned in place; CUSKY_SPGPU_PINNED=0: no pinned staging;
                             CUSKY_SPGPU_SKIPCOPY=0: the values copied on the host as before; CUSKY_SPGPU_NB2=<n>: the strip
                             width of the two-level blocking (256; 64 = one level)
  CUSKY_STAGE_ASM=1          batch local PSD contributions to a sparse Schur matrix by global constraint column.
                             Requires CUSKY_STRUCT=1, CUSKY_GPUASM=1 and a detected chain. FP64, opt-in.
                             Other cones and unsupported blocks use their existing assembly paths.
  CUSKY_ADJCAP=<n>           schur_pattern's adjacency cap (BRISK: 2e8 fixed). With CUSKY_STRUCT and a chain found on the
                             pattern: 2 x BRISK's memory-scaled fill cap (2 x 1e8 x memory / 8 GB), at most 2.0e9 (the
                             analysis's 32-bit indices); without a chain BRISK's 2e8 (no rerouting of other problems).
                             CUSKY_ADJCAP=<n> > 0 forces n (at most 2.0e9), 0 forces 2e8
Validation of every solve against the full assembled M is BRISK's own (schur_solve_: r = rhs - M x with schol_mv_abs, PCG
refinement); added: when a solve on a GPU factor ends above 10 x its target, the factor is recomputed on the CPU with the
same shift and pivot rule and the solve repeated (the better kept); after 2 cases where the CPU factor was 10 x better
the GPU factorization is switched off for the run, after 2 where it was not, the re-checks stop (the system itself is
the limit). Counts in the summary ("cuSKY sparse GPU: ...").
usage: python3 apply_struct_hooks.py <brisk dir>   (in place; after the other hook scripts)"""
import sys, pathlib

d = pathlib.Path(sys.argv[1])


def once(s, fname, anchor, new, where="after"):
    n = s.count(anchor)
    if n != 1: sys.exit(f"apply_struct_hooks: {fname}: anchor {anchor[:90]!r} found {n} times")
    if where == "after": return s.replace(anchor, anchor + new)
    if where == "before": return s.replace(anchor, new + anchor)
    return s.replace(anchor, new)


# ------------------------------------------------------------------------------------------------------- sparsechol.c
f = d / "sparsechol.c"; s = f.read_text()
if "cuSKY structured" in s: sys.exit("apply_struct_hooks: sparsechol.c already patched")
s = once(s, "sparsechol.c", "    struct SWk *wk;          /* (26 October 2026, ISSUES 526) the work buffers of the factorization and the solves */\n",
         "    int cusky_gpu; long cusky_fgen_gpu; double cusky_shift, cusky_tinypiv;   /* cuSKY structured (apply_struct_hooks.py): the GPU path */\n"
         "    int cusky_mv_valid, cusky_values_exposed; /* assembled values mirrored on device; persistent writable alias */\n"
         "    int cusky_stale, cusky_copy_skipped, cusky_reg;   /* the host copy of a GPU factor not downloaded yet; the values' copy skipped; pmat pinned */\n")
s = once(s, "sparsechol.c", "static const double DONE = 1.0, DZERO = 0.0;\n",
         "#ifdef CUSKY_SPGPU   /* cuSKY structured: the GPU path's entry points (defined at the end of this file) */\n"
         "static int cusky_sp_skip_copy(SChol *S);\nstatic void cusky_sp_host_sync(const SChol *S);\nstatic void cusky_sp_forget(SChol *S);\n"
         "static int cusky_sp_try(SChol *S, double shift);\nstatic int cusky_sp_solve_hook(const SChol *S, double *const *cols, int nrhs);\nvoid cusky_sp_unregister(void *p);\n"
         "static int cusky_sp_mv_hook(const SChol *S, const double *x, double *y, double *ya);\n"
         "#define CUSKY_SYNC(S) do { if ((S)->cusky_stale) cusky_sp_host_sync(S); } while (0)   /* a reader of the factor: its host copy first */\n"
         "#define CUSKY_SKIP_COPY(S) cusky_sp_skip_copy(S)\n#define CUSKY_FORGET(S) cusky_sp_forget(S)\n"
         "#else\n#define CUSKY_SYNC(S) do { } while (0)\n#define CUSKY_SKIP_COPY(S) 0\n#define CUSKY_FORGET(S) do { } while (0)\n#endif\n",
         where="before")
# Assembly-scoped accessors can be cached after the next factorization. An unrestricted
# pointer can outlive that factorization, so its matrix must keep reading host values.
s = once(s, "sparsechol.c", "double *schol_values(SChol *S) { sc_ensure(S); S->mval_ok = 0; return S->pmat; }",
         """static void schol_values_changed(SChol *S) {
    if (__atomic_load_n(&S->cusky_mv_valid, __ATOMIC_RELAXED))
        __atomic_store_n(&S->cusky_mv_valid, 0, __ATOMIC_RELAXED);
}
double *schol_assembly_values(SChol *S) {
    sc_ensure(S); schol_values_changed(S); S->mval_ok = 0; return S->pmat;
}
const double *schol_read_values(SChol *S) { sc_ensure(S); return S->pmat; }
double *schol_values(SChol *S) {
    S->cusky_values_exposed = 1;
    return schol_assembly_values(S);
}""", where="replace")
for signature in ("void schol_zero(SChol *S)", "void schol_gather_dense(SChol *S, const double *M)",
                  "void schol_add(SChol *S, size_t r, size_t c, double v)"):
    s = once(s, "sparsechol.c", signature + " {\n", "    schol_values_changed(S);\n")
s = once(s, "sparsechol.c", "static void mv_prepare(const SChol *S) {\n",
         "    if (S->cusky_values_exposed && S->pan != S->pmat) ((SChol *)S)->mval_ok = 0;\n")
s = once(s, "sparsechol.c", "void schol_release_factor(SChol *S) { if (S->pan != S->pmat) free(S->pan); S->pan = NULL; }",
         "void schol_release_factor(SChol *S) { CUSKY_FORGET(S); if (S->pan != S->pmat) free(S->pan); S->pan = NULL; }", where="replace")
s = once(s, "sparsechol.c", "void schol_free(SChol *S) {\n    if (!S) return;\n", "    CUSKY_FORGET(S);\n#ifdef CUSKY_SPGPU\n    if (S->cusky_reg == 1) { cusky_sp_unregister(S->pmat); S->cusky_reg = 0; }   /* (pinned in place: unpinned before it is freed) */\n#endif\n")
s = once(s, "sparsechol.c", "static int schol_factor_(SChol *S, double shift) {\n    S->fgen++;\n", "    CUSKY_FORGET(S);                 /* (cuSKY structured: a new factor replaces any on the device) */\n")
s = once(s, "sparsechol.c", "        {   /* 17 October 2026: the copy of the values by chunks on the threads (the first one also faults the new",
         "        if (!CUSKY_SKIP_COPY(S)) {   /* (cuSKY structured: skipped when the GPU factors them, done on its fallback) 17 October 2026: the copy of the values by chunks on the threads (the first one also faults the new",
         where="replace")
s = once(s, "sparsechol.c", "    if (!S->ul_ptr) sc_build_tree(S);\n    S->fail = 0; S->stopped = 0;\n    int nt = 1;\n",
         "    if (!S->ul_ptr) sc_build_tree(S);\n    S->fail = 0; S->stopped = 0;\n"
         "#ifdef CUSKY_SPGPU\n    if (cusky_sp_try(S, shift) == 0) return 0;      /* cuSKY structured: the GPU factorization (else the CPU's, below) */\n#endif\n"
         "    int nt = 1;\n", where="replace")
s = once(s, "sparsechol.c", "void schol_solve(const SChol *S, double *b, double *work) {\n    if (!S->pan) { static int w = 0; if (!w++) fprintf(stderr, \"brisk: internal: sparse solve without a factor\\n\"); memset(b, 0, sizeof(double) * S->m); return; }\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0) { double *cols[1] = { b }; if (cusky_sp_solve_hook(S, cols, 1)) return; }\n#endif\n    CUSKY_SYNC(S);\n")
s = once(s, "sparsechol.c", "void schol_solve2(const SChol *S, double *b1, double *b2, double *work) {\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0 && S->pan) { double *cols[2] = { b1, b2 }; if (cusky_sp_solve_hook(S, cols, 2)) return; }\n#endif\n    CUSKY_SYNC(S);\n")
s = once(s, "sparsechol.c", "void schol_solve_many(const SChol *S, double *Bm, int nrhs, double *work) {\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0 && S->pan && nrhs > 0 && nrhs <= 4096) {\n"
         "        double **cols = malloc(sizeof(double *) * (size_t)nrhs);\n"
         "        if (cols) { for (int c = 0; c < nrhs; c++) cols[c] = Bm + (size_t)c * S->m; const int ok = cusky_sp_solve_hook(S, cols, nrhs); free(cols); if (ok) return; }\n"
         "    }\n#endif\n    CUSKY_SYNC(S);\n")
s = once(s, "sparsechol.c", "static void schol_mv_(const SChol *S, const double *x, double *y) {\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0 && cusky_sp_mv_hook(S, x, y, NULL)) return;   /* cuSKY structured: M x on the GPU */\n#endif\n")
s = once(s, "sparsechol.c", "void schol_mv_abs(const SChol *S, const double *x, double *y, double *ya) {\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0 && cusky_sp_mv_hook(S, x, y, ya)) return;    /* cuSKY structured: M x and |M||x| on the GPU */\n#endif\n")
s = once(s, "sparsechol.c", "void schol_mv2(const SChol *S, const double *x1, const double *x2, double *y1, double *y2) {\n",
         "#ifdef CUSKY_SPGPU\n    if (S->cusky_gpu > 0 && cusky_sp_mv_hook(S, x1, y1, NULL) && cusky_sp_mv_hook(S, x2, y2, NULL)) return;\n#endif\n")
for fn in ["int schol_solve_mid(const SChol *S, double *b, void (*mid)(void *, double *), void *ctx) {\n",
           "int schol_solve_part(SChol *S, double *b, double *work, int nt) {\n",
           "void schol_solve_rows(const SChol *S, double *T, int ldt, int nrow) {\n",
           "void schol_inverse(const SChol *S, double *Zi, int ldz) {\n",
           "void schol_lsolve(const SChol *S, double *x) {\n",
           "int schol_lsolve_sparse(const SChol *S, const int *bi, const double *bv, int nb, double *x, int *sn, char *mark) {\n",
           "void schol_ltsolve_block(const SChol *S, double *Xt, int nrhs, double *acc) {\n",
           "void schol_lsolve_block(const SChol *S, double *Xt, int nrhs, double *acc) {\n",
           "void schol_ltsolve(const SChol *S, double *x) {\n",
           "double schol_logdet(const SChol *S) {\n",
           "void schol_pivots(const SChol *S, double *d) {\n"]:
    s = once(s, "sparsechol.c", fn, "    CUSKY_SYNC(S);                   /* (cuSKY structured: the factor's host copy) */\n")
s += r'''
/* ---- cuSKY structured (tools/apply_struct_hooks.py): the GPU numeric factorization and solves of a sparse factor -------- */
#ifdef CUSKY_SPGPU
#include <pthread.h>
#include "cusky_spchol.h"
static pthread_mutex_t g_cusky_sp_mx = PTHREAD_MUTEX_INITIALIZER;
static int g_cusky_sp_atexit = 0;
/* the GPU path is for factors with large fronts: at least CUSKY_SPGPU_MINFLOPS (1e11) flops in all and CUSKY_SPGPU_MINSN (1e8)
 * per supernode (thresholds set from the development runs: PushT N=5, 10, 20, PushBox N=200, broyden25; the same for every
 * problem). Below them the GPU lost to the 12-core CPU factorization: transfers and many small fronts and solves */
static double cusky_minflops(void) { static double v = -1; if (v < 0) { const char *e = getenv("CUSKY_SPGPU_MINFLOPS"); v = e ? atof(e) : 1e11; } return v; }
static double cusky_minsn(void) { static double v = -1; if (v < 0) { const char *e = getenv("CUSKY_SPGPU_MINSN"); v = e ? atof(e) : 1e8; } return v; }
static int cusky_sp_big_enough(const SChol *S) { return S->flops >= cusky_minflops() && S->ns > 0 && S->flops / S->ns >= cusky_minsn(); }
static int cusky_env_on(const char *n, int d) { const char *e = getenv(n); return e && *e ? atoi(e) != 0 : d; }
void schol_set_gpu(SChol *S, int on) {
    if (!S) return;
    S->cusky_gpu = on ? 1 : 0; S->cusky_fgen_gpu = -1;
    if (on && !g_cusky_sp_atexit) { g_cusky_sp_atexit = 1; atexit(cusky_sp_print); }
}
int schol_gpu_factored(const SChol *S) { return S && S->cusky_gpu > 0 && S->pan && S->cusky_fgen_gpu == S->fgen; }
/* a new factorization, a release or a free: any device factor of S is no longer wanted on the host */
static void cusky_sp_forget(SChol *S) {
    schol_values_changed(S);
    if (S->cusky_stale || S->cusky_fgen_gpu >= 0) { S->cusky_stale = 0; cusky_sp_drop_owner(S->uid); }
}
/* the host copy of the GPU factor, on the first reader that needs it (or before the device holds another factor) */
static void cusky_sp_host_sync(const SChol *Sc) {
    SChol *S = (SChol *)Sc;
    pthread_mutex_lock(&g_cusky_sp_mx);
    if (S->cusky_stale) {
        if (cusky_sp_download(S->uid, S->fgen, S->pan) == 0) cusky_sp_note("factor downloads on demand", 1);
        else {   /* (must not happen: the owner flush downloads it before the device buffer is reused) */
            fprintf(stderr, "cuSKY sparse GPU: the device factor of a stale host copy is gone: refactored on the CPU\n");
            cusky_sp_note("lost device factors (CPU refactorization)", 1);
            const int g = S->cusky_gpu; const double tp = S->tinypiv;
            S->cusky_gpu = 0; S->tinypiv = S->cusky_tinypiv;
            S->cusky_stale = 0; schol_factor(S, S->cusky_shift);
            S->tinypiv = tp; S->cusky_gpu = g;
        }
        S->cusky_stale = 0; cusky_sp_drop_owner(S->uid);
    }
    pthread_mutex_unlock(&g_cusky_sp_mx);
}
/* the prologue's copy of the values into the factor's storage is skipped when the GPU will factor them */
static int cusky_sp_skip_copy(SChol *S) {
    S->cusky_copy_skipped = 0;
    if (!cusky_env_on("CUSKY_SPGPU_SKIPCOPY", 1)) return 0;
    if (S->cusky_gpu <= 0 || S->sgn || S->dynpiv > 0 || !S->pan || S->pan == S->pmat || !cusky_sp_big_enough(S) || !cusky_sp_available()) return 0;
    S->cusky_copy_skipped = 1;
    return 1;
}
static void cusky_sp_copy_values(SChol *S) {      /* the skipped copy, for the CPU's factorization */
    if (!S->cusky_copy_skipped) return;
    const size_t n = S->pansz, ch = (size_t)1 << 18, nch = (n + ch - 1) / ch;
    double *dst = S->pan; const double *src = S->pmat;
    #pragma omp parallel for schedule(static) if (n >= ((size_t)1 << 21) && !omp_in_parallel())
    for (size_t h = 0; h < nch; h++) { const size_t a = h * ch, l = a + ch < n ? ch : n - a; memcpy(dst + a, src + a, sizeof(double) * l); }
    S->cusky_copy_skipped = 0;
}
/* the GPU factorization made the last factor of S, and its generation */
int schol_cpu_refactor(SChol *S) {
    const int g = S->cusky_gpu; const double tp = S->tinypiv;
    S->cusky_gpu = 0; S->tinypiv = S->cusky_tinypiv;
    const int r = schol_factor(S, S->cusky_shift);
    S->tinypiv = tp; S->cusky_gpu = g; S->cusky_fgen_gpu = -1;
    return r;
}
static int cusky_sp_solve_cols(const SChol *S, double *const *cols, int nrhs) {    /* (the lock held) */
    const int m = S->m;
    double *X = malloc(sizeof(double) * (size_t)m * (size_t)nrhs);
    if (!X) return 0;
    for (int c = 0; c < nrhs; c++) { const double *b = cols[c]; double *x = X + (size_t)c * m; for (int i = 0; i < m; i++) x[i] = b[S->perm[i]]; }
    const int r = cusky_sp_solve(S->uid, S->fgen, X, nrhs);
    if (r == 0) for (int c = 0; c < nrhs; c++) { double *b = cols[c]; const double *x = X + (size_t)c * m; for (int i = 0; i < m; i++) b[S->perm[i]] = x[i]; }
    free(X);
    return r == 0;
}
static _Thread_local int g_cusky_mv_bypass = 0;
static int cusky_sp_mv_hook(const SChol *S, const double *x, double *y, double *ya) {   /* M x (|M||x|) on the GPU: 1 done */
    static int on = -1; if (on < 0) on = cusky_env_on("CUSKY_SPGPU_MV", 1);
    static int chk = -1; if (chk < 0) chk = cusky_env_on("CUSKY_SPGPU_MVCHECK", 0);
    if (!on || g_cusky_mv_bypass || !S->pmat || !S->perm || !__atomic_load_n(&S->cusky_mv_valid, __ATOMIC_RELAXED)) return 0;
    if (pthread_mutex_trylock(&g_cusky_sp_mx) != 0) return 0;
    const int m = S->m;
    double *buf = malloc(sizeof(double) * 3 * (size_t)m);
    int ok = 0;
    if (buf) {
        double *xp = buf, *yp = buf + m, *yap = buf + 2 * (size_t)m;
        for (int i = 0; i < m; i++) xp[i] = x[S->perm[i]];
        if (cusky_sp_mv(S->uid, xp, yp, ya ? yap : NULL) == 0) {
            for (int i = 0; i < m; i++) y[S->perm[i]] = yp[i];
            if (ya) for (int i = 0; i < m; i++) ya[S->perm[i]] = yap[i];
            ok = 1;
        }
        free(buf);
    }
    pthread_mutex_unlock(&g_cusky_sp_mx);
    if (ok && chk) {   /* (a test: the CPU's product as well, the largest difference relative to max |M||x| recorded; the GPU's kept) */
        double *yc = malloc(sizeof(double) * 2 * (size_t)m);
        if (yc) {
            g_cusky_mv_bypass = 1; schol_mv_abs(S, x, yc, yc + m); g_cusky_mv_bypass = 0;
            double df = 0, sc = 0; for (int i = 0; i < m; i++) { df = fmax(df, fabs(y[i] - yc[i])); sc = fmax(sc, yc[m + i]); }
            static double worst = 0; const double r = sc > 0 ? df / sc : df;
            cusky_sp_note("mvcheck: products compared", 1);
            if (r > worst) { cusky_sp_note("mvcheck: largest difference / max |M||x| (increment)", r - worst); worst = r; }
            free(yc);
        }
    }
    return ok;
}
static int cusky_sp_solve_hook(const SChol *S, double *const *cols, int nrhs) {
    static int on = -1; if (on < 0) on = cusky_env_on("CUSKY_SPGPU_SOLVE", 1);
    if (!on || S->sgn || !S->pan || S->cusky_fgen_gpu != S->fgen) return 0;
    if (pthread_mutex_trylock(&g_cusky_sp_mx) != 0) return 0;
    const int ok = cusky_sp_solve_cols(S, cols, nrhs);
    pthread_mutex_unlock(&g_cusky_sp_mx);
    if (!ok) cusky_sp_note("solves left to the CPU (device solve not done)", nrhs);
    return ok;
}
/* the residual probe of a new GPU factor (CUSKY_SPGPU_CHECK=1): b = M v, x = (L L')^-1 b, eta = |b - M x|_inf / (|M||x|_inf + |b|_inf) */
static double cusky_sp_probe(SChol *S) {
    const int m = S->m;
    double *v = malloc(sizeof(double) * (size_t)m), *b = malloc(sizeof(double) * (size_t)m), *x = malloc(sizeof(double) * (size_t)m),
           *y = malloc(sizeof(double) * (size_t)m), *ya = malloc(sizeof(double) * (size_t)m);
    double eta = INFINITY;
    if (v && b && x && y && ya) {
        for (int i = 0; i < m; i++) v[i] = 1.0 + 0.5 * sin(0.7 * (double)i);
        schol_mv(S, v, b);
        memcpy(x, b, sizeof(double) * (size_t)m);
        double *cols[1] = { x };
        if (cusky_sp_solve_cols(S, cols, 1)) {
            schol_mv_abs(S, x, y, ya);
            double rn = 0, an = 0, bn = 0;
            for (int i = 0; i < m; i++) { rn = fmax(rn, fabs(b[i] - y[i])); an = fmax(an, ya[i]); bn = fmax(bn, fabs(b[i])); }
            eta = rn / (an + bn);
            if (!(eta == eta)) eta = INFINITY;
        }
    }
    free(v); free(b); free(x); free(y); free(ya);
    return eta;
}
static int cusky_sp_try(SChol *S, double shift) {
    S->cusky_shift = shift; S->cusky_tinypiv = S->tinypiv;
    if (S->cusky_gpu <= 0) { cusky_sp_copy_values(S); if (g_cusky_sp_atexit) { cusky_sp_note("CPU factorizations of the other sparse factors", 1); cusky_sp_note("CPU factorizations of the other sparse factors: flops", S->flops); } return 2; }
    static int check = -1; if (check < 0) check = cusky_env_on("CUSKY_SPGPU_CHECK", 0);
    static int verify = -1; if (verify < 0) verify = cusky_env_on("CUSKY_SPGPU_VERIFY", 0);
    static int lazy = -1; if (lazy < 0) lazy = cusky_env_on("CUSKY_SPGPU_LAZY", 1);
    const char *why = NULL;
    if (S->sgn) why = "signed factorization";
    else if (S->dynpiv > 0) why = "dynamic pivots";
    else if (S->pan == S->pmat) why = "in place";
    else if (!cusky_sp_big_enough(S)) why = "below CUSKY_SPGPU_MINFLOPS or CUSKY_SPGPU_MINSN";
    else if (!S->spar || !S->pan || !S->pmat) why = "no tree";
    else if (pthread_mutex_trylock(&g_cusky_sp_mx) != 0) why = "device busy";
    if (why) { char buf[160]; snprintf(buf, sizeof buf, "fallback:%s", why); cusky_sp_note(buf, 1); S->cusky_fgen_gpu = -1; cusky_sp_copy_values(S); return 2; }
    const int dl = !lazy || verify;            /* lazy: the factor stays on the device until a reader needs its host copy */
    if (S->cusky_reg == 0) S->cusky_reg = cusky_env_on("CUSKY_SPGPU_REGISTER", 1) && cusky_sp_register(S->pmat, S->pansz) == 0 ? 1 : -1;
    CuskySpView V = { S->uid, S->m, S->ns, S->ss, S->pnr, S->prow, S->prp, S->spar, S->pbase, S->pansz, S->pmat, S->pan,
                      shift, S->tinypiv, S->tinyreg, S->tinyfloor, S->tflag, S->flops, dl, S->cusky_reg == 1, !S->cusky_values_exposed };
    int nt = 0; why = "";
    const double t0 = omp_get_wtime();
    int r = cusky_sp_factor(&V, &nt, &why);
    if (r == 0) {
        __atomic_store_n(&S->cusky_mv_valid, !S->cusky_values_exposed && cusky_sp_has_M(S->uid), __ATOMIC_RELAXED);
        S->ntiny += nt;
        S->cusky_fgen_gpu = S->fgen;
        cusky_sp_set_fgen(S->uid, S->fgen);
        S->cusky_copy_skipped = 0;
        if (!dl) { S->cusky_stale = 1; cusky_sp_set_owner(S->uid, S->fgen, S->pan, S->pansz, &S->cusky_stale); }
        if (verify) {   /* (a test: the same factorization on the CPU, the factors compared entry by entry; the GPU's kept) */
            double *Lg = malloc(sizeof(double) * S->pansz);
            if (Lg) {
                memcpy(Lg, S->pan, sizeof(double) * S->pansz);
                const int nt0 = S->ntiny - nt;
                S->cusky_gpu = 0; S->ntiny = nt0;
                const double tc0 = omp_get_wtime();
                const int rc = schol_factor_(S, shift);
                const double tc = omp_get_wtime() - tc0;
                S->cusky_gpu = 1;
                const int ntc = S->ntiny - nt0;
                double worst = 0; long ndiffdrop = 0; int kw = -1;
                for (int k = 0; k < S->ns; k++) {
                    const int w = S->ss[k + 1] - S->ss[k], nr = S->pnr[k];
                    const double *a = Lg + S->pbase[k], *c = S->pan + S->pbase[k];
                    for (int j = 0; j < w; j++) {
                        const double da = a[(size_t)j * nr + j], dc = c[(size_t)j * nr + j];
                        if ((da >= 1e63) != (dc >= 1e63)) { ndiffdrop++; continue; }
                        double mx = 0, df = 0;
                        for (int r_ = j; r_ < nr; r_++) { const double x = a[(size_t)j * nr + r_], y = c[(size_t)j * nr + r_]; if (fabs(y) > mx && fabs(y) < 1e63) mx = fabs(y); if (fabs(y) < 1e63) df = fmax(df, fabs(x - y)); }
                        if (mx > 0 && df / mx > worst) { worst = df / mx; kw = k; }
                    }
                }
                printf("   [cuSKY sparse GPU verify: factorization %ld, shift %.1e, tinypiv %.1e: max over columns of |L_gpu - L_cpu| / |L_cpu| = %.2e "
                       "(supernode %d), tiny pivots GPU %d CPU %d, columns dropped by one only %ld, CPU rc %d, CPU %.3f s]\n",
                       S->fgen, shift, S->tinypiv, worst, kw, nt, ntc, ndiffdrop, rc, tc);
                cusky_sp_note("verify: largest column-relative difference (sum)", worst);
                memcpy(S->pan, Lg, sizeof(double) * S->pansz); free(Lg);
                S->ntiny = nt0 + nt; S->cusky_fgen_gpu = S->fgen; cusky_sp_set_fgen(S->uid, S->fgen);
            }
        }
        if (check) {
            if (shift == 0 && nt == 0) {
                const double eta = cusky_sp_probe(S);
                cusky_sp_note("probes", 1);
                { static double mx = 0; if (eta > mx) { cusky_sp_note("probe largest eta (increment)", eta - mx); mx = eta; } }
                if (!(eta <= 1e-9)) {
                    if (S->cusky_stale) { S->cusky_stale = 0; cusky_sp_drop_owner(S->uid); }
                    memcpy(S->pan, S->pmat, sizeof(double) * S->pansz);       /* the assembled values back: the CPU factors them */
                    S->cusky_fgen_gpu = -1; cusky_sp_invalidate(S->uid); r = 2; why = "probe residual above 1e-9";
                }
            } else cusky_sp_note("probes skipped (shift or tiny pivots)", 1);
        }
    } else { S->cusky_fgen_gpu = -1; cusky_sp_invalidate(S->uid); cusky_sp_copy_values(S); }
    pthread_mutex_unlock(&g_cusky_sp_mx);
    cusky_sp_note(r == 0 ? "GPU factorization wall s" : "GPU attempt wall s (not used)", omp_get_wtime() - t0);
    if (r != 0) { char buf[200]; snprintf(buf, sizeof buf, "fallback:%s", why); cusky_sp_note(buf, 1); }
    return r == 0 ? 0 : 2;
}
#endif
'''
f.write_text(s)

# ----------------------------------------------------------------------------------------------------------- solver.c
f = d / "solver.c"; v = f.read_text()
if "cuSKY structured" in v: sys.exit("apply_struct_hooks: solver.c already patched")
v = once(v, "solver.c", '#include "cusky_direct.h"\n',
         '#ifdef CUSKY_STRUCT\n#include "cusky_struct.h"     /* cuSKY structured: detection and order (gpu/cusky_struct.c) */\n'
         'void schol_set_gpu(SChol *S, int on); int schol_gpu_factored(const SChol *S); int schol_cpu_refactor(SChol *S);\n'
         'void cusky_sp_note(const char *what, double value);\n'
         '/* the adjacency cap: BRISK\'s 2e8, unless CUSKY_ADJCAP is set, or the structured path found a chain (then the memory-scaled cap) */\n'
         'static long cusky_adjcap_now(void) {\n'
         '    static long raised = -1, forced = -2;\n'
         '    if (forced == -2) { const char *e = getenv("CUSKY_ADJCAP"); forced = (e && *e) ? (atof(e) > 0 ? (long)atof(e) : 200000000L) : -1; }\n'
         '    if (forced > 0) return forced > 2000000000L ? 2000000000L : forced;\n'
         '    if (!cusky_struct_on() || !cusky_struct_info()->found) return 200000000L;\n'
         '    if (raised < 0) { raised = cusky_struct_adjcap(); if (raised > 2000000000L) raised = 2000000000L; }\n'
         '    return raised;\n}\n'
         '#define CUSKY_ADJCAP_VALUE cusky_adjcap_now()\n#else\n#define CUSKY_ADJCAP_VALUE 200000000L\n#endif\n')
v = once(v, "solver.c", "        if (adj_tot > 200000000L) {", "        if (adj_tot > CUSKY_ADJCAP_VALUE) {   /* cuSKY structured: BRISK's 2e8 unless switched (CUSKY_STRUCT / CUSKY_ADJCAP) */", where="replace")
v = once(v, "solver.c", "    for (int cc = 0; cc < ncl; cc++)\n        for (int q = cptr[cc]; q < cptr[cc + 1]; q++) ncl_of[fill[cidx[q]]++] = cc;\n    free(fill);\n",
         "#ifdef CUSKY_STRUCT\n"
         "    if (cusky_struct_on()) {   /* cuSKY structured: the structure of the Newton coupling (once per pattern) */\n"
         "        cusky_struct_detect(m, ncl, cptr, cidx, nptr, ncl_of, 1);\n"
         "    }\n#endif\n")
v = once(v, "solver.c", "    schol_set_peo(peo_prev);\n    if (SC && schol_peo_used()",
         "#ifdef CUSKY_STRUCT\n"
         "    if (cusky_struct_order_on() && cusky_struct_perm(m)) {   /* cuSKY structured: the structured order, if its flops are competitive */\n"
         "        const double t0s = omp_get_wtime();\n"
         "        if (SC) schol_set_flopcap(cusky_struct_order_factor() * schol_flops(SC));   /* (the analysis stops once past the threshold) */\n"
         "        /* (BRISK's analysis honors a forced order only in its AMD branch: with BRISK_AMD=1, the default, its own ordering\n"
         "         * runs first and ignores it; mode 2 takes the given order as it is) */\n"
         "        const int amd_prev = schol_set_amd(2);\n"
         "        schol_set_perm(cusky_struct_perm(m)); SChol *S2 = schol_analyze_adj(m, deg, nbr, cap); schol_set_perm(NULL);\n"
         "        schol_set_amd(amd_prev);\n"
         "        schol_set_flopcap(par->sparse_schur < 0 ? (double)m * m * m / 3.0 * spfrac / wide : 0);   /* (the cap as before) */\n"
         "        const double f1 = SC ? schol_flops(SC) : INFINITY, f2 = S2 ? schol_flops(S2) : INFINITY, fac = cusky_struct_order_factor();\n"
         "        const int take = S2 && f2 < fac * f1;   /* (strictly fewer flops by default: factor 1) */\n"
         "        int same = -1;   /* the two analyses' orders compared (x = P b with b_i = i) */\n"
         "        if (SC && S2) { double *bi = malloc(sizeof(double) * (size_t)m), *x1 = malloc(sizeof(double) * (size_t)m), *x2 = malloc(sizeof(double) * (size_t)m);\n"
         "            if (bi && x1 && x2) { for (int i = 0; i < m; i++) bi[i] = i; schol_perm_vec(SC, bi, x1); schol_perm_vec(S2, bi, x2); same = memcmp(x1, x2, sizeof(double) * (size_t)m) == 0; }\n"
         "            free(bi); free(x1); free(x2); }\n"
         "        printf(\"cuSKY structure: order %s: structured %.3g flops (%zu in L, %d supernodes), BRISK's %.3g flops (%zu in L, %d supernodes), factor %.2f, the same permutation %s, analysis %.2f s\\n\",\n"
         "               take ? \"structured\" : \"BRISK's\", f2, S2 ? schol_nnz(S2) : (size_t)0, S2 ? schol_nsuper(S2) : 0, f1, SC ? schol_nnz(SC) : (size_t)0, SC ? schol_nsuper(SC) : 0, fac,\n"
         "               same < 0 ? \"n/a\" : same ? \"yes\" : \"no\", omp_get_wtime() - t0s);\n"
         "        cusky_sp_note(take ? \"structured order taken\" : \"structured order not taken (flops)\", 1);\n"
         "        if (take) { if (SC) schol_free(SC); SC = S2; } else if (S2) schol_free(S2);\n"
         "    }\n#endif\n", where="before")
v = once(v, "solver.c", "static SChol *sparse_build(const Problem *P, const Params *par, int verbose) {\n    const int m = P->m;\n",
         "static SChol *sparse_build_cusky(const Problem *P, const Params *par, int verbose);\n"
         "static SChol *sparse_build(const Problem *P, const Params *par, int verbose) {   /* cuSKY structured: the GPU path for the Schur factor */\n"
         "    SChol *SC = sparse_build_cusky(P, par, verbose);\n"
         "#ifdef CUSKY_STRUCT\n    if (SC && cusky_struct_gpu_on()) schol_set_gpu(SC, 1);\n#endif\n"
         "    return SC;\n}\n"
         "static SChol *sparse_build_cusky(const Problem *P, const Params *par, int verbose) {\n    const int m = P->m;\n", where="replace")
v = once(v, "solver.c", "static double schur_solve_(Schur *S, const double *rhs, double *x, double tol_rel) {\n    const int m = S->m;\n",
         "#ifdef CUSKY_STRUCT\n"
         "/* cuSKY structured: a solve on a GPU factor that ended above 10 x its target is repeated on a CPU factor (the better kept) */\n"
         "static int g_ck_better = 0, g_ck_same = 0, g_ck_off = -1;\n"
         "static double cusky_gpu_recheck(Schur *S, const double *rhs, double *x, double tol_rel, double rel_gpu) {\n"
         "    if (g_ck_off < 0) { const char *e = getenv(\"CUSKY_SPGPU_RECHECK\"); g_ck_off = e && atoi(e) == 0; }\n"
         "    if (g_ck_off) return -1;\n"
         "    const int m = S->m;\n"
         "    double *xg = malloc(sizeof(double) * (size_t)m); if (!xg) return -1;\n"
         "    memcpy(xg, x, sizeof(double) * (size_t)m);\n"
         "    if (schol_cpu_refactor(S->SC) != 0) { free(xg); cusky_sp_note(\"re-checks: CPU refactorization failed\", 1); return -1; }\n"
         "    double rel = schur_solve_(S, rhs, x, tol_rel);\n"
         "    cusky_sp_note(\"re-checks of a solve on a CPU factor\", 1);\n"
         "    if (rel < 0.1 * rel_gpu) { g_ck_better++; cusky_sp_note(\"re-checks: CPU factor 10x better\", 1); if (g_ck_better >= 2) { schol_set_gpu(S->SC, 0); cusky_sp_note(\"GPU factorization switched off by the re-checks\", 1); } }\n"
         "    else { g_ck_same++; if (!(rel < rel_gpu)) { memcpy(x, xg, sizeof(double) * (size_t)m); rel = rel_gpu; } if (g_ck_same >= 2) g_ck_off = 1; }\n"
         "    free(xg);\n"
         "    return rel;\n"
         "}\n#endif\n", where="before")
v = once(v, "solver.c", "    if (S->is_float && (used > g_fl_maxpcg || best > tol || rel > fmax(1e-9, 10 * tol_rel))) S->want_double = 1;\n    return rel;\n}",
         "    if (S->is_float && (used > g_fl_maxpcg || best > tol || rel > fmax(1e-9, 10 * tol_rel))) S->want_double = 1;\n"
         "#ifdef CUSKY_STRUCT\n"
         "    if (S->SC && schol_gpu_factored(S->SC) && !(rel * nb <= 10.0 * fmax(tol, floor_r))) { const double r2 = cusky_gpu_recheck(S, rhs, x, tol_rel, rel); if (r2 >= 0) rel = r2; }\n"
         "#endif\n"
         "    return rel;\n}", where="replace")
v = once(v, "solver.c", "static double *g_pm = NULL;",
         "double *schol_assembly_values(SChol *S);\nconst double *schol_read_values(SChol *S);\n", where="before")
for access in ("g_pm = schol_values(S->SC)", "double *pm = schol_values(g_schol)"):
    v = once(v, "solver.c", access, access.replace("schol_values", "schol_assembly_values"), where="replace")
v = once(v, "solver.c", "static void schur_asm_end(Schur *S) {\n", "    g_pm = NULL;\n")
v = v.replace("const double *mv = schol_values(Sc->SC)", "const double *mv = schol_read_values(Sc->SC)")
v = once(v, "solver.c", '#include "cusky_struct.h"', '#include "cusky_stage_asm.h"\n', where="before")
v = once(v, "solver.c", "    void *gpu;                /* cuSKY:",
         "#ifdef CUSKY_STRUCT\n    CuskyStageAsm *stage_asm; int stage_tried; const double **stage_state;\n#endif\n", where="before")
v = once(v, "solver.c", "static void schur_pos_free(Schur *S) {\n",
         "#ifdef CUSKY_STRUCT\n    cusky_stage_destroy(S->stage_asm); S->stage_asm = NULL; free(S->stage_state); S->stage_state = NULL;\n#endif\n")
stage_glue = r"""
/* The local SDP contributions occupy disjoint global-column work groups.
 * All untouched cones still use their original assembly code and scaling. */
static int stage_asm_try(const Problem *P, BS *S, double **Zv, int nt, Schur *Sc, double *Ma) {
    if (!Sc->SC || Sc->Masm || g_schol != Sc->SC) return 0;
    if (!Sc->stage_tried) {
        Sc->stage_tried = 1;
        const char *enabled = getenv("CUSKY_STAGE_ASM");
        const char *assembly = getenv("CUSKY_GPUASM");
        const CuskyStructInfo *info = cusky_struct_info();
        if (!enabled || !atoi(enabled) || !assembly || !atoi(assembly) || !cusky_struct_on() ||
            !cusky_gpu_enabled() || !info->found || info->m != Sc->m) return 0;
        Sc->stage_state = calloc((size_t)2 * P->nblk, sizeof(*Sc->stage_state));
        if (Sc->stage_state) Sc->stage_asm = cusky_stage_create(P, Sc->SC, Sc->bpos);
    }
    if (!Sc->stage_asm) return 0;
    const double **x = Sc->stage_state, **zi = x + P->nblk;
    for (int k = 0; k < P->nblk; ++k) {
        BS tmp;
        BS *v = nt_view(&S[k], &tmp, Zv ? Zv[k] != NULL : nt);
        x[k] = v->X; zi[k] = v->Zi;
    }
    if (!cusky_stage_run(Sc->stage_asm, x, zi, schol_assembly_values(Sc->SC))) {
        cusky_stage_destroy(Sc->stage_asm); Sc->stage_asm = NULL;
        schol_zero(Sc->SC);
        return 0;
    }
    for (int k = 0; k < P->nblk; ++k) {
        if (cusky_stage_covers(Sc->stage_asm, k)) continue;
        const Block *b = &P->blk[k];
        BS tmp;
        BS *v = nt_view(&S[k], &tmp, Zv ? Zv[k] != NULL : nt);
        if (b->type == BLK_LP) schur_lp(b, &S[k], Sc->m, Ma);
        else if (b->type == BLK_SOC) schur_soc(b, &S[k], Sc->m, Ma);
        else schur_sdp(b, v, Sc->m, Ma);
    }
    return 1;
}
"""
stage_entry = "static int gpuasm_try(const Problem *P, BS *S, double **Zv, int ntflag, int m, double *Ma, Schur *Sc, const char *why, int need_host) {\n"
v = once(v, "solver.c", stage_entry, "#ifdef CUSKY_STRUCT\n" + stage_glue + "#endif\n", where="before")
v = once(v, "solver.c", stage_entry, "#ifdef CUSKY_STRUCT\n    if (stage_asm_try(P, S, Zv, ntflag, Sc, Ma)) return 1;\n#endif\n")
# Prefix sums give each row a disjoint range in the bordered factor's sparse map.
# Keep the original within-row ordering and omission of missing offsets.
map_start = "    size_t w = 0;\n    for (int i = 0; i < m; i++) {\n        for (long q = aptr[i]; q <= aptr[i + 1]; q++) {"
map_end = "    F->nkm = w;\n"
i = v.index(map_start, v.index("static int free_ks_setup("))
j = v.index(map_end, i)
serial_map = v[i:j]
parallel_map = r"""
#ifdef CUSKY_STRUCT
    const double tmap = wtime();
    size_t *start = Sc->stage_asm && nthreads() > 1 ? calloc((size_t)m + 1, sizeof(*start)) : NULL;
    if (start) {
        #pragma omp parallel for schedule(static)
        for (int i = 0; i < m; ++i) {
            size_t count = 1;
            for (long q = aptr[i]; q < aptr[i+1]; ++q) count += adj[q] < i;
            start[i+1] = count;
        }
        for (int i = 0; i < m; ++i) start[i+1] += start[i];
        size_t missing = 0;
        #pragma omp parallel for schedule(dynamic, 64) reduction(+:missing)
        for (int i = 0; i < m; ++i) {
            size_t pos = start[i];
            for (long q = aptr[i]; q <= aptr[i+1]; ++q) {
                const int col = q == aptr[i+1] ? i : adj[q];
                if (col > i) continue;
                const size_t src = schol_offset(Sc->SC, i, col), dst = schol_offset(F->KS, i, col);
                F->km_sc[pos] = src; F->km_k[pos] = dst;
                F->km_r[pos] = i; F->km_c[pos] = col; ++pos;
                missing += src == SIZE_MAX || dst == SIZE_MAX;
            }
        }
        w = start[m];
        free(start);
        if (missing) {
            size_t kept = 0;
            for (size_t q = 0; q < w; ++q) {
                if (F->km_sc[q] == SIZE_MAX || F->km_k[q] == SIZE_MAX) continue;
                F->km_sc[kept] = F->km_sc[q]; F->km_k[kept] = F->km_k[q];
                F->km_r[kept] = F->km_r[q]; F->km_c[kept] = F->km_c[q]; ++kept;
            }
            w = kept;
        }
        if (getenv("CUSKY_VERBOSE"))
            printf("cuSKY bordered map: %zu entries, %.3f s\n", w, wtime()-tmap);
    } else
#endif
"""
v = once(v, "solver.c", serial_map, "    size_t w = 0;\n" + parallel_map +
         serial_map[len("    size_t w = 0;\n"):], where="replace")
# Each recorded (row,column) has exactly one destination. Sums into shared
# coordinates of Af remain in their original order.
copy_map = "        for (size_t q = 0; q < F->nkm; q++) kv[F->km_k[q]] = mv[F->km_sc[q]] * d[F->km_r[q]] * d[F->km_c[q]];"
if v.count(copy_map) != 2: sys.exit("solver.c: unexpected bordered map consumers")
v = v.replace(copy_map, "#if defined(CUSKY_STRUCT) && defined(_OPENMP)\n"
              "        #pragma omp parallel for schedule(static) if (Sc->stage_asm && F->nkm >= 1000000)\n"
              "#endif\n" + copy_map)
f.write_text(v)
print("apply_struct_hooks: sparsechol.c, solver.c patched")
