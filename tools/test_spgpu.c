/* Unit tests of the structured Direct IPM's GPU numeric factorization (gpu/cusky_spchol.cu through sparsechol.c's hook,
 * tools/apply_struct_hooks.py), 2026-11-23. Each case builds a symmetric matrix with BRISK's own sparse Cholesky
 * (schol_analyze_adj: its ordering, supernodes and tree), factors it on the GPU and on the CPU, and compares:
 *   * the solves x = M^-1 b with each factor: the GPU's and the CPU's solution, and each one's residual |b - M x|_inf /
 *     (|M||x|_inf + |b|_inf) against M (schol_mv_abs);
 *   * log det from each factor (schol_logdet reads the factor's diagonal), the number of tiny pivots (schol_ntiny);
 *   * the return codes (a matrix that is not positive definite without the tiny-pivot rule: the GPU reports it and the
 *     CPU decides; the hook returns the CPU's verdict).
 * Cases: a block chain with a border (the trajectory structure), a random sparse pattern, a rank-deficient matrix with
 * BRISK's tiny-pivot rule (dropped directions), a shifted factorization, an indefinite matrix, the solve with 3
 * right-hand sides, and the CUDA-graph solve repeated (same bits).
 * build (in a build dir of build.sh, after the cusky variant): see bench/structured_direct_ipm/build_test_spgpu.sh
 * usage: CUSKY_SPGPU_MINFLOPS=0 test_spgpu   (exit status 0: all passed) */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "brisk.h"

void schol_set_gpu(SChol *S, int on);
int schol_gpu_factored(const SChol *S);

static int nfail = 0;
static void ok(int c, const char *msg, double v) { printf("%s %s (%.3g)\n", c ? "PASS" : "FAIL", msg, v); if (!c) nfail++; }

static unsigned long long g_rs = 88172645463325252ULL;
static double rnd(void) { g_rs ^= g_rs << 13; g_rs ^= g_rs >> 7; g_rs ^= g_rs << 17; return (double)(g_rs >> 11) / 9007199254740992.0 - 0.5; }

typedef struct { int m; int *deg; int **nbr; int *ei, *ej; double *ev; long ne, cap; } Pat;
static void pat_init(Pat *P, int m) { P->m = m; P->deg = calloc(m, sizeof(int)); P->nbr = calloc(m, sizeof(int *)); P->ne = 0; P->cap = 1024; P->ei = malloc(sizeof(int) * P->cap); P->ej = malloc(sizeof(int) * P->cap); P->ev = malloc(sizeof(double) * P->cap); }
static void pat_add(Pat *P, int i, int j, double v) {   /* (i, j) with i > j, v; duplicates allowed (summed) */
    if (P->ne == P->cap) { P->cap *= 2; P->ei = realloc(P->ei, sizeof(int) * P->cap); P->ej = realloc(P->ej, sizeof(int) * P->cap); P->ev = realloc(P->ev, sizeof(double) * P->cap); }
    P->ei[P->ne] = i; P->ej[P->ne] = j; P->ev[P->ne] = v; P->ne++;
}
static void pat_build(Pat *P) {   /* adjacency lists without duplicates */
    int *cnt = calloc(P->m, sizeof(int));
    for (long e = 0; e < P->ne; e++) { cnt[P->ei[e]]++; cnt[P->ej[e]]++; }
    for (int i = 0; i < P->m; i++) { P->nbr[i] = malloc(sizeof(int) * (cnt[i] + 1)); P->deg[i] = 0; }
    int *mark = malloc(sizeof(int) * P->m); for (int i = 0; i < P->m; i++) mark[i] = -1;
    /* per node: collect, dedupe with a stamp */
    int **tmp = malloc(sizeof(int *) * P->m); int *tc = calloc(P->m, sizeof(int));
    for (int i = 0; i < P->m; i++) tmp[i] = malloc(sizeof(int) * (cnt[i] + 1));
    for (long e = 0; e < P->ne; e++) { int a = P->ei[e], b = P->ej[e]; tmp[a][tc[a]++] = b; tmp[b][tc[b]++] = a; }
    for (int i = 0; i < P->m; i++) { for (int q = 0; q < tc[i]; q++) { int j = tmp[i][q]; if (mark[j] != i) { mark[j] = i; P->nbr[i][P->deg[i]++] = j; } } free(tmp[i]); }
    free(tmp); free(tc); free(mark); free(cnt);
}
static void pat_free(Pat *P) { for (int i = 0; i < P->m; i++) free(P->nbr[i]); free(P->nbr); free(P->deg); free(P->ei); free(P->ej); free(P->ev); }

/* fill S with the off-diagonal entries and the diagonal d (d[i] = rowsum |.| + add[i]) */
static void fill(SChol *S, Pat *P, const double *diag) {
    schol_zero(S);
    for (long e = 0; e < P->ne; e++) schol_add(S, (size_t)P->ei[e], (size_t)P->ej[e], P->ev[e]);
    for (int i = 0; i < P->m; i++) schol_add(S, (size_t)i, (size_t)i, diag[i]);
}

static double resid(SChol *S, const double *b, const double *x, int m) {
    double *y = malloc(sizeof(double) * m), *ya = malloc(sizeof(double) * m), rn = 0, an = 0, bn = 0;
    schol_mv_abs(S, x, y, ya);
    for (int i = 0; i < m; i++) { rn = fmax(rn, fabs(b[i] - y[i])); an = fmax(an, ya[i]); bn = fmax(bn, fabs(b[i])); }
    free(y); free(ya);
    return rn / (an + bn);
}

/* factor on the GPU and on the CPU, solve, compare. expect_fail: the CPU must fail (not positive definite) */
static void compare(const char *name, Pat *P, const double *diag, double shift, double tinypiv, int expect_fail, double tol_rel) {
    const int m = P->m;
    SChol *S = schol_analyze_adj(m, P->deg, P->nbr, (size_t)4e8);
    if (!S) { ok(0, name, 0); return; }
    printf("--- %s: m %d, %zu entries in L, %d supernodes, %.3g flops\n", name, m, schol_nnz(S), schol_nsuper(S), schol_flops(S));
    double *b = malloc(sizeof(double) * m), *xg = malloc(sizeof(double) * m), *xc = malloc(sizeof(double) * m), *w = malloc(sizeof(double) * m);
    for (int i = 0; i < m; i++) b[i] = 1.0 + rnd();
    /* GPU */
    fill(S, P, diag); schol_set_gpu(S, 1); schol_set_tinypiv(S, tinypiv);
    const int rg = schol_factor(S, shift);
    const int used = schol_gpu_factored(S), ntg = schol_ntiny(S);
    const double ldg = rg == 0 ? schol_logdet(S) : NAN;
    memcpy(xg, b, sizeof(double) * m); if (rg == 0) schol_solve(S, xg, w);
    /* CPU */
    fill(S, P, diag); schol_set_gpu(S, 0); schol_set_tinypiv(S, tinypiv);
    const int rc = schol_factor(S, shift);
    const int ntc = schol_ntiny(S);
    const double ldc = rc == 0 ? schol_logdet(S) : NAN;
    memcpy(xc, b, sizeof(double) * m); if (rc == 0) schol_solve(S, xc, w);
    char msg[256];
    if (expect_fail) {
        snprintf(msg, sizeof msg, "%s: not positive definite: GPU rc %d, CPU rc %d (the hook gives the CPU's verdict)", name, rg, rc);
        ok(rg != 0 && rc != 0, msg, 0);
    } else {
        snprintf(msg, sizeof msg, "%s: factored on the GPU (rc %d, GPU used %d)", name, rg, used); ok(rg == 0 && used, msg, rg);
        double dx = 0, nx = 0; for (int i = 0; i < m; i++) { dx = fmax(dx, fabs(xg[i] - xc[i])); nx = fmax(nx, fabs(xc[i])); }
        /* the residuals against M (for a shifted or tiny-pivot factor the solve is of a nearby matrix) */
        fill(S, P, diag);
        const double eg = resid(S, b, xg, m), ec = resid(S, b, xc, m);
        snprintf(msg, sizeof msg, "%s: GPU and CPU solutions agree (|xg - xc| / |xc|)", name); ok(dx / nx <= tol_rel, msg, dx / nx);
        snprintf(msg, sizeof msg, "%s: residual of the GPU solve %.2e within 10x of the CPU's %.2e (+1e-15)", name, eg, ec); ok(eg <= 10 * ec + 1e-15, msg, eg);
        snprintf(msg, sizeof msg, "%s: log det GPU %.12g CPU %.12g", name, ldg, ldc); ok(fabs(ldg - ldc) <= 1e-9 * fmax(1, fabs(ldc)), msg, fabs(ldg - ldc));
        snprintf(msg, sizeof msg, "%s: tiny pivots GPU %d CPU %d", name, ntg, ntc); ok(ntg == ntc, msg, ntg - ntc);
    }
    schol_free(S); free(b); free(xg); free(xc); free(w);
}

#ifdef CUSKY_TEST_STAGE
int test_stage_asm(void);
int test_stage_pattern_cache(void);
#endif

int main(void) {
#ifdef CUSKY_TEST_STAGE
    ok(!test_stage_pattern_cache(), "same-size graphs with different stage couplings", 0);
    ok(!test_stage_asm(), "local Schur assembly vs independent dense contraction and repeat", 0);
#endif
    /* 1. a block chain with a border: nb blocks of bs, consecutive blocks coupled through r shared nodes, a border of 2
     *    nodes coupled to every block */
    {
        const int nb = 40, bs = 70, r = 12, nbor = 2, m = nb * bs + nbor;
        Pat P; pat_init(&P, m);
        for (int k = 0; k < nb; k++)
            for (int a = 0; a < bs; a++) for (int c = 0; c < a; c++) if (rnd() < 0.15) pat_add(&P, k * bs + a, k * bs + c, rnd());
        for (int k = 0; k + 1 < nb; k++)
            for (int a = 0; a < r; a++) for (int c = 0; c < bs; c++) if (rnd() < 0.3) pat_add(&P, (k + 1) * bs + a, k * bs + c, rnd());
        for (int q = 0; q < nbor; q++) for (int i = 0; i < nb * bs; i += 7) pat_add(&P, nb * bs + q, i, 0.1 * rnd());
        pat_build(&P);
        double *d = calloc(m, sizeof(double));
        for (long e = 0; e < P.ne; e++) { d[P.ei[e]] += fabs(P.ev[e]); d[P.ej[e]] += fabs(P.ev[e]); }
        for (int i = 0; i < m; i++) d[i] = d[i] + 1e-3 + 0.5 * (rnd() + 0.5);
        compare("chain with border", &P, d, 0.0, 0.0, 0, 1e-10);
        compare("chain with border, shift 1e-8", &P, d, 1e-8, 0.0, 0, 1e-10);
        /* indefinite: one diagonal made very negative */
        double *dn = malloc(sizeof(double) * m); memcpy(dn, d, sizeof(double) * m); dn[m / 2] = -100.0;
        compare("chain, indefinite", &P, dn, 0.0, 0.0, 1, 0);
        free(dn); free(d); pat_free(&P);
    }
    /* 2. random sparse, degree ~ 12 */
    {
        const int m = 6000;
        Pat P; pat_init(&P, m);
        for (int i = 1; i < m; i++) for (int t = 0; t < 6; t++) { int j = (int)((rnd() + 0.5) * i); if (j >= i) j = i - 1; pat_add(&P, i, j, rnd()); }
        pat_build(&P);
        double *d = calloc(m, sizeof(double));
        for (long e = 0; e < P.ne; e++) { d[P.ei[e]] += fabs(P.ev[e]); d[P.ej[e]] += fabs(P.ev[e]); }
        for (int i = 0; i < m; i++) d[i] += 1e-2;
        compare("random sparse", &P, d, 0.0, 0.0, 0, 1e-9);
        free(d); pat_free(&P);
    }
    /* 3. rank deficient: M = G G' with G having two equal columns pairs: exact zero pivots -> the tiny-pivot rule */
    {
        const int nb = 30, bs = 40, m = nb * bs;
        Pat P; pat_init(&P, m);
        /* a block tridiagonal Laplacian-like matrix: L = D - A with D the row sums: singular (the constant vector per
         * connected component); diag = row sums exactly (dyadic values so that the zero pivot is exact) */
        for (int i = 1; i < m; i++) { pat_add(&P, i, i - 1, -0.5); if (i >= bs && (i % 3 == 0)) pat_add(&P, i, i - bs, -0.25); }
        pat_build(&P);
        double *d = calloc(m, sizeof(double));
        for (long e = 0; e < P.ne; e++) { d[P.ei[e]] += fabs(P.ev[e]); d[P.ej[e]] += fabs(P.ev[e]); }
        compare("singular (graph Laplacian), tiny-pivot rule", &P, d, 0.0, 1e-14, 0, 1e-6);
        free(d); pat_free(&P);
    }
    /* 4. several right-hand sides and the repeated graph solve */
    {
        const int m = 3000;
        Pat P; pat_init(&P, m);
        for (int i = 1; i < m; i++) for (int t = 0; t < 8; t++) { int j = i - 1 - (int)((rnd() + 0.5) * 40); if (j < 0) j = 0; if (j < i) pat_add(&P, i, j, rnd()); }
        pat_build(&P);
        double *d = calloc(m, sizeof(double));
        for (long e = 0; e < P.ne; e++) { d[P.ei[e]] += fabs(P.ev[e]); d[P.ej[e]] += fabs(P.ev[e]); }
        for (int i = 0; i < m; i++) d[i] += 0.1;
        SChol *S = schol_analyze_adj(m, P.deg, P.nbr, (size_t)4e8);
        fill(S, &P, d); schol_set_gpu(S, 1);
        int r = schol_factor(S, 0.0);
        ok(r == 0 && schol_gpu_factored(S), "multi: factored on the GPU", r);
        const int k = 3;
        double *B = malloc(sizeof(double) * m * k), *X1 = malloc(sizeof(double) * m * k), *wk = malloc(sizeof(double) * m * k);
        for (int i = 0; i < m * k; i++) B[i] = rnd();
        memcpy(X1, B, sizeof(double) * m * k);
        schol_solve_many(S, X1, k, wk);           /* (k <= 8: the solve_many path is used by BRISK for k > 8; called here directly) */
        double worst = 0;
        for (int c = 0; c < k; c++) {
            double *x = malloc(sizeof(double) * m); memcpy(x, B + (size_t)c * m, sizeof(double) * m); schol_solve(S, x, wk);
            for (int i = 0; i < m; i++) worst = fmax(worst, fabs(x[i] - X1[(size_t)c * m + i]) / (1e-300 + fabs(x[i])));
            free(x);
        }
        ok(worst <= 1e-12, "multi: 3 columns at once = one at a time (relative)", worst);
        double *xa = malloc(sizeof(double) * m), *xb = malloc(sizeof(double) * m);
        memcpy(xa, B, sizeof(double) * m); schol_solve(S, xa, wk);
        memcpy(xb, B, sizeof(double) * m); schol_solve(S, xb, wk);
        ok(memcmp(xa, xb, sizeof(double) * m) == 0, "graph solve repeated: the same bits", 0);
        /* the product with M on the device (CUSKY_SPGPU_MV): against an independent reference from the entries */
        {
            double *x = malloc(sizeof(double) * m), *y = malloc(sizeof(double) * m), *ya = malloc(sizeof(double) * m);
            long double *yr = calloc(m, sizeof(long double)), *yar = calloc(m, sizeof(long double));
            for (int i = 0; i < m; i++) x[i] = rnd();
            double *Md = calloc((size_t)m * m, sizeof(double));      /* the matrix itself (repeated entries summed), dense */
            for (long e = 0; e < P.ne; e++) { Md[(size_t)P.ei[e] * m + P.ej[e]] += P.ev[e]; }
            for (int a = 0; a < m; a++) for (int b = 0; b < a; b++) { const double v = Md[(size_t)a * m + b]; if (v != 0) {
                yr[a] += (long double)v * x[b]; yr[b] += (long double)v * x[a]; yar[a] += fabsl((long double)v * x[b]); yar[b] += fabsl((long double)v * x[a]); } }
            for (int i = 0; i < m; i++) { yr[i] += (long double)d[i] * x[i]; yar[i] += fabsl((long double)d[i] * x[i]); }
            free(Md);
            schol_mv_abs(S, x, y, ya);
            double e1 = 0, e2 = 0, sc = 0;
            for (int i = 0; i < m; i++) { e1 = fmax(e1, fabs((double)(y[i] - yr[i]))); e2 = fmax(e2, fabs((double)(ya[i] - yar[i]))); sc = fmax(sc, (double)yar[i]); }
            ok(e1 <= 1e-14 * sc && e2 <= 1e-14 * sc, "product M x and |M||x| (GPU) = the reference from the entries (relative to max |M||x|)", fmax(e1, e2) / sc);
            /* changed values: the device copy is stale, the CPU computes */
            schol_add(S, P.ei[0], P.ej[0], 1.0); P.ev[0] += 1.0;
            for (int i = 0; i < m; i++) yr[i] = 0;
            for (long e = 0; e < P.ne; e++) { const int a = P.ei[e], b = P.ej[e]; yr[a] += (long double)P.ev[e] * x[b]; yr[b] += (long double)P.ev[e] * x[a]; }
            for (int i = 0; i < m; i++) yr[i] += (long double)d[i] * x[i];
            schol_mv(S, x, y);
            e1 = 0; for (int i = 0; i < m; i++) e1 = fmax(e1, fabs((double)(y[i] - yr[i])));
            ok(e1 <= 1e-14 * sc, "changed values: the product follows them (the stale device copy not used)", e1 / sc);
            /* A caller may retain the raw values across a factor and two products. */
            double *values = schol_values(S);
            size_t offset = schol_offset(S, P.ei[0], P.ej[0]);
            int rc = schol_factor(S, 0);
            ok(rc == 0, "refactor after unrestricted access", rc);
            schol_mv(S, x, y);
            values[offset] += 0.5;
            yr[P.ei[0]] += 0.5L * x[P.ej[0]];
            yr[P.ej[0]] += 0.5L * x[P.ei[0]];
            schol_mv(S, x, y);
            e1 = 0;
            for (int i = 0; i < m; ++i) e1 = fmax(e1, fabs((double)(y[i] - yr[i])));
            ok(e1 <= 1e-14 * sc, "retained pointer updates reach the next product", e1 / sc);
            free(x); free(y); free(ya); free(yr); free(yar);
        }
        schol_free(S); free(B); free(X1); free(wk); free(xa); free(xb); free(d); pat_free(&P);
    }
    printf("test_spgpu: %d failure(s)\n", nfail);
    return nfail != 0;
}
