/* cuSKY stage 4, first step: see cusky_dn.h */
#include "cusky_gpu.h"
#include "cusky_dn.h"
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cusolverDn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef _OPENMP
#include <omp.h>
#endif

enum { K_GEMM, K_SYMM, K_TRSM, K_TRMM, K_POTRF, K_POTRI, K_SYTRD, K_SYEVD, K_PROD3, K_SYEVN, K_LZ, K_ZSPZI, K_ZSP, K_SYRK, K_N };
static const char *k_name[K_N] = { "gemm", "symm", "trsm", "trmm", "potrf", "potri_full", "sytrd", "syevd", "prod3", "syev_values", "lanczos", "sparse-Z inverse upload", "sparse-Z products", "syrk" };
static struct {
    int state;                       /* 0 not tried, 1 ready, -1 off */
    int minn, device;
    cudaStream_t st; cublasHandle_t cb; cusolverDnHandle_t cs;
    double *dA, *dB, *dC, *dW, *dv1, *dv2, *dv3; size_t capA, capB, capC, capW, capv;
    int *dinfo;
    long calls[K_N]; double t[K_N], tx[K_N], flops[K_N];
} G;
static pthread_mutex_t g_mu = PTHREAD_MUTEX_INITIALIZER;
static double g_zst[6];    /* gather, uploads, the T kernel, the GEMM, the download, calls (CUSKY_ZSP_TIMING) */
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
static int dn_minn(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_DENSE_MINN"); v = e ? atoi(e) : 1000; if (v < 1) v = 1; } return v; }
/* the cold start (b32). Starting CUDA costs 0.7-0.8 s on the H200 nodes (the driver's 0.69 s alone; A100 nodes about
 * 0.26 s; results/plato_h200_r2/init_bench.txt), and on round 2's small instances two or three calls of order 1,024 to
 * 2,048 (0.06 s of device work) paid all of it. While no cuSKY part has started CUDA in this process (cusky_cuda_warm
 * not called: the Schur backend and the GPU assembly call it), a call is left to BRISK's CPU code until the work so
 * left reaches CUSKY_DN_COLDFLOPS; then the layer starts CUDA and takes the calls as before (at most about twice the
 * better of the two choices, whatever follows). Default 6e10 (b33; b32 had 2e11): most cold calls are BRISK's own potrf
 * of the Schur complement (order 1,000-2,000), which runs at about 4e10 flops/s on 7 A100-node cores (vibra4: 96 calls,
 * 5.5e10 flops, 1.5 s) and somewhat faster on 12 H200-node cores, so the start-up's 0.8 s is worth about 5e10 there.
 * Round 2's H200 runs: the instances the device does not help used at most 4.9e10 flops of such calls (BH2), those it
 * helps 2.2e11 or more (buck5). The choice depends only on the sequence of calls: a run is as deterministic as before.
 * CUSKY_DN_COLDFLOPS=0: the b31 behaviour (CUDA started by the first call large enough). */
static int g_warm = 0; static double g_cold = 0; static long g_cold_calls = 0; static double g_cold_flops = 0;
static double dn_coldflops(void) { static double v = -1; if (v < 0) { const char *e = getenv("CUSKY_DN_COLDFLOPS"); v = e ? atof(e) : 6e10; if (v < 0) v = 0; } return v; }
extern "C" void cusky_cuda_warm(void) { __atomic_store_n(&g_warm, 1, __ATOMIC_RELEASE); }
static void report(void);
static void reg_report(void) { static int r = 0; if (!r) { atexit(report); r = 1; } }
/* under the layer's lock, before the layer's first start: 1 to start CUDA for a call of fl flops, 0 to leave it */
static int cold_ok(double fl) {
    if (__atomic_load_n(&g_warm, __ATOMIC_ACQUIRE)) return 1;
    const double lim = dn_coldflops();
    if (lim <= 0) return 1;
    g_cold += fl;
    if (g_cold < lim) { if (fl > 0) { g_cold_calls++; g_cold_flops += fl; reg_report(); } return 0; }
    return 1;
}
/* hardening test (b33): CUSKY_DN_INJECT=k makes the k-th device operation of this layer (any kind, counted from 1 over the
 * run) fail as a cuBLAS or cuSOLVER error would: the layer goes off and BRISK's CPU code runs (for the Lanczos operator,
 * BRISK's CPU operator from that application on) */
static int dn_inject(void) {
    static long left = -2;
    if (left == -2) { const char *e = getenv("CUSKY_DN_INJECT"); left = e ? atol(e) : -1; }
    if (left <= 0) return 0;
    if (--left == 0) { fprintf(stderr, "cuSKY dense offload: injected device failure (CUSKY_DN_INJECT)\n"); return 1; }
    return 0;
}
static void report(void) {
    double tt = 0; for (int k = 0; k < K_N; k++) tt += G.t[k];
    if (g_cold_calls) printf("cuSKY dense offload: cold start: %ld call(s), %.2e flops, left to BRISK's CPU code (CUSKY_DN_COLDFLOPS %.1e)%s\n",
                             g_cold_calls, g_cold_flops, dn_coldflops(), G.state > 0 ? "; then CUDA started" : (g_warm ? "; then another part started CUDA" : "; CUDA not started by this layer"));
    if (tt <= 0) { fflush(stdout); return; }
    printf("cuSKY dense offload:");
    for (int k = 0; k < K_N; k++) if (G.calls[k])
        printf(" %s %ld calls %.3f s (transfers %.3f s, %.1f GF/s)%s", k_name[k], G.calls[k], G.t[k], G.tx[k],
               G.t[k] > 0 ? G.flops[k] / G.t[k] * 1e-9 : 0.0, ";");
    printf(" total %.3f s\n", tt);
    if (g_zst[5] > 0) printf("cuSKY sparse-Z products (CUSKY_ZSP_TIMING): %.0f calls: gather %.3f s, uploads %.3f s, T kernel %.3f s, GEMM %.3f s, download %.3f s\n",
                             g_zst[5], g_zst[0], g_zst[1], g_zst[2], g_zst[3], g_zst[4]);
    fflush(stdout);
}
static void off(const char *why) { (void)cudaGetLastError(); if (G.state != -1) { fprintf(stderr, "cuSKY dense offload: off (%s)\n", why); G.state = -1; } }
static int dn_enabled(void) { if (!cusky_gpu_enabled()) return 0; const char *e = getenv("CUSKY_DENSE"); return e && atoi(e) != 0; }
static int ready(void) {
    if (G.state) return G.state > 0 && cudaSetDevice(G.device) == cudaSuccess;
    if (!dn_enabled()) { G.state = -1; return 0; }
    G.minn = dn_minn();
    int nd = 0;
    if (cudaGetDeviceCount(&nd) != cudaSuccess || nd < 1) { off("no device"); return 0; }
    const char *device = getenv("CUSKY_DEVICE");
    G.device = device && *device ? atoi(device) : 0;
    if (G.device < 0 || G.device >= nd || cudaSetDevice(G.device) != cudaSuccess) { off("device selection"); return 0; }
    if (cudaStreamCreateWithFlags(&G.st, cudaStreamNonBlocking) != cudaSuccess) { off("stream"); return 0; }
    if (cublasCreate(&G.cb) != CUBLAS_STATUS_SUCCESS || cusolverDnCreate(&G.cs) != CUSOLVER_STATUS_SUCCESS) { off("handles"); return 0; }
    cublasSetStream(G.cb, G.st); cublasSetMathMode(G.cb, CUBLAS_DEFAULT_MATH); cublasSetAtomicsMode(G.cb, CUBLAS_ATOMICS_NOT_ALLOWED);
    cusolverDnSetStream(G.cs, G.st);
#if defined(CUSOLVER_VER_MAJOR) && (CUSOLVER_VER_MAJOR > 11 || (CUSOLVER_VER_MAJOR == 11 && CUSOLVER_VER_MINOR >= 5))
    cusolverDnSetDeterministicMode(G.cs, CUSOLVER_DETERMINISTIC_RESULTS);
#endif
    if (cudaMalloc((void **)&G.dinfo, sizeof(int)) != cudaSuccess) { off("memory"); return 0; }
    reg_report();
    G.state = 1;
    cusky_cuda_warm();
    return 1;
}
static int grow(double **p, size_t *cap, size_t need) {
    if (need <= *cap) return 0;
    cudaFree(*p); *p = NULL; *cap = 0;
    if (cudaMalloc((void **)p, sizeof(double) * need) != cudaSuccess) { *p = NULL; (void)cudaGetLastError(); return 1; }
    *cap = need; return 0;
}
/* the gate: enabled, large enough, not inside a parallel region, past the cold start (fl: the call's flops); takes the
 * lock (released by leave) */
static int enter(long size_ok, double fl) {
    if (!size_ok) return 0;
#ifdef _OPENMP
    if (omp_in_parallel()) return 0;
#endif
    pthread_mutex_lock(&g_mu);
    if (G.state == 0 && dn_enabled() && !cold_ok(fl)) { pthread_mutex_unlock(&g_mu); return 0; }
    if (!ready()) { pthread_mutex_unlock(&g_mu); return 0; }
    return 1;
}
static void leave(void) { pthread_mutex_unlock(&g_mu); }
/* transfers: below 8 MB straight from pageable memory; above, through two pinned chunks of CUSKY_DENSE_CHUNK bytes
 * (default 64 MB): the host copy into one chunk (on the threads: the gate guarantees no active parallel region)
 * while the other chunk's DMA runs. CUSKY_DENSE_PINNED=0: pageable always. */
static double *g_pin[2]; static size_t g_pin_cap = 0; static cudaEvent_t g_pev[2]; static int g_pin_state = 0;
static int pin_ready(size_t want) {
    if (g_pin_state < 0) return 0;
    if (g_pin_state == 0) {
        const char *e = getenv("CUSKY_DENSE_PINNED"); if (e && atoi(e) == 0) { g_pin_state = -1; return 0; }
        const char *c = getenv("CUSKY_DENSE_CHUNK"); g_pin_cap = c ? (size_t)atof(c) : ((size_t)64 << 20);
        for (int k = 0; k < 2; k++) if (cudaHostAlloc((void **)&g_pin[k], g_pin_cap, cudaHostAllocDefault) != cudaSuccess || cudaEventCreateWithFlags(&g_pev[k], cudaEventDisableTiming) != cudaSuccess) { g_pin_state = -1; return 0; }
        g_pin_state = 1;
    }
    return want >= ((size_t)8 << 20);
}
static void pcopy_cols(double *dst, size_t ldd, const double *src, size_t lds, int r0, int rows, int cols) {
    /* dst column j (rows doubles from row r0 of src column j) */
#ifdef _OPENMP
    #pragma omp parallel for schedule(static) if (cols > 8 && !omp_in_parallel())
#endif
    for (int j = 0; j < cols; j++) memcpy(dst + (size_t)j * ldd, src + (size_t)j * lds + r0, sizeof(double) * rows);
}
/* rows r0 .. r0+rows-1 of columns c0 .. c0+cols-1, host (ld ldh) to device (ld ldd), both at the same (row, column) */
static int h2d_rect(double *d, int ldd, const double *h, int ldh, int r0, int rows, int c0, int cols) {
    if (rows <= 0 || cols <= 0) return 0;
    const size_t bytes = sizeof(double) * (size_t)rows * cols;
    if (!pin_ready(bytes))
        return cudaMemcpy2DAsync(d + r0 + (size_t)c0 * ldd, sizeof(double) * ldd, h + r0 + (size_t)c0 * ldh, sizeof(double) * ldh, sizeof(double) * rows, cols, cudaMemcpyHostToDevice, G.st) != cudaSuccess;
    int cc = (int)(g_pin_cap / (sizeof(double) * (size_t)rows)); if (cc < 1) return cudaMemcpy2DAsync(d + r0 + (size_t)c0 * ldd, sizeof(double) * ldd, h + r0 + (size_t)c0 * ldh, sizeof(double) * ldh, sizeof(double) * rows, cols, cudaMemcpyHostToDevice, G.st) != cudaSuccess;
    int k = 0;
    for (int j = 0; j < cols; j += cc, k ^= 1) {
        const int w = cols - j < cc ? cols - j : cc;
        if (cudaEventSynchronize(g_pev[k]) != cudaSuccess) return 1;          /* (this chunk's previous DMA is done) */
        pcopy_cols(g_pin[k], rows, h + (size_t)(c0 + j) * ldh, ldh, r0, rows, w);
        if (cudaMemcpy2DAsync(d + r0 + (size_t)(c0 + j) * ldd, sizeof(double) * ldd, g_pin[k], sizeof(double) * rows, sizeof(double) * rows, w, cudaMemcpyHostToDevice, G.st) != cudaSuccess) return 1;
        if (cudaEventRecord(g_pev[k], G.st) != cudaSuccess) return 1;
    }
    return 0;
}
static int d2h_rect(double *h, int ldh, const double *d, int ldd, int r0, int rows, int c0, int cols) {
    if (rows <= 0 || cols <= 0) return 0;
    const size_t bytes = sizeof(double) * (size_t)rows * cols;
    int cc = pin_ready(bytes) ? (int)(g_pin_cap / (sizeof(double) * (size_t)rows)) : 0;
    if (cc < 1) return cudaMemcpy2DAsync(h + r0 + (size_t)c0 * ldh, sizeof(double) * ldh, d + r0 + (size_t)c0 * ldd, sizeof(double) * ldd, sizeof(double) * rows, cols, cudaMemcpyDeviceToHost, G.st) != cudaSuccess;
    /* DMA chunk q into pin[q&1] while the host copies chunk q-1 out of the other */
    const int nq = (cols + cc - 1) / cc;
    for (int q = 0; q <= nq; q++) {
        if (q < nq) {
            const int j = q * cc, w = cols - j < cc ? cols - j : cc;
            if (cudaMemcpy2DAsync(g_pin[q & 1], sizeof(double) * rows, d + r0 + (size_t)(c0 + j) * ldd, sizeof(double) * ldd, sizeof(double) * rows, w, cudaMemcpyDeviceToHost, G.st) != cudaSuccess) return 1;
            if (cudaEventRecord(g_pev[q & 1], G.st) != cudaSuccess) return 1;
        }
        if (q > 0) {
            const int p = q - 1, j = p * cc, w = cols - j < cc ? cols - j : cc;
            if (cudaEventSynchronize(g_pev[p & 1]) != cudaSuccess) return 1;
            double *dst = h + r0 + (size_t)(c0 + j) * ldh;
#ifdef _OPENMP
            #pragma omp parallel for schedule(static) if (w > 8 && !omp_in_parallel())
#endif
            for (int c = 0; c < w; c++) memcpy(dst + (size_t)c * ldh, g_pin[p & 1] + (size_t)c * rows, sizeof(double) * rows);
        }
    }
    return 0;
}
static int h2d(double *d, int ldd, const double *h, int ldh, int rows, int cols) { return h2d_rect(d, ldd, h, ldh, 0, rows, 0, cols); }
static int d2h(double *h, int ldh, const double *d, int ldd, int rows, int cols) { return d2h_rect(h, ldh, d, ldd, 0, rows, 0, cols); }
/* The rectangular part below each diagonal tile can use the normal bulk DMA.
 * Pack the diagonal tiles separately so a lower-only BLAS operation never
 * depends on, or modifies, the other triangle in caller memory. */
static double *g_diag_tiles;
static size_t g_diag_capacity;
static const int tile_width = 256;

static int reserve_diag_tiles(int n) {
    const size_t need = (size_t)n * (n < tile_width ? n : tile_width);
    if (need <= g_diag_capacity) return 0;
    double *tiles = (double *)calloc(need, sizeof(double));
    if (!tiles) return 1;
    free(g_diag_tiles);
    g_diag_tiles = tiles;
    g_diag_capacity = need;
    return 0;
}

template<bool upload, typename Host, typename Device>
static int copy_lower(Host *h, int ldh, Device *d, int ldd, int n) {
    if (reserve_diag_tiles(n)) return 1;
    int bad = 0;
    for (int j = 0; j < n && !bad; j += tile_width) {
        const int w = n - j < tile_width ? n - j : tile_width;
        double *tile = g_diag_tiles + (size_t)j * tile_width;
        auto *diagonal = d + (size_t)j * ldd + j;
        const int below = n - j - w;
        if constexpr (upload) {
            for (int c = 0; c < w; ++c)
                memcpy(tile + (size_t)c * w + c, h + (size_t)(j + c) * ldh + j + c, (w - c) * sizeof(double));
            bad = cudaMemcpy2DAsync(diagonal, ldd * sizeof(double), tile, w * sizeof(double),
                                    w * sizeof(double), w, cudaMemcpyHostToDevice, G.st) != cudaSuccess;
            if (!bad && below) bad = h2d_rect(d, ldd, h, ldh, j + w, below, j, w);
        } else {
            bad = cudaMemcpy2DAsync(tile, w * sizeof(double), diagonal, ldd * sizeof(double),
                                    w * sizeof(double), w, cudaMemcpyDeviceToHost, G.st) != cudaSuccess;
            if (!bad && below) bad = d2h_rect(h, ldh, d, ldd, j + w, below, j, w);
        }
    }
    if (cudaStreamSynchronize(G.st) != cudaSuccess || bad) return 1;
    if constexpr (!upload) {
        for (int j = 0; j < n; j += tile_width) {
            const int w = n - j < tile_width ? n - j : tile_width;
            const double *tile = g_diag_tiles + (size_t)j * tile_width;
            for (int c = 0; c < w; ++c)
                memcpy(h + (size_t)(j + c) * ldh + j + c, tile + (size_t)c * w + c, (w - c) * sizeof(double));
        }
    }
    return 0;
}
static int h2d_lower(double *d, int ldd, const double *h, int ldh, int n) {
    return copy_lower<true>(h, ldh, d, ldd, n);
}
static int d2h_lower(double *h, int ldh, const double *d, int ldd, int n) {
    return copy_lower<false>(h, ldh, d, ldd, n);
}
static int sync_ok(void) { return cudaStreamSynchronize(G.st) == cudaSuccess; }
static cublasOperation_t op(const char *t) { return (t[0] == 'N' || t[0] == 'n') ? CUBLAS_OP_N : CUBLAS_OP_T; }
static cublasFillMode_t fill(const char *u) { return (u[0] == 'L' || u[0] == 'l') ? CUBLAS_FILL_MODE_LOWER : CUBLAS_FILL_MODE_UPPER; }
static cublasSideMode_t sidem(const char *s) { return (s[0] == 'L' || s[0] == 'l') ? CUBLAS_SIDE_LEFT : CUBLAS_SIDE_RIGHT; }
static cublasDiagType_t diagt(const char *d) { return (d[0] == 'U' || d[0] == 'u') ? CUBLAS_DIAG_UNIT : CUBLAS_DIAG_NON_UNIT; }
static void account(int k, double t0, double t1, double fl) { G.calls[k]++; G.t[k] += now() - t0; G.tx[k] += t1; G.flops[k] += fl; }

extern "C" int cusky_dn_gemm(const char *ta, const char *tb, int m, int n, int k, double alpha, const double *A, int lda,
                             const double *B, int ldb, double beta, double *C, int ldc) {
    const long mn = dn_minn();
    if (!enter(m >= 128 && n >= 128 && k >= 128 && (double)m * n * k >= (double)mn * mn * mn, 2.0 * m * n * (double)k)) return 0;
    const double t0 = now(); double tx = 0;
    const int ar = op(ta) == CUBLAS_OP_N ? m : k, ac = op(ta) == CUBLAS_OP_N ? k : m;
    const int br = op(tb) == CUBLAS_OP_N ? k : n, bc = op(tb) == CUBLAS_OP_N ? n : k;
    int bad = grow(&G.dA, &G.capA, (size_t)ar * ac) || grow(&G.dB, &G.capB, (size_t)br * bc) || grow(&G.dC, &G.capC, (size_t)m * n);
    const int same = A == B && lda == ldb && ar == br && ac == bc;
    if (!bad) bad = h2d(G.dA, ar, A, lda, ar, ac) || (!same && h2d(G.dB, br, B, ldb, br, bc)) || (beta != 0.0 && h2d(G.dC, m, C, ldc, m, n)) || !sync_ok();
    if (bad) { off("gemm: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cublasDgemm(G.cb, op(ta), op(tb), m, n, k, &alpha, G.dA, ar, same ? G.dA : G.dB, br, &beta, G.dC, m) != CUBLAS_STATUS_SUCCESS || !sync_ok()) { off("gemm"); leave(); return 0; }
    const double t1 = now();
    if (d2h(C, ldc, G.dC, m, m, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: gemm result copy failed\n"); abort(); }
    tx += now() - t1;
    account(K_GEMM, t0, tx, 2.0 * m * n * k);
    leave(); return 1;
}
extern "C" int cusky_dn_symm(const char *side, const char *uplo, int m, int n, double alpha, const double *A, int lda,
                             const double *B, int ldb, double beta, double *C, int ldc) {
    const int ka = sidem(side) == CUBLAS_SIDE_LEFT ? m : n;
    if (!enter(ka >= dn_minn() && (m >= 128 && n >= 128), 2.0 * m * n * (double)ka)) return 0;
    const double t0 = now(); double tx = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)ka * ka) || grow(&G.dB, &G.capB, (size_t)m * n) || grow(&G.dC, &G.capC, (size_t)m * n);
    if (!bad) bad = h2d(G.dA, ka, A, lda, ka, ka) || h2d(G.dB, m, B, ldb, m, n) || (beta != 0.0 && h2d(G.dC, m, C, ldc, m, n)) || !sync_ok();
    if (bad) { off("symm: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cublasDsymm(G.cb, sidem(side), fill(uplo), m, n, &alpha, G.dA, ka, G.dB, m, &beta, G.dC, m) != CUBLAS_STATUS_SUCCESS || !sync_ok()) { off("symm"); leave(); return 0; }
    const double t1 = now();
    if (d2h(C, ldc, G.dC, m, m, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: symm result copy failed\n"); abort(); }
    tx += now() - t1;
    account(K_SYMM, t0, tx, 2.0 * m * n * ka);
    leave(); return 1;
}
static int tri(int which, const char *side, const char *uplo, const char *ta, const char *diag, int m, int n, double alpha,
               const double *A, int lda, double *B, int ldb) {
    const int ka = sidem(side) == CUBLAS_SIDE_LEFT ? m : n;
    if (!enter(ka >= dn_minn() && m >= 128 && n >= 128, (double)m * n * (double)ka)) return 0;
    const double t0 = now(); double tx = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)ka * ka) || grow(&G.dB, &G.capB, (size_t)m * n);
    if (!bad) bad = h2d(G.dA, ka, A, lda, ka, ka) || h2d(G.dB, m, B, ldb, m, n) || !sync_ok();
    if (bad) { off("trsm/trmm: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    cublasStatus_t s = which == K_TRSM
        ? cublasDtrsm(G.cb, sidem(side), fill(uplo), op(ta), diagt(diag), m, n, &alpha, G.dA, ka, G.dB, m)
        : cublasDtrmm(G.cb, sidem(side), fill(uplo), op(ta), diagt(diag), m, n, &alpha, G.dA, ka, G.dB, m, G.dB, m);
    if (dn_inject() || s != CUBLAS_STATUS_SUCCESS || !sync_ok()) { off(which == K_TRSM ? "trsm" : "trmm"); leave(); return 0; }
    const double t1 = now();
    if (d2h(B, ldb, G.dB, m, m, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: trsm/trmm result copy failed\n"); abort(); }
    tx += now() - t1;
    account(which, t0, tx, (double)m * n * ka);
    leave(); return 1;
}
extern "C" int cusky_dn_trsm(const char *side, const char *uplo, const char *ta, const char *diag, int m, int n, double alpha,
                             const double *A, int lda, double *B, int ldb) { return tri(K_TRSM, side, uplo, ta, diag, m, n, alpha, A, lda, B, ldb); }
extern "C" int cusky_dn_trmm(const char *side, const char *uplo, const char *ta, const char *diag, int m, int n, double alpha,
                             const double *A, int lda, double *B, int ldb) { return tri(K_TRMM, side, uplo, ta, diag, m, n, alpha, A, lda, B, ldb); }

/* the lower triangle of an n x n matrix (ld n) to the device and back (the upper one is not touched, as in LAPACK) */
extern "C" int cusky_dn_potrf(int n, double *A, int lda, int *info) {
    if (!enter(n >= dn_minn(), (double)n * n * n / 3.0)) return 0;
    const double t0 = now(); double tx = 0;
    int lw = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || cusolverDnDpotrf_bufferSize(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, &lw) != CUSOLVER_STATUS_SUCCESS
              || grow(&G.dW, &G.capW, (size_t)lw + 1);
    if (!bad) bad = h2d_lower(G.dA, n, A, lda, n) || !sync_ok();
    if (bad) { off("potrf: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cusolverDnDpotrf(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dW, lw, G.dinfo) != CUSOLVER_STATUS_SUCCESS || !sync_ok()) { off("potrf"); leave(); return 0; }
    const double t1 = now();
    int hi = 0;
    if (cudaMemcpy(&hi, G.dinfo, sizeof(int), cudaMemcpyDeviceToHost) != cudaSuccess || d2h_lower(A, lda, G.dA, n, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: potrf result copy failed\n"); abort(); }
    tx += now() - t1;
    *info = hi;
    account(K_POTRF, t0, tx, (double)n * n * n / 3.0);
    leave(); return 1;
}
__global__ static void k_mirror_lower(double *A, int n, int ld) {
    for (long long idx = blockIdx.x * (long long)blockDim.x + threadIdx.x; idx < (long long)n * n; idx += (long long)gridDim.x * blockDim.x) {
        const int i = (int)(idx % n), j = (int)(idx / n);
        if (i < j) A[i + (long long)j * ld] = A[j + (long long)i * ld];
    }
}
extern "C" int cusky_dn_potri_full(int n, double *A, int lda, int *info) {
    if (!enter(n >= dn_minn(), 2.0 * n * n * (double)n / 3.0)) return 0;
    const double t0 = now(); double tx = 0;
    int lw = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || cusolverDnDpotri_bufferSize(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, &lw) != CUSOLVER_STATUS_SUCCESS
              || grow(&G.dW, &G.capW, (size_t)lw + 1);
    if (!bad) bad = h2d_lower(G.dA, n, A, lda, n) || !sync_ok();
    if (bad) { off("potri: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cusolverDnDpotri(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dW, lw, G.dinfo) != CUSOLVER_STATUS_SUCCESS || !sync_ok()) { off("potri"); leave(); return 0; }
    int hi = 0;
    if (cudaMemcpy(&hi, G.dinfo, sizeof(int), cudaMemcpyDeviceToHost) != cudaSuccess) { off("potri info"); leave(); return 0; }
    if (hi == 0) {
        long long nb = ((long long)n * n + 255) / 256; if (nb > 65535) nb = 65535;
        k_mirror_lower<<<(unsigned)nb, 256, 0, G.st>>>(G.dA, n, n);
        if (cudaGetLastError() != cudaSuccess || !sync_ok()) { off("potri mirror"); leave(); return 0; }
    }
    const double t1 = now();
    if (hi == 0 && (d2h(A, lda, G.dA, n, n, n) || !sync_ok())) { fprintf(stderr, "cuSKY dense offload: potri result copy failed\n"); abort(); }
    tx += now() - t1;
    *info = hi;
    account(K_POTRI, t0, tx, 2.0 * n * n * n / 3.0);
    leave(); return 1;
}
extern "C" int cusky_dn_sytrd(int n, double *A, int lda, double *d, double *e, double *tau, int *info) {
    if (!enter(n >= dn_minn(), 4.0 * n * n * (double)n / 3.0)) return 0;
    const double t0 = now(); double tx = 0;
    int lw = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || grow(&G.dv1, &G.capv, (size_t)3 * n + 3);
    if (!bad) bad = cusolverDnDsytrd_bufferSize(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, G.dv1 + n, G.dv1 + 2 * n, &lw) != CUSOLVER_STATUS_SUCCESS
                    || grow(&G.dW, &G.capW, (size_t)lw + 1);
    if (!bad) bad = h2d_lower(G.dA, n, A, lda, n) || !sync_ok();
    if (bad) { off("sytrd: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cusolverDnDsytrd(G.cs, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, G.dv1 + n, G.dv1 + 2 * n, G.dW, lw, G.dinfo) != CUSOLVER_STATUS_SUCCESS || !sync_ok()) { off("sytrd"); leave(); return 0; }
    const double t1 = now();
    int hi = 0;
    if (cudaMemcpy(&hi, G.dinfo, sizeof(int), cudaMemcpyDeviceToHost) != cudaSuccess || d2h_lower(A, lda, G.dA, n, n)
        || cudaMemcpyAsync(d, G.dv1, sizeof(double) * n, cudaMemcpyDeviceToHost, G.st) != cudaSuccess
        || (n > 1 && cudaMemcpyAsync(e, G.dv1 + n, sizeof(double) * (n - 1), cudaMemcpyDeviceToHost, G.st) != cudaSuccess)
        || (n > 1 && cudaMemcpyAsync(tau, G.dv1 + 2 * n, sizeof(double) * (n - 1), cudaMemcpyDeviceToHost, G.st) != cudaSuccess) || !sync_ok()) {
        fprintf(stderr, "cuSKY dense offload: sytrd result copy failed\n"); abort(); }
    tx += now() - t1;
    *info = hi;
    account(K_SYTRD, t0, tx, 4.0 * n * n * n / 3.0);
    leave(); return 1;
}
extern "C" int cusky_dn_syevd(int n, double *A, int lda, double *w, int *info) {
    if (!enter(n >= dn_minn(), 9.0 * n * n * (double)n)) return 0;
    const double t0 = now(); double tx = 0;
    int lw = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || grow(&G.dv1, &G.capv, (size_t)3 * n + 3);
    if (!bad) bad = cusolverDnDsyevd_bufferSize(G.cs, CUSOLVER_EIG_MODE_VECTOR, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, &lw) != CUSOLVER_STATUS_SUCCESS
                    || grow(&G.dW, &G.capW, (size_t)lw + 1);
    if (!bad) bad = h2d_lower(G.dA, n, A, lda, n) || !sync_ok();
    if (bad) { off("syevd: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cusolverDnDsyevd(G.cs, CUSOLVER_EIG_MODE_VECTOR, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, G.dW, lw, G.dinfo) != CUSOLVER_STATUS_SUCCESS || !sync_ok()) { off("syevd"); leave(); return 0; }
    const double t1 = now();
    int hi = 0;
    if (cudaMemcpy(&hi, G.dinfo, sizeof(int), cudaMemcpyDeviceToHost) != cudaSuccess || d2h(A, lda, G.dA, n, n, n)
        || cudaMemcpyAsync(w, G.dv1, sizeof(double) * n, cudaMemcpyDeviceToHost, G.st) != cudaSuccess || !sync_ok()) {
        fprintf(stderr, "cuSKY dense offload: syevd result copy failed\n"); abort(); }
    tx += now() - t1;
    *info = hi;
    account(K_SYEVD, t0, tx, 9.0 * n * n * n);
    leave(); return 1;
}

/* out = A F C, n x n, A and C in full symmetric storage (BRISK's prod3/prod_pat: Zi F R), by two DGEMMs */
extern "C" int cusky_dn_prod3(int n, const double *A, const double *F, const double *C, double *out) {
    if (!enter(n >= dn_minn(), 4.0 * n * n * (double)n)) return 0;
    const double t0 = now(); double tx = 0;
    const size_t nn = (size_t)n * n;
    int bad = grow(&G.dA, &G.capA, nn) || grow(&G.dB, &G.capB, nn) || grow(&G.dC, &G.capC, nn) || grow(&G.dW, &G.capW, nn);
    const int sameAC = A == C;
    if (!bad) bad = h2d(G.dA, n, A, n, n, n) || h2d(G.dB, n, F, n, n, n) || (!sameAC && h2d(G.dC, n, C, n, n, n)) || !sync_ok();
    if (bad) { off("prod3: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    const double one = 1.0, zero = 0.0;
    if (dn_inject() || cublasDgemm(G.cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, G.dA, n, G.dB, n, &zero, G.dW, n) != CUBLAS_STATUS_SUCCESS
        || cublasDgemm(G.cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, G.dW, n, sameAC ? G.dA : G.dC, n, &zero, G.dB, n) != CUBLAS_STATUS_SUCCESS
        || !sync_ok()) { off("prod3"); leave(); return 0; }
    const double t1 = now();
    if (d2h(out, n, G.dB, n, n, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: prod3 result copy failed\n"); abort(); }
    tx += now() - t1;
    account(K_PROD3, t0, tx, 4.0 * (double)n * n * n);
    leave(); return 1;
}

/* the eigenvalues only (ascending) of the symmetric n x n matrix whose lower triangle is in A (ld n); A is not written
 * (LAPACK's dsyev("N") destroys it: the callers do not read it afterwards) */
extern "C" int cusky_dn_syev_n(int n, const double *A, double *w, int *info) {
    if (!enter(n >= dn_minn(), 4.0 * n * n * (double)n / 3.0)) return 0;
    const double t0 = now(); double tx = 0;
    int lw = 0;
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || grow(&G.dv1, &G.capv, (size_t)3 * n + 3);
    if (!bad) bad = cusolverDnDsyevd_bufferSize(G.cs, CUSOLVER_EIG_MODE_NOVECTOR, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, &lw) != CUSOLVER_STATUS_SUCCESS
                    || grow(&G.dW, &G.capW, (size_t)lw + 1);
    if (!bad) bad = h2d_lower(G.dA, n, A, n, n) || !sync_ok();
    if (bad) { off("syev values: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cusolverDnDsyevd(G.cs, CUSOLVER_EIG_MODE_NOVECTOR, CUBLAS_FILL_MODE_LOWER, n, G.dA, n, G.dv1, G.dW, lw, G.dinfo) != CUSOLVER_STATUS_SUCCESS || !sync_ok()) { off("syev values"); leave(); return 0; }
    const double t1 = now();
    int hi = 0;
    if (cudaMemcpy(&hi, G.dinfo, sizeof(int), cudaMemcpyDeviceToHost) != cudaSuccess
        || cudaMemcpyAsync(w, G.dv1, sizeof(double) * n, cudaMemcpyDeviceToHost, G.st) != cudaSuccess || !sync_ok()) {
        fprintf(stderr, "cuSKY dense offload: syev values copy failed\n"); abort(); }
    tx += now() - t1;
    *info = hi;
    account(K_SYEVN, t0, tx, 4.0 * n * n * n / 3.0);
    leave(); return 1;
}

/* the Lanczos operator of BRISK's step lengths (sdp_maxstep_lam): x -> L^-1 D L^-T x, L lower triangular, D symmetric
 * (lower triangle), both n x n with ld n. begin uploads L and D once (and holds the layer's lock until end); op applies
 * the operator to one vector on the device. Returns 1 when active. */
static int g_lz_on = 0, g_lz_n = 0; static double g_lz_t0 = 0, g_lz_tx = 0; static long g_lz_ops = 0;
static int lz_allowed(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_DENSE_LZ"); v = !(e && atoi(e) == 0); } return v; }
extern "C" int cusky_dn_lz_begin(int n, const double *L, const double *D) {
    if (!lz_allowed() || !enter(n >= dn_minn(), 60.0 * n * (double)n)) return 0;   /* CUSKY_DENSE_LZ=0: BRISK's CPU operator (as b22) */
    const double t0 = now();
    int bad = grow(&G.dA, &G.capA, (size_t)n * n) || grow(&G.dB, &G.capB, (size_t)n * n) || grow(&G.dv1, &G.capv, (size_t)3 * n + 3);
    if (!bad) bad = h2d_lower(G.dA, n, L, n, n) || h2d_lower(G.dB, n, D, n, n) || !sync_ok();
    if (bad) { off("lanczos: device memory or copy"); leave(); return 0; }
    g_lz_on = 1; g_lz_n = n; g_lz_t0 = t0; g_lz_tx = now() - t0; g_lz_ops = 0;
    return 1;
}
static int g_lz_fail = 0;
/* 1 when y = op(x) was computed; 0 after a device failure (b33; until b32 the run aborted): the caller then applies
 * BRISK's CPU operator, which writes all of y from its own copy of x, for this and every later application of this
 * Lanczos run, and the layer goes off at its end */
extern "C" int cusky_dn_lz_op(const double *x, double *y) {
    if (!g_lz_on || g_lz_fail) return 0;
    const int n = g_lz_n; const double one = 1.0, zero = 0.0;
    double *dx = G.dv1, *dy = G.dv1 + n;
    if (dn_inject() || cudaMemcpyAsync(dx, x, sizeof(double) * n, cudaMemcpyHostToDevice, G.st) != cudaSuccess
        || cublasDtrsv(G.cb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_T, CUBLAS_DIAG_NON_UNIT, n, G.dA, n, dx, 1) != CUBLAS_STATUS_SUCCESS
        || cublasDsymv(G.cb, CUBLAS_FILL_MODE_LOWER, n, &one, G.dB, n, dx, 1, &zero, dy, 1) != CUBLAS_STATUS_SUCCESS
        || cublasDtrsv(G.cb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, CUBLAS_DIAG_NON_UNIT, n, G.dA, n, dy, 1) != CUBLAS_STATUS_SUCCESS
        || cudaMemcpyAsync(y, dy, sizeof(double) * n, cudaMemcpyDeviceToHost, G.st) != cudaSuccess || !sync_ok()) {
        (void)cudaGetLastError(); g_lz_fail = 1; return 0; }
    g_lz_ops++;
    return 1;
}
/* C = alpha A A' + beta C (trans "N", A n x k) or alpha A' A + beta C ("T", A k x n), lower triangle only (as BLAS, the
 * upper triangle of C is neither read nor written) */
extern "C" int cusky_dn_syrk(const char *uplo, const char *trans, int n, int k, double alpha, const double *A, int lda,
                             double beta, double *C, int ldc) {
    if (fill(uplo) != CUBLAS_FILL_MODE_LOWER) return 0;
    if (!enter(n >= dn_minn() && k >= 128, (double)n * n * (double)k)) return 0;
    const double t0 = now(); double tx = 0;
    const int ar = op(trans) == CUBLAS_OP_N ? n : k, ac = op(trans) == CUBLAS_OP_N ? k : n;
    int bad = reserve_diag_tiles(n) || grow(&G.dA, &G.capA, (size_t)ar * ac) || grow(&G.dC, &G.capC, (size_t)n * n);
    if (!bad) bad = h2d(G.dA, ar, A, lda, ar, ac) || (beta != 0.0 && h2d_lower(G.dC, n, C, ldc, n)) || !sync_ok();
    if (bad) { off("syrk: device memory or copy"); leave(); return 0; }
    tx += now() - t0;
    if (dn_inject() || cublasDsyrk(G.cb, CUBLAS_FILL_MODE_LOWER, op(trans), n, k, &alpha, G.dA, ar, &beta, G.dC, n) != CUBLAS_STATUS_SUCCESS || !sync_ok()) { off("syrk"); leave(); return 0; }
    const double t1 = now();
    if (d2h_lower(C, ldc, G.dC, n, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: syrk result copy failed\n"); abort(); }
    tx += now() - t1;
    account(K_SYRK, t0, tx, (double)n * n * k);
    leave(); return 1;
}
extern "C" void cusky_dn_lz_end(void) {
    if (!g_lz_on) return;
    const int n = g_lz_n;
    if (g_lz_fail) off("lanczos operator: BRISK's CPU operator");
    else account(K_LZ, g_lz_t0, g_lz_tx, (double)g_lz_ops * 3.0 * n * n);
    g_lz_on = 0; g_lz_fail = 0;
    leave();
}

/* ---- the sparse-Z route (BRISK 5.12: Z kept as a sparse Cholesky factor, X and Z^-1 dense) ----
 * BRISK forms the dense Z^-1 from the sparse factor every iteration (schol_inverse); cusky_zsp_zi uploads that result,
 * tagged with the factor it came from (key = the factor's address, gen = its factorization count). cusky_zsp_prod then
 * computes prod_zsp's out = (Z^-1 Fp R1 + Z^-1 F2p R2)' = (R1 Fp' + R2 F2p') Z^-1 (R1, R2, Z^-1 symmetric in full
 * storage; Fp = F1 on the pattern of Z, read as prod_zsp reads it: Fp(i, k) = F1[i + k n] for k in pattern column i;
 * F2p(i, k) = f2[q] at the same positions) by two or three DGEMMs, where BRISK runs sparse triangular solves with n
 * right-hand sides. A call whose (key, gen) has no uploaded inverse returns 0 and BRISK's sparse solves run.
 * These calls come from BRISK's loops over blocks, possibly inside a parallel region: the lock serializes them. */
#define ZSP_MAX 64
typedef struct { const void *key; long gen; int n, nnz, ld; const int *hcp, *hri; double *dZi; int *dcp, *dri; int *tmap; } ZspEnt;
static ZspEnt g_zs[ZSP_MAX];
static double *g_zfq = NULL; static size_t g_zfq_cap = 0;      /* pinned: the pattern values of F1 and f2 */
static double *g_dfq = NULL; static size_t g_dfq_cap = 0;
static int zsp_on(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_ZSP"); v = e && atoi(e) != 0; } return v; }
/* the device's leading dimension for the n x n operands: n, or n rounded up to a multiple of 32 (CUSKY_ZSP_LDPAD=1) */
static int zsp_ld(int n) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_ZSP_LDPAD"); v = e && atoi(e) != 0; } return v ? (n + 31) / 32 * 32 : n; }
static int zsp_timing(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_ZSP_TIMING"); v = e && atoi(e) != 0; } return v; }
static int zsp_minn(void) { static int v = -1; if (v < 0) { const char *e = getenv("CUSKY_ZSP_MINN"); v = e ? atoi(e) : 1024; if (v < 1) v = 1; } return v; }
/* fl: the call's flops for the cold start (the inverse's upload counts none: it serves later products) */
static int zenter(int n, double fl) {
    if (!zsp_on() || n < zsp_minn()) return 0;
    pthread_mutex_lock(&g_mu);
    if (G.state == 0 && dn_enabled() && !cold_ok(fl)) { pthread_mutex_unlock(&g_mu); return 0; }
    if (!ready()) { pthread_mutex_unlock(&g_mu); return 0; }
    return 1;
}
static ZspEnt *zsp_find(const void *key) { for (int i = 0; i < ZSP_MAX; i++) if (g_zs[i].key == key) return &g_zs[i]; return NULL; }
static void zsp_release(ZspEnt *e) {
    cudaFree(e->dZi); cudaFree(e->dcp); cudaFree(e->dri); free(e->tmap);
    memset(e, 0, sizeof *e);
}
/* T = R1 Fp' (+ R2 F2p'), as prod_zsp / prod_zsp2 form it before the sparse solves, with the same operations in the same
 * order (zero values skipped; f r + g q in one term where both are nonzero): column i of T is the sum over pattern column
 * i of f[q] R1(:, zri[q]) (+ g[q] R2(:, zri[q])). One thread per row r, one grid row per column i. */
__global__ static void k_zsp_t(double *T, const double *__restrict__ R1, const double *__restrict__ f, const double *__restrict__ R2,
                               const double *__restrict__ g, const int *__restrict__ zcp, const int *__restrict__ zri, int n, int ld) {
    const int i = blockIdx.y, r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r >= n) return;
    double t = 0.0;
    const int q0 = zcp[i], q1 = zcp[i + 1];
    if (!g) {
        for (int q = q0; q < q1; q++) { const double fv = f[q]; if (fv == 0) continue; t += fv * R1[r + (size_t)zri[q] * ld]; }
    } else {
        for (int q = q0; q < q1; q++) {
            const double fv = f[q], gv = g[q]; const size_t o = r + (size_t)zri[q] * ld;
            if (fv != 0 && gv != 0) t += fv * R1[o] + gv * R2[o];
            else if (fv != 0) t += fv * R1[o];
            else if (gv != 0) t += gv * R2[o];
        }
    }
    T[r + (size_t)i * ld] = t;
}
/* the pattern on the device (zcp, zri) and, on the host, the map from the entries of column k to their mirror positions
 * in the rows' columns (the gather then reads F column by column) */
static int zsp_pattern(ZspEnt *e, int n, const int *zcp, const int *zri) {
    const int nnz = zcp[n];
    if (e->hcp == zcp && e->hri == zri && e->nnz == nnz && e->dri) return 0;
    cudaFree(e->dcp); cudaFree(e->dri); free(e->tmap); e->dcp = e->dri = NULL; e->tmap = NULL;
    int *tm = (int *)malloc(sizeof(int) * (size_t)(nnz + 1)), *pos = (int *)malloc(sizeof(int) * (size_t)(n + 1));
    if (!tm || !pos) { free(tm); free(pos); return 1; }
    /* tm[q'] for q' in column k (row i = zri[q']): the position q of row k in column i (the pattern is symmetric);
     * columns are sorted, so walking the columns k in order fills each column i's positions in order */
    for (int i = 0; i < n; i++) pos[i] = zcp[i];
    int bad = 0;
    for (int k = 0; k < n && !bad; k++)
        for (int q2 = zcp[k]; q2 < zcp[k + 1]; q2++) {
            const int i = zri[q2], q = pos[i]++;
            if (q >= zcp[i + 1] || zri[q] != k) { bad = 1; break; }
            tm[q2] = q;
        }
    free(pos);
    if (bad) { free(tm); fprintf(stderr, "cuSKY sparse-Z: the pattern is not symmetric; BRISK's sparse solves kept\n"); return 1; }
    if (cudaMalloc((void **)&e->dcp, sizeof(int) * (size_t)(n + 1)) != cudaSuccess || cudaMalloc((void **)&e->dri, sizeof(int) * (size_t)(nnz + 1)) != cudaSuccess
        || cudaMemcpyAsync(e->dcp, zcp, sizeof(int) * (size_t)(n + 1), cudaMemcpyHostToDevice, G.st) != cudaSuccess
        || cudaMemcpyAsync(e->dri, zri, sizeof(int) * (size_t)nnz, cudaMemcpyHostToDevice, G.st) != cudaSuccess || !sync_ok()) {
        (void)cudaGetLastError(); free(tm); cudaFree(e->dcp); cudaFree(e->dri); e->dcp = e->dri = NULL; return 1; }
    e->tmap = tm; e->hcp = zcp; e->hri = zri; e->nnz = nnz;
    return 0;
}
extern "C" int cusky_zsp_zi(const void *key, long gen, int n, const int *zcp, const int *zri, const double *Zi) {
    if (!zenter(n, 0.0)) return 0;
    const double t0 = now();
    ZspEnt *e = zsp_find(key);
    if (!e) e = zsp_find(NULL);
    if (!e) { leave(); return 0; }
    if (e->key != key || e->n != n) { if (e->key) zsp_release(e); e->key = key; e->n = n; }
    e->gen = -1;
    const int ld = zsp_ld(n);
    if (e->dZi && e->ld != ld) { cudaFree(e->dZi); e->dZi = NULL; }
    if (!e->dZi && cudaMalloc((void **)&e->dZi, sizeof(double) * (size_t)ld * n) != cudaSuccess) { (void)cudaGetLastError(); e->dZi = NULL; leave(); return 0; }
    e->ld = ld;
    if (zsp_pattern(e, n, zcp, zri) || h2d(e->dZi, ld, Zi, n, n, n) || !sync_ok()) { (void)cudaGetLastError(); leave(); return 0; }
    e->gen = gen;
    account(K_ZSPZI, t0, now() - t0, 0.0);
    leave(); return 1;
}
extern "C" void cusky_zsp_forget(const void *key) {
    if (!zsp_on() || !key) return;
    pthread_mutex_lock(&g_mu);
    ZspEnt *e = zsp_find(key);
    if (e) zsp_release(e);
    pthread_mutex_unlock(&g_mu);
}
/* fq[tmap[q']] = F[zri[q'] + k n] for q' in column k: fq[q] = F(i, zri[q]) for q in column i (prod_zsp's f) */
static void zsp_gather(const ZspEnt *e, int n, const double *F, double *fq) {
    const int *zcp = e->hcp, *zri = e->hri, *tm = e->tmap;
#ifdef _OPENMP
    #pragma omp parallel for schedule(static) if (n >= 256 && !omp_in_parallel())
#endif
    for (int k = 0; k < n; k++) {
        const double *fk = F + (size_t)k * n;
        for (int q2 = zcp[k]; q2 < zcp[k + 1]; q2++) fq[tm[q2]] = fk[zri[q2]];
    }
}
extern "C" int cusky_zsp_prod(const void *key, long gen, int n, const double *F1, const double *R1, const double *f2,
                              const double *R2, double *out) {
    if (!zenter(n, 2.0 * n * n * (double)n)) return 0;
    ZspEnt *e = zsp_find(key);
    if (!e || e->gen != gen || e->gen < 0 || e->n != n || !e->dZi || !e->dri) { leave(); return 0; }
    const double t0 = now(); double tx = 0;
    const int ld = e->ld, tm = zsp_timing();
    const size_t nn = (size_t)ld * n, nz = (size_t)e->nnz;
    const int two = f2 != NULL && R2 != NULL;
    const size_t nv = (two ? 2 : 1) * nz + 1;
    int bad = grow(&G.dA, &G.capA, nn) || grow(&G.dB, &G.capB, nn) || grow(&G.dC, &G.capC, nn) || grow(&G.dW, &G.capW, nn)
              || grow(&g_dfq, &g_dfq_cap, nv);
    if (!bad && g_zfq_cap < nv) {
        cudaFreeHost(g_zfq); g_zfq = NULL; g_zfq_cap = 0;
        if (cudaHostAlloc((void **)&g_zfq, sizeof(double) * nv, cudaHostAllocDefault) != cudaSuccess) { (void)cudaGetLastError(); g_zfq = NULL; bad = 1; }
        else g_zfq_cap = nv;
    }
    if (bad) { off("sparse-Z products: device memory"); leave(); return 0; }
    zsp_gather(e, n, F1, g_zfq);
    if (two) memcpy(g_zfq + nz, f2, sizeof(double) * nz);
    const double tg = now();
    bad = cudaMemcpyAsync(g_dfq, g_zfq, sizeof(double) * (two ? 2 : 1) * nz, cudaMemcpyHostToDevice, G.st) != cudaSuccess
          || h2d(G.dB, ld, R1, n, n, n) || (two && h2d(G.dA, ld, R2, n, n, n)) || !sync_ok();
    if (bad) { off("sparse-Z products: copy"); leave(); return 0; }
    const double tu = now();
    tx += tu - t0;
    /* T (dC) = R1 Fp' (+ R2 F2p'), then out (dW) = T Z^-1 */
    dim3 grid((unsigned)((n + 127) / 128), (unsigned)n);
    k_zsp_t<<<grid, 128, 0, G.st>>>(G.dC, G.dB, g_dfq, two ? G.dA : NULL, two ? g_dfq + nz : NULL, e->dcp, e->dri, n, ld);
    double tk = tu;
    if (tm) { bad = !sync_ok(); tk = now(); }
    const double one = 1.0, zero = 0.0;
    bad = bad || dn_inject() || cudaGetLastError() != cudaSuccess
          || cublasDgemm(G.cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, G.dC, ld, e->dZi, ld, &zero, G.dW, ld) != CUBLAS_STATUS_SUCCESS || !sync_ok();
    if (bad) { off("sparse-Z products"); leave(); return 0; }
    const double t2 = now();
    if (d2h(out, n, G.dW, ld, n, n) || !sync_ok()) { fprintf(stderr, "cuSKY dense offload: sparse-Z product copy failed\n"); abort(); }
    tx += now() - t2;
    if (tm) { g_zst[0] += tg - t0; g_zst[1] += tu - tg; g_zst[2] += tk - tu; g_zst[3] += t2 - tk; g_zst[4] += now() - t2; g_zst[5] += 1; }
    account(K_ZSP, t0, tx, 2.0 * (double)n * n * n + 2.0 * (double)nz * n * (two ? 2 : 1));
    leave(); return 1;
}
