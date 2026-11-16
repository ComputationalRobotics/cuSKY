/* cuSKY backend tests (stage 1/2).
 *   test_backend unit                 small-m checks of every entry point against LAPACK/BLAS on the host
 *   test_backend dry <m> [out.json]   the largest-memory path at order m (theta123: 90020): allocation, upload of a
 *                                     host M, mirror, FP64 Cholesky, solve, residual with the unshifted M, PCG
 *                                     refinement, a retry at a shift, the FP32 factor; peak device memory
 * The matrices are Gaussian-kernel Gram matrices plus a small ridge (SPD, ill-conditioned: 1/ridge), generated in
 * closed form on the host threads, stored as BRISK stores M: lower triangle, column-major, leading dimension m. */
#include "cusky_gpu.h"
#include <cuda_runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <omp.h>

extern "C" {
void dpotrf_(const char *, const int *, double *, const int *, int *);
void dsymv_(const char *, const int *, const double *, const double *, const int *, const double *, const int *, const double *, double *, const int *);
void dtrsv_(const char *, const char *, const char *, const int *, const double *, const int *, double *, const int *);
void openblas_set_num_threads(int);
}
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
static unsigned long long hsh(unsigned long long x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33; return x; }
static double urand(unsigned long long i) { return (hsh(i * 0x9E3779B97F4A7C15ULL + 12345) >> 11) * (1.0 / 9007199254740992.0); }

/* M_ij = s_i s_j exp(-|p_i - p_j|^2 / h) (+ ridge on the diagonal), points p_i in [0,1]^3; s_i in [0.5, 2]
 * makes the diagonal nonuniform so that the equilibration matters */
static void gen_M(double *M, int m, double h, double ridge) {
    double *p = (double *)malloc(sizeof(double) * 3 * m), *s = (double *)malloc(sizeof(double) * m);
    for (int i = 0; i < m; i++) { p[3 * i] = urand(3ULL * i); p[3 * i + 1] = urand(3ULL * i + 1); p[3 * i + 2] = urand(3ULL * i + 2); s[i] = 0.5 + 1.5 * urand(7ULL * m + i); }
    #pragma omp parallel for schedule(dynamic, 64)
    for (int j = 0; j < m; j++) {
        double *col = M + (size_t)j * m;
        for (int i = j; i < m; i++) {
            const double dx = p[3 * i] - p[3 * j], dy = p[3 * i + 1] - p[3 * j + 1], dz = p[3 * i + 2] - p[3 * j + 2];
            col[i] = s[i] * s[j] * exp(-(dx * dx + dy * dy + dz * dz) / h);
        }
        col[j] += ridge * s[j] * s[j];
    }
    free(p); free(s);
}
static double nrm2(const double *x, int n) { double s = 0; for (int i = 0; i < n; i++) s += x[i] * x[i]; return sqrt(s); }
static double maxrel(const double *a, const double *b, long n) { double d = 0, s = 0; for (long i = 0; i < n; i++) { d = fmax(d, fabs(a[i] - b[i])); s = fmax(s, fabs(b[i])); } return d / (s > 0 ? s : 1); }

/* BRISK's refinement (schur_solve_): x = P rhs; PCG on M with the factor as preconditioner, at most maxit steps,
 * stop at |r| <= tol |rhs|; the best iterate is kept; returns the final true relative residual */
static double pcg_refine(CuskyDense *G, int m, const double *rhs, double *x, double tol, int maxit, int *used) {
    double *r = (double *)malloc(sizeof(double) * m), *z = (double *)malloc(sizeof(double) * m), *p = (double *)malloc(sizeof(double) * m),
           *q = (double *)malloc(sizeof(double) * m), *xb = (double *)malloc(sizeof(double) * m);
    const double nb = nrm2(rhs, m);
    cusky_dense_prec(G, 1, rhs, x);
    memcpy(r, rhs, sizeof(double) * m);
    cusky_dense_mv(G, 1, -1.0, x, 1.0, r);
    double nr = nrm2(r, m), best = nr;
    memcpy(xb, x, sizeof(double) * m);
    *used = 0;
    if (nr > tol * nb) {
        cusky_dense_prec(G, 1, r, z);
        memcpy(p, z, sizeof(double) * m);
        double rz = 0; for (int i = 0; i < m; i++) rz += r[i] * z[i];
        for (int k = 0; k < maxit; k++) {
            cusky_dense_mv(G, 1, 1.0, p, 0.0, q);
            double pq = 0; for (int i = 0; i < m; i++) pq += p[i] * q[i];
            if (!(pq > 0)) break;
            const double a = rz / pq;
            for (int i = 0; i < m; i++) { x[i] += a * p[i]; r[i] -= a * q[i]; }
            (*used)++;
            nr = nrm2(r, m);
            if (nr < best) { best = nr; memcpy(xb, x, sizeof(double) * m); }
            if (nr <= tol * nb) break;
            cusky_dense_prec(G, 1, r, z);
            double rz2 = 0; for (int i = 0; i < m; i++) rz2 += r[i] * z[i];
            const double b = rz2 / rz; rz = rz2;
            for (int i = 0; i < m; i++) p[i] = z[i] + b * p[i];
        }
    }
    memcpy(x, xb, sizeof(double) * m);
    memcpy(r, rhs, sizeof(double) * m);
    cusky_dense_mv(G, 1, -1.0, x, 1.0, r);
    const double rel = nrm2(r, m) / nb;
    free(r); free(z); free(p); free(q); free(xb);
    return rel;
}

/* the same refinement on the host with LAPACK: the reference for ill-conditioned matrices, whose attainable residual
 * is the rounding floor ~ u |M| |x| rather than a fixed tolerance */
extern "C" void dpotrs_(const char *, const int *, const int *, const double *, const int *, double *, const int *, int *);
static double host_refine(const double *M, const double *L, const double *D, int m, const double *rhs, double *x, double tol, int maxit, int *used) {
    const int one = 1; int info = 0;
    double *r = (double *)malloc(sizeof(double) * m), *z = (double *)malloc(sizeof(double) * m), *p = (double *)malloc(sizeof(double) * m),
           *q = (double *)malloc(sizeof(double) * m), *xb = (double *)malloc(sizeof(double) * m);
    auto prec = [&](const double *v, double *o) { for (int i = 0; i < m; i++) o[i] = v[i] * D[i]; dpotrs_("L", &m, &one, L, &m, o, &m, &info); for (int i = 0; i < m; i++) o[i] *= D[i]; };
    auto mv = [&](double a, const double *v, double b, double *o) { dsymv_("L", &m, &a, M, &m, v, &one, &b, o, &one); };
    const double nb = nrm2(rhs, m);
    prec(rhs, x);
    memcpy(r, rhs, sizeof(double) * m); mv(-1.0, x, 1.0, r);
    double nr = nrm2(r, m), best = nr; memcpy(xb, x, sizeof(double) * m); *used = 0;
    if (nr > tol * nb) {
        prec(r, z); memcpy(p, z, sizeof(double) * m);
        double rz = 0; for (int i = 0; i < m; i++) rz += r[i] * z[i];
        for (int k = 0; k < maxit; k++) {
            mv(1.0, p, 0.0, q);
            double pq = 0; for (int i = 0; i < m; i++) pq += p[i] * q[i];
            if (!(pq > 0)) break;
            const double a = rz / pq;
            for (int i = 0; i < m; i++) { x[i] += a * p[i]; r[i] -= a * q[i]; }
            (*used)++; nr = nrm2(r, m);
            if (nr < best) { best = nr; memcpy(xb, x, sizeof(double) * m); }
            if (nr <= tol * nb) break;
            prec(r, z);
            double rz2 = 0; for (int i = 0; i < m; i++) rz2 += r[i] * z[i];
            const double b = rz2 / rz; rz = rz2;
            for (int i = 0; i < m; i++) p[i] = z[i] + b * p[i];
        }
    }
    memcpy(x, xb, sizeof(double) * m); memcpy(r, rhs, sizeof(double) * m); mv(-1.0, x, 1.0, r);
    const double rel = nrm2(r, m) / nb;
    free(r); free(z); free(p); free(q); free(xb);
    return rel;
}
static int g_fail = 0;
#define CHECK(cond, ...) do { if (cond) printf("  ok   "); else { printf("  FAIL "); g_fail++; } printf(__VA_ARGS__); printf("\n"); } while (0)

static void unit(int m) {
    printf("== unit tests, m = %d\n", m);
    const int one = 1;
    double *M = (double *)malloc(sizeof(double) * (size_t)m * m);
    memset(M, 0, sizeof(double) * (size_t)m * m);
    gen_M(M, m, 0.02, 1e-6);
    double *D = (double *)malloc(sizeof(double) * m), *Md = (double *)malloc(sizeof(double) * m);
    for (int i = 0; i < m; i++) { Md[i] = M[i + (size_t)i * m]; D[i] = 1.0 / sqrt(Md[i]); }
    /* host reference factor of D M D */
    double *L = (double *)malloc(sizeof(double) * (size_t)m * m);
    for (int j = 0; j < m; j++) for (int i = j; i < m; i++) L[i + (size_t)j * m] = (i == j) ? Md[j] * D[j] * D[j] : M[i + (size_t)j * m] * D[i] * D[j];
    int info = 0;
    dpotrf_("L", &m, L, &m, &info);
    double pref = 1.0; for (int i = 0; i < m; i++) { double v = L[i + (size_t)i * m]; if (v * v < pref) pref = v * v; }
    CuskyDense *G = cusky_dense_create(m);
    CHECK(G != NULL, "create");
    if (!G) return;
    cusky_dense_upload(G, M);
    double pmin = -1;
    int ig = cusky_dense_factor_d(G, D, 0.0, &pmin);
    CHECK(ig == 0 && info == 0, "FP64 Cholesky: device info %d, LAPACK info %d", ig, info);
    CHECK(fabs(pmin - pref) <= 1e-8 * pref, "smallest squared pivot: device %.6e, LAPACK %.6e", pmin, pref);
    /* solves with one and three right-hand sides: residual with the true M on the host */
    double *b = (double *)malloc(sizeof(double) * 3 * m), *x = (double *)malloc(sizeof(double) * 3 * m), *r = (double *)malloc(sizeof(double) * m);
    for (int i = 0; i < 3 * m; i++) b[i] = urand(1000 + i) - 0.5;
    cusky_dense_prec(G, 3, b, x);
    for (int c = 0; c < 3; c++) {
        const double mone = -1, pone = 1;
        memcpy(r, b + (size_t)c * m, sizeof(double) * m);
        dsymv_("L", &m, &mone, M, &m, x + (size_t)c * m, &one, &pone, r, &one);
        const double rel = nrm2(r, m) / nrm2(b + (size_t)c * m, m);
        CHECK(rel < 1e-6, "FP64 solve column %d: |b - M x| / |b| = %.2e (unrefined; ridge 1e-6)", c, rel);
    }
    /* products with the unshifted M, with the factor in the lower triangle (the diagonal swap) */
    double *y = (double *)malloc(sizeof(double) * 3 * m), *yr = (double *)malloc(sizeof(double) * 3 * m);
    for (int i = 0; i < 3 * m; i++) { y[i] = urand(5000 + i); yr[i] = y[i]; }
    cusky_dense_mv(G, 3, 2.0, b, 0.5, y);
    for (int c = 0; c < 3; c++) { const double two = 2.0, half = 0.5; dsymv_("L", &m, &two, M, &m, b + (size_t)c * m, &one, &half, yr + (size_t)c * m, &one); }
    CHECK(maxrel(y, yr, 3L * m) < 1e-13, "products 2 M x + 0.5 y, 3 columns: max rel diff %.2e", maxrel(y, yr, 3L * m));
    /* the triangular solves of the NT line search */
    double *w = (double *)malloc(sizeof(double) * m), *wr = (double *)malloc(sizeof(double) * m);
    cusky_dense_lhatN(G, b, w);
    for (int i = 0; i < m; i++) wr[i] = b[i] * D[i];
    dtrsv_("L", "N", "N", &m, L, &m, wr, &one);
    CHECK(maxrel(w, wr, m) < 1e-8, "L^-1 D v: max rel diff %.2e (device vs LAPACK factor)", maxrel(w, wr, m));
    cusky_dense_lhatT(G, b, w);
    memcpy(wr, b, sizeof(double) * m);
    dtrsv_("L", "T", "N", &m, L, &m, wr, &one);
    for (int i = 0; i < m; i++) wr[i] *= D[i];
    CHECK(maxrel(w, wr, m) < 1e-8, "D L^-T z: max rel diff %.2e", maxrel(w, wr, m));
    /* refinement to BRISK's full accuracy (1e-13), FP64 factor */
    /* refinement to BRISK's full accuracy (1e-13): the device against the same algorithm on the host (LAPACK); this
     * M (ridge 1e-6) is ill-conditioned, so both stop at the rounding floor ~ u |M| |x| / |b|, which the device
     * must match within a factor 10 */
    int used = 0, usedh = 0;
    double *xh = (double *)malloc(sizeof(double) * m);
    double rel = pcg_refine(G, m, b, x, 1e-13, 10, &used);
    double relh = host_refine(M, L, D, m, b, xh, 1e-13, 10, &usedh);
    CHECK(rel <= fmax(1e-12, 10 * relh), "FP64 + PCG refinement: device %.2e (%d steps), host LAPACK %.2e (%d steps)", rel, used, relh, usedh);
    /* a shifted factorization (the ladder): PCG against the unshifted M recovers the floor */
    ig = cusky_dense_factor_d(G, D, 1e-8, &pmin);
    rel = pcg_refine(G, m, b, x, 1e-13, 50, &used);
    CHECK(ig == 0 && rel <= fmax(1e-12, 10 * relh), "FP64 at reg 1e-8 + PCG: info %d, rel residual %.2e after %d steps (unshifted host floor %.2e)", ig, rel, used, relh);
    free(xh);
    /* FP32 factor + PCG (BRISK's single-precision mode: 1e-10) */
    ig = cusky_dense_factor_f(G, D, &pmin);
    if (ig == 0) {
        rel = pcg_refine(G, m, b, x, 1e-10, 50, &used);
        CHECK(rel <= 1e-9, "FP32 factor (pmin %.2e) + PCG: rel residual %.2e after %d steps", pmin, rel, used);
    } else printf("  note FP32 factorization failed (info %d): expected only for ill-conditioned M\n", ig);
    /* back to FP64 after an FP32 factor; the upper copy must be intact after all factorizations */
    ig = cusky_dense_factor_d(G, D, 0.0, &pmin);
    cusky_dense_mv(G, 1, 1.0, b, 0.0, y);
    memcpy(yr, b, sizeof(double) * m);
    { const double pone = 1, zero = 0; dsymv_("L", &m, &pone, M, &m, b, &one, &zero, yr, &one); }
    CHECK(ig == 0 && maxrel(y, yr, m) < 1e-13, "upper copy intact after 4 factorizations: product max rel diff %.2e", maxrel(y, yr, m));
    /* an indefinite matrix fails (positive info); a NaN fails */
    double *Mi = (double *)malloc(sizeof(double) * (size_t)m * m);
    memcpy(Mi, M, sizeof(double) * (size_t)m * m);
    Mi[(m / 2) + (size_t)(m / 2) * m] = -1.0;
    cusky_dense_upload(G, Mi);
    double Di[1]; (void)Di;
    ig = cusky_dense_factor_d(G, D, 0.0, &pmin);
    CHECK(ig > 0, "indefinite M: info %d (> 0)", ig);
    Mi[(m / 2) + (size_t)(m / 2) * m] = NAN;
    cusky_dense_upload(G, Mi);
    ig = cusky_dense_factor_d(G, D, 0.0, &pmin);
    CHECK(ig != 0, "NaN in M: info %d (nonzero)", ig);
    /* a well-conditioned M (ridge 1e-1): refinement must reach BRISK's 1e-13 */
    gen_M(M, m, 0.02, 1e-1);
    for (int i = 0; i < m; i++) { Md[i] = M[i + (size_t)i * m]; D[i] = 1.0 / sqrt(Md[i]); }
    cusky_dense_upload(G, M);
    ig = cusky_dense_factor_d(G, D, 0.0, &pmin);
    { int u2 = 0; const double r2 = pcg_refine(G, m, b, x, 1e-13, 10, &u2);
      CHECK(ig == 0 && r2 <= 1e-13, "well-conditioned M: FP64 + PCG to %.2e in %d steps", r2, u2); }
    ig = cusky_dense_factor_d(G, D, 1e-6, &pmin);
    { int u2 = 0; const double r2 = pcg_refine(G, m, b, x, 1e-13, 50, &u2);
      CHECK(ig == 0 && r2 <= 1e-13, "well-conditioned M at reg 1e-6: PCG to %.2e in %d steps", r2, u2); }
    cusky_dense_destroy(G);
    free(M); free(Mi); free(D); free(Md); free(L); free(b); free(x); free(r); free(y); free(yr); free(w); free(wr);
}

static void dry(int m, const char *out) {
    printf("== largest-memory dry run, m = %d (dense M %.2f GB)\n", m, 8.0 * m * (double)m / 1e9);
    size_t fr0 = 0, tot = 0; cudaFree(0); cudaMemGetInfo(&fr0, &tot);
    printf("   device: %.2f GB free of %.2f GB before\n", fr0 / 1e9, tot / 1e9);
    double t = now();
    double *M = NULL;
    if (posix_memalign((void **)&M, 64, sizeof(double) * (size_t)m * m)) { printf("host allocation failed\n"); exit(2); }
    /* a moderately conditioned M (ridge 1e-2: kappa ~ 1e4-1e5 after equilibration), so that refinement to 1e-11 is a
     * meaningful check of the path; ill-conditioned real matrices are the snapshot tests' job */
    gen_M(M, m, 0.01, 1e-2);
    const double t_gen = now() - t;
    double *D = (double *)malloc(sizeof(double) * m);
    for (int i = 0; i < m; i++) D[i] = 1.0 / sqrt(M[i + (size_t)i * m]);
    t = now();
    CuskyDense *G = cusky_dense_create(m);
    const double t_create = now() - t;
    CHECK(G != NULL, "create (%.2f s)", t_create);
    if (!G) exit(2);
    size_t fr1 = 0; cudaMemGetInfo(&fr1, &tot);
    t = now(); cusky_dense_upload(G, M); const double t_up1 = now() - t;      /* includes page-locking the host M */
    t = now(); cusky_dense_upload(G, M); const double t_up2 = now() - t;      /* the per-iteration cost */
    double pmin = -1;
    t = now(); int info = cusky_dense_factor_d(G, D, 0.0, &pmin); const double t_f1 = now() - t;
    CHECK(info == 0, "FP64 Cholesky reg 0: info %d, pmin %.2e, %.2f s", info, pmin, t_f1);
    size_t fr2 = 0; cudaMemGetInfo(&fr2, &tot);
    double *b = (double *)malloc(sizeof(double) * m), *x = (double *)malloc(sizeof(double) * m);
    for (int i = 0; i < m; i++) b[i] = urand(77 + i) - 0.5;
    int used = 0;
    t = now(); double rel1 = pcg_refine(G, m, b, x, 1e-13, 10, &used); const double t_s1 = now() - t; const int used1 = used;
    CHECK(rel1 <= 1e-11, "solve + residual with the unshifted M + PCG: rel residual %.2e, %d steps, %.2f s", rel1, used1, t_s1);
    /* a single product and a single solve, timed alone */
    double *y = (double *)malloc(sizeof(double) * m);
    t = now(); cusky_dense_mv(G, 1, 1.0, b, 0.0, y); const double t_mv = now() - t;
    t = now(); cusky_dense_prec(G, 1, b, y); const double t_pr = now() - t;
    /* the retry of the ladder: re-load from the upper copy at a shift and factor again (no new upload) */
    t = now(); info = cusky_dense_factor_d(G, D, (double)m * 2.220446049250313e-16, &pmin); const double t_f2 = now() - t;
    t = now(); double rel2 = pcg_refine(G, m, b, x, 1e-13, 50, &used); const double t_s2 = now() - t; const int used2 = used;
    CHECK(info == 0 && rel2 <= 1e-11, "retry at reg m u = %.1e: info %d, %.2f s; PCG to %.2e in %d steps, %.2f s", (double)m * 2.22e-16, info, t_f2, rel2, used2, t_s2);
    /* the FP32 factor (second array) */
    t = now(); int infof = cusky_dense_factor_f(G, D, &pmin); const double t_ff = now() - t;
    size_t fr3 = 0; cudaMemGetInfo(&fr3, &tot);
    double rel3 = -1; int used3 = -1; double t_s3 = 0;
    if (infof == 0) { t = now(); rel3 = pcg_refine(G, m, b, x, 1e-10, 50, &used3); t_s3 = now() - t; }
    printf("   FP32 Cholesky: info %d, pmin %.2e, %.2f s; PCG to %.2e in %d steps, %.2f s\n", infof, infof == 0 ? pmin : -1.0, t_ff, rel3, used3, t_s3);
    printf("   timings: host generation %.1f s, create %.2f s, upload #1 (with page-locking) %.2f s, upload #2 %.2f s\n", t_gen, t_create, t_up1, t_up2);
    printf("            one product %.4f s, one solve %.4f s\n", t_mv, t_pr);
    printf("   device memory in use: after create %.2f GB, after the FP64 factor %.2f GB, with the FP32 array %.2f GB (of %.2f GB)\n",
           (fr0 - fr1) / 1e9, (fr0 - fr2) / 1e9, (fr0 - fr3) / 1e9, tot / 1e9);
    cusky_report();
    if (out) {
        FILE *f = fopen(out, "w");
        if (f) {
            fprintf(f, "{\"m\": %d, \"dense_gb\": %.3f, \"device_total_gb\": %.3f, \"free_before_gb\": %.3f,\n", m, 8.0 * m * (double)m / 1e9, tot / 1e9, fr0 / 1e9);
            fprintf(f, " \"in_use_after_create_gb\": %.3f, \"in_use_after_fp64_factor_gb\": %.3f, \"in_use_with_fp32_gb\": %.3f,\n", (fr0 - fr1) / 1e9, (fr0 - fr2) / 1e9, (fr0 - fr3) / 1e9);
            fprintf(f, " \"t_create\": %.3f, \"t_upload_first\": %.3f, \"t_upload\": %.3f, \"t_factor_fp64\": %.3f, \"t_factor_retry\": %.3f, \"t_factor_fp32\": %.3f,\n", t_create, t_up1, t_up2, t_f1, t_f2, t_ff);
            fprintf(f, " \"t_product\": %.4f, \"t_solve\": %.4f, \"refine1\": {\"rel\": %.3e, \"steps\": %d, \"t\": %.3f}, \"refine_retry\": {\"rel\": %.3e, \"steps\": %d, \"t\": %.3f},\n", t_mv, t_pr, rel1, used1, t_s1, rel2, used2, t_s2);
            fprintf(f, " \"fp32\": {\"info\": %d, \"rel\": %.3e, \"steps\": %d, \"t\": %.3f}, \"failures\": %d}\n", infof, rel3, used3, t_s3, g_fail);
            fclose(f);
        }
    }
    cusky_dense_destroy(G);
    free(M); free(D); free(b); free(x); free(y);
}


/* real Schur complements dumped by cuSKY (CUSKY_DUMP_DIR): GPU factor + refinement against LAPACK + the same
 * refinement, and against BRISK's own refined solution of the same right-hand side */
#include <dirent.h>
static double *load_vec(const char *fn, long long *n, size_t expect) {
    FILE *f = fopen(fn, "rb"); if (!f) return NULL;
    if (fread(n, sizeof *n, 1, f) != 1) { fclose(f); return NULL; }
    const size_t cnt = expect ? expect : (size_t)*n;
    double *v = (double *)malloc(sizeof(double) * cnt);
    const size_t got = fread(v, sizeof(double), cnt, f); fclose(f);
    if (got != cnt) { free(v); return NULL; }
    return v;
}
static void snap(const char *dir, const char *csv) {
    DIR *d = opendir(dir); if (!d) { printf("no directory %s\n", dir); g_fail++; return; }
    struct dirent *e;
    FILE *out = csv ? fopen(csv, "a") : NULL;
    if (out && ftell(out) == 0) fprintf(out, "dir,file,m,diag_min,diag_max,lapack_reg,gpu_reg,lapack_info,lapack_pmin,gpu_info,gpu_pmin,host_rel,host_steps,gpu_rel,gpu_steps,dx_gpu_vs_host,dx_gpu_vs_brisk,brisk_rel,gpu_f32_info,gpu_f32_rel,gpu_f32_steps,t_lapack,t_gpu\n");
    while ((e = readdir(d))) {
        int k = 0, mm = 0;
        if (sscanf(e->d_name, "M_f%d_m%d.bin", &k, &mm) != 2) continue;
        char fn[2048]; long long m = 0;
        snprintf(fn, sizeof fn, "%s/%s", dir, e->d_name);
        { FILE *f = fopen(fn, "rb"); if (!f || fread(&m, sizeof m, 1, f) != 1) { if (f) fclose(f); continue; } fclose(f); }
        double *M = load_vec(fn, &m, (size_t)m * m);
        snprintf(fn, sizeof fn, "%s/rhs_f%d.bin", dir, k); long long m2 = 0; double *b = load_vec(fn, &m2, 0);
        snprintf(fn, sizeof fn, "%s/x_f%d.bin", dir, k); long long m3 = 0; double *xb = load_vec(fn, &m3, 0);
        if (!M || !b || !xb || m2 != m || m3 != m) { printf("  skip %s (incomplete dump)\n", e->d_name); free(M); free(b); free(xb); continue; }
        const int n = (int)m, one = 1;
        double dmin = INFINITY, dmax = 0;
        double *D = (double *)malloc(sizeof(double) * n);
        for (int i = 0; i < n; i++) { const double v = M[i + (size_t)i * n]; dmin = fmin(dmin, v); dmax = fmax(dmax, v); D[i] = v > 0 ? 1.0 / sqrt(v) : 1.0; }
        /* LAPACK factor of D M D (BRISK's equilibration), reg 0 */
        double *L = (double *)malloc(sizeof(double) * (size_t)n * n);
        for (int j = 0; j < n; j++) for (int i = j; i < n; i++) L[i + (size_t)j * n] = M[i + (size_t)j * n] * D[i] * D[j];
        /* BRISK's ladder on both backends: reg 0, then max(1e-15, m u), x100 per failure (also when the smallest squared
         * pivot is below pivtol 1e-14 and reg is under the floor), ten attempts; refinement against the unshifted M */
        const double floor_r = fmax(1e-15, (double)n * 2.220446049250313e-16);
        double t0 = now(); int info = 1; double pl = -1, reg_l = 0;
        for (int at = 0; at < 10; at++) {
            for (int j = 0; j < n; j++) { for (int i = j + 1; i < n; i++) L[i + (size_t)j * n] = M[i + (size_t)j * n] * D[i] * D[j]; L[j + (size_t)j * n] = M[j + (size_t)j * n] * D[j] * D[j] + reg_l; }
            dpotrf_("L", &n, L, &n, &info);
            if (info == 0) { pl = 1.0; for (int i = 0; i < n; i++) { const double v = L[i + (size_t)i * n]; if (v * v < pl) pl = v * v; }
                             if (pl >= 1e-14 || reg_l >= floor_r) break; reg_l = fmax(floor_r, reg_l * 100); continue; }
            reg_l = reg_l == 0 ? floor_r : reg_l * 100;
        }
        const double t_lap = now() - t0;
        double *xh = (double *)malloc(sizeof(double) * n), *xg = (double *)malloc(sizeof(double) * n);
        int sh = -1, sg = -1, sf = -1; double rh = -1, rg = -1, rf = -1, pg = -1, pf = -1;
        if (info == 0) rh = host_refine(M, L, D, n, b, xh, 1e-13, reg_l > 0 ? 50 : 10, &sh);
        /* the same on the device */
        t0 = now();
        CuskyDense *G = cusky_dense_create(n);
        int ig = -99, ifl = -99; double reg_g = 0;
        if (G) {
            cusky_dense_upload(G, M);
            for (int at = 0; at < 10; at++) {
                ig = cusky_dense_factor_d(G, D, reg_g, &pg);
                if (ig == 0) { if (pg >= 1e-14 || reg_g >= floor_r) break; reg_g = fmax(floor_r, reg_g * 100); continue; }
                reg_g = reg_g == 0 ? floor_r : reg_g * 100;
            }
            if (ig == 0) rg = pcg_refine(G, n, b, xg, 1e-13, reg_g > 0 ? 50 : 10, &sg);
            double *xf = (double *)malloc(sizeof(double) * n);
            ifl = cusky_dense_factor_f(G, D, &pf);
            if (ifl == 0) rf = pcg_refine(G, n, b, xf, 1e-10, 50, &sf);
            free(xf);
            cusky_dense_destroy(G);
        }
        const double t_gpu = now() - t0;
        /* BRISK's own residual of its solution with this M */
        double *r = (double *)malloc(sizeof(double) * n);
        memcpy(r, b, sizeof(double) * n);
        { const double mone = -1, pone = 1; dsymv_("L", &n, &mone, M, &n, xb, &one, &pone, r, &one); }
        const double rb = nrm2(r, n) / nrm2(b, n);
        double dgh = NAN, dgb = NAN, nx = nrm2(xb, n);
        if (info == 0 && ig == 0) { dgh = 0; dgb = 0;
        for (int i = 0; i < n; i++) { dgh += (xg[i] - xh[i]) * (xg[i] - xh[i]); dgb += (xg[i] - xb[i]) * (xg[i] - xb[i]); }
        dgh = sqrt(dgh) / (nx > 0 ? nx : 1); dgb = sqrt(dgb) / (nx > 0 ? nx : 1); }
        const int okk = (info != 0 && ig != 0) || (ig == 0 && rg <= fmax(1e-12, 10 * rh));
        CHECK(okk, "%s m %d: diag [%.1e, %.1e]; LAPACK reg %.0e info %d pmin %.2e rel %.2e (%d); GPU reg %.0e info %d pmin %.2e rel %.2e (%d); |dx| vs host %.1e, vs BRISK %.1e (BRISK rel %.2e); FP32 info %d rel %.2e (%d)",
              e->d_name, n, dmin, dmax, reg_l, info, pl, rh, sh, reg_g, ig, pg, rg, sg, dgh, dgb, rb, ifl, rf, sf);
        if (out) fprintf(out, "%s,%s,%d,%.3e,%.3e,%.3e,%.3e,%d,%.3e,%d,%.3e,%.3e,%d,%.3e,%d,%.3e,%.3e,%.3e,%d,%.3e,%d,%.3f,%.3f\n", dir, e->d_name, n, dmin, dmax, reg_l, reg_g,
                         info, pl, ig, pg, rh, sh, rg, sg, dgh, dgb, rb, ifl, rf, sf, t_lap, t_gpu);
        free(M); free(b); free(xb); free(D); free(L); free(xh); free(xg); free(r);
    }
    closedir(d);
    if (out) fclose(out);
}

int main(int argc, char **argv) {
    openblas_set_num_threads(8);
    if (argc >= 2 && strcmp(argv[1], "unit") == 0) { unit(700); unit(2500); unit(6000); }
    else if (argc >= 3 && strcmp(argv[1], "dry") == 0) dry(atoi(argv[2]), argc >= 4 ? argv[3] : NULL);
    else if (argc >= 3 && strcmp(argv[1], "snap") == 0) { for (int a = 2; a < argc; a++) if (strncmp(argv[a], "--csv=", 6)) snap(argv[a], getenv("SNAP_CSV")); }
    else { fprintf(stderr, "usage: test_backend unit | dry <m> [out.json] | snap <dump dir>... (SNAP_CSV=file)\n"); return 2; }
    printf("%s: %d failure(s)\n", argv[1], g_fail);
    return g_fail ? 1 : 0;
}
