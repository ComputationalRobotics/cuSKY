/* cuSKY stage 3 prototype: see cusky_asm.h */
#include "cusky_gpu.h"
#include "cusky_asm.h"
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <vector>
#include <algorithm>
#ifdef _OPENMP
#include <omp.h>
#endif

#define CK(call) do { cudaError_t e_ = (call); if (e_ != cudaSuccess) { fprintf(stderr, "cuSKY asm: CUDA error %s at %s:%d\n", cudaGetErrorString(e_), __FILE__, __LINE__); return; } } while (0)
/* (a handled failure clears CUDA's last-error state: the dense backend treats a pending error as fatal) */
#define CKI(call) do { cudaError_t e_ = (call); if (e_ != cudaSuccess) { (void)cudaGetLastError(); fprintf(stderr, "cuSKY asm: CUDA error %s at %s:%d\n", cudaGetErrorString(e_), __FILE__, __LINE__); return 1; } } while (0)
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

typedef struct { int ok, n, ns, maxnr, nlight, nheavy, light_nr, maxnr_heavy, HB, lglob; int *light, *heavy, *hbat; int nbat; int *hbat_h, *heavy_h, *roff_h, *hamin_h; int *con, *foff, *fr, *fc, *eq, *roff, *rows; double *fv; long long tsize; unsigned char *hflag;
                 /* dense constraints (BRISK's phase 2): ids, the n x n copies, chunk of G_a held at once, low-rank forms */
                 int nd, dchunk; int *dcon; double *dAd; int *drk_h; long long *woff_h; double *dWr, *dSr; } BlkDev;
/* LP block: the pairs grouped by entry of M (key = i + j m, i >= j), segment offsets, variable and weight v_a v_b per pair */
typedef struct { int ok, n; long long npairs, nu; long long *key, *seg; int *pv; double *w, *dd, *hd; } LpDev;
struct CuskyAsm {
    int m, nblk, ext, dev; double *dM; cudaStream_t st; cublasHandle_t cb;
    double *dL, *dTp, *dY, *dYt; size_t l_cap, tp_cap, y_cap;   /* heavy route: padded X columns, padded T rows, products (and interleaved) */
    BlkDev *b;
    double *dX, *dZ; size_t xz_cap;
    double *dT; long long t_cap;
    LpDev *lp;
    double *dG, *dWk, *dMdd; size_t g_cap, wk_cap, mdd_cap;   /* dense constraints: G_a chunk, work, dense-dense products */
};

/* b32: tells the dense offload layer (cusky_dn.cu) that CUDA runs in this process (its cold start then ends); weak:
 * test_backend links this file alone */
extern "C" void cusky_cuda_warm(void) __attribute__((weak));
static void mark_warm(void) { if (cusky_cuda_warm) cusky_cuda_warm(); }
extern "C" CuskyAsm *cusky_asm_create(int m, int nblk) {
    if (!cusky_gpu_enabled()) return NULL;
    CuskyAsm *A = (CuskyAsm *)calloc(1, sizeof(CuskyAsm));
    A->m = m; A->nblk = nblk;
    A->b = (BlkDev *)calloc(nblk, sizeof(BlkDev)); A->lp = (LpDev *)calloc(nblk, sizeof(LpDev));
    if (cudaStreamCreateWithFlags(&A->st, cudaStreamNonBlocking) != cudaSuccess || cudaMalloc((void **)&A->dM, sizeof(double) * (size_t)m * m) != cudaSuccess) {
        fprintf(stderr, "cuSKY asm: no device room for M (m = %d)\n", m); free(A->b); free(A->lp); free(A); return NULL;
    }
    cublasCreate(&A->cb); cublasSetStream(A->cb, A->st); cublasSetMathMode(A->cb, CUBLAS_DEFAULT_MATH); cublasSetAtomicsMode(A->cb, CUBLAS_ATOMICS_NOT_ALLOWED);
    mark_warm();
    return A;
}
/* the same, assembling into an external device array (the dense backend's, leading dimension m) on device dev */
extern "C" CuskyAsm *cusky_asm_create_ext(int m, int nblk, double *dM, int dev) {
    if (!cusky_gpu_enabled()) return NULL;
    cudaSetDevice(dev);
    CuskyAsm *A = (CuskyAsm *)calloc(1, sizeof(CuskyAsm));
    A->m = m; A->nblk = nblk; A->dM = dM; A->ext = 1; A->dev = dev;
    A->b = (BlkDev *)calloc(nblk, sizeof(BlkDev)); A->lp = (LpDev *)calloc(nblk, sizeof(LpDev));
    if (cudaStreamCreateWithFlags(&A->st, cudaStreamNonBlocking) != cudaSuccess) { free(A->b); free(A->lp); free(A); return NULL; }
    cublasCreate(&A->cb); cublasSetStream(A->cb, A->st); cublasSetMathMode(A->cb, CUBLAS_DEFAULT_MATH); cublasSetAtomicsMode(A->cb, CUBLAS_ATOMICS_NOT_ALLOWED);
    mark_warm();
    return A;
}
extern "C" void cusky_asm_destroy(CuskyAsm *A) {
    if (!A) return;
    for (int k = 0; k < A->nblk; k++) { BlkDev *B = &A->b[k]; cudaFree(B->con); cudaFree(B->foff); cudaFree(B->fr); cudaFree(B->fc); cudaFree(B->eq); cudaFree(B->roff); cudaFree(B->rows); cudaFree(B->fv);
        cudaFree(B->light); cudaFree(B->heavy); cudaFree(B->hbat); cudaFree(B->hflag); B->hflag = NULL; free(B->hbat_h); free(B->heavy_h); free(B->roff_h); free(B->hamin_h);
        cudaFree(B->dcon); cudaFree(B->dAd); cudaFree(B->dWr); cudaFree(B->dSr); free(B->drk_h); free(B->woff_h);
        LpDev *L = &A->lp[k]; cudaFree(L->key); cudaFree(L->seg); cudaFree(L->pv); cudaFree(L->w); cudaFree(L->dd); free(L->hd); }
    cudaFree(A->dG); cudaFree(A->dWk); cudaFree(A->dMdd);
    if (!A->ext) cudaFree(A->dM);
    cudaFree(A->dX); cudaFree(A->dZ); cudaFree(A->dT); cudaFree(A->dL); cudaFree(A->dTp); cudaFree(A->dY); cudaFree(A->dYt);
    if (A->cb) cublasDestroy(A->cb);
    cudaStreamDestroy(A->st); free(A->b); free(A->lp); free(A);
}
extern "C" int cusky_asm_has_block(const CuskyAsm *A, int k) { return A->b[k].ok; }
extern "C" int cusky_asm_has_lp(const CuskyAsm *A, int k) { return A->lp[k].ok; }

template <typename T> static int up(T **d, const T *h, size_t n, cudaStream_t st) {
    if (cudaMalloc((void **)d, sizeof(T) * (n ? n : 1)) != cudaSuccess) { *d = NULL; (void)cudaGetLastError(); return 1; }
    if (n && cudaMemcpyAsync(*d, h, sizeof(T) * n, cudaMemcpyHostToDevice, st) != cudaSuccess) { (void)cudaGetLastError(); return 1; }
    return 0;
}
extern "C" int cusky_asm_block_data(CuskyAsm *A, int k, int n, int ns, const int *con, const int *foff, const int *fr, const int *fc,
                                    const double *fv, const int *eq, const int *roff, const int *rows) {
    if (A->ext) cudaSetDevice(A->dev);
    BlkDev *B = &A->b[k];
    const int fe = foff[ns], nr = roff[ns];
    if (up(&B->con, con, ns, A->st) || up(&B->foff, foff, ns + 1, A->st) || up(&B->fr, fr, fe, A->st) || up(&B->fc, fc, fe, A->st)
        || up(&B->eq, eq, fe, A->st) || up(&B->fv, fv, fe, A->st) || up(&B->roff, roff, ns + 1, A->st) || up(&B->rows, rows, nr, A->st)) return 1;
    CKI(cudaStreamSynchronize(A->st));
    B->n = n; B->ns = ns; B->tsize = (long long)nr * n; B->ok = 1;
    B->maxnr = 0; for (int a = 0; a < ns; a++) if (roff[a + 1] - roff[a] > B->maxnr) B->maxnr = roff[a + 1] - roff[a];
    {   /* light constraints: X[:, R_a] and T_a fit in shared memory together (and nr_a <= 16); heavy: the GEMM route,
         * sorted by row count and cut into batches of HB with similar counts (the order of the a's is free: each pair
         * (a, b >= a) is computed from a) */
        int dev = 0, smax = 0; cudaGetDevice(&dev); cudaDeviceGetAttribute(&smax, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev);
        /* light only while its staging (2 nr n doubles) stays within CUSKY_ASM_LIGHTSM bytes (default 24 KB: several blocks
         * per SM; one constraint row always, where it fits at all), at most CUSKY_ASM_LIGHTNR rows (16) */
        const char *e = getenv("CUSKY_ASM_LIGHTNR"); int lnr = e ? atoi(e) : 16;
        const char *els = getenv("CUSKY_ASM_LIGHTSM"); const double lsm = els ? atof(els) : 24576.0;
        int occ = (int)(lsm / (16.0 * n)); if (occ < 1) occ = 1; if (occ < lnr) lnr = occ;
        const int fit = (int)(smax / (16.0 * n)); if (fit < lnr) lnr = fit;
        /* a large block (n > CUSKY_ASM_HEAVYMAXN, 2048): the light constraints read X[:, R_a] and T_a from global memory
         * (k_pairs_light_g), up to CUSKY_ASM_LIGHTNR rows; only constraints with more rows take the GEMM route */
        const char *ex = getenv("CUSKY_ASM_HEAVYMAXN"); const int hmax = ex ? atoi(ex) : 2048;
        const int big = n > hmax;
        if (big) lnr = e ? atoi(e) : 16;
        B->light_nr = lnr; B->lglob = big;
        int *li = (int *)malloc(sizeof(int) * (ns + 1)), *hi = (int *)malloc(sizeof(int) * (ns + 1)); int nl = 0, nh = 0;
        for (int a = 0; a < ns; a++) { if (roff[a + 1] - roff[a] <= lnr) li[nl++] = a; else hi[nh++] = a; }
        /* heavy by row count (insertion sort on the counts; nh is at most a few thousand) */
        for (int i = 1; i < nh; i++) { const int v = hi[i], kv = roff[v + 1] - roff[v]; int j = i - 1;
            while (j >= 0 && roff[hi[j] + 1] - roff[hi[j]] > kv) { hi[j + 1] = hi[j]; j--; } hi[j + 1] = v; }
        const char *eb = getenv("CUSKY_ASM_HB"); int HB = eb ? atoi(eb) : 64;
        if (nh) {   /* at most CUSKY_ASM_HBYTES (default 4e9) for a batch's padded columns, rows and two product copies */
            const double K0 = roff[hi[nh - 1] + 1] - roff[hi[nh - 1]];
            const char *eh = getenv("CUSKY_ASM_HBYTES"); const double budget = eh ? atof(eh) : 4e9;
            const double per = 8.0 * (2.0 * n * K0 + 2.0 * (double)n * n);
            int cap = (int)(budget / per); if (cap < 1) cap = 1;
            if (HB > cap) HB = cap;
            if (HB > nh) HB = nh;                                   /* (one batch either way: only the buffers shrink) */
        }
        int nbat = (nh + HB - 1) / HB; int *hb = (int *)malloc(sizeof(int) * (nbat + 1));
        for (int q = 0; q <= nbat; q++) hb[q] = q * HB < nh ? q * HB : nh;
        {   /* many-row constraints in a large block: the GEMM route forms an n x n product per constraint; past
             * CUSKY_ASM_BIGHEAVY (default 64 * 4096^2) product entries an assembly the block stays with BRISK */
            const char *eg = getenv("CUSKY_ASM_BIGHEAVY"); const double cap = eg ? atof(eg) : 64.0 * 4096.0 * 4096.0;
            if (big && (double)nh * n * n > cap) { free(li); free(hi); free(hb); B->ok = 0; return 3; }
        }
        B->nlight = nl; B->nheavy = nh; B->nbat = nbat;
        B->maxnr_heavy = nh ? roff[hi[nh - 1] + 1] - roff[hi[nh - 1]] : 0;
        if (up(&B->light, li, nl, A->st) || up(&B->heavy, hi, nh, A->st) || up(&B->hbat, hb, nbat + 1, A->st)) { free(li); free(hi); free(hb); return 1; }
        if (big && nh) {   /* a large block: the pairs of a light and a heavy constraint come from the heavy one's product */
            unsigned char *hf = (unsigned char *)calloc((size_t)ns + 1, 1);
            for (int i = 0; i < nh; i++) hf[hi[i]] = 1;
            cudaFree(B->hflag); B->hflag = NULL;
            const int bad = cudaMalloc((void **)&B->hflag, (size_t)ns + 1) != cudaSuccess
                            || cudaMemcpyAsync(B->hflag, hf, (size_t)ns + 1, cudaMemcpyHostToDevice, A->st) != cudaSuccess
                            || cudaStreamSynchronize(A->st) != cudaSuccess;
            free(hf);
            if (bad) { (void)cudaGetLastError(); free(li); free(hi); free(hb); return 1; }
        }
        CKI(cudaStreamSynchronize(A->st));
        /* the host copy of the batches (their sizes and row counts) is kept for the launches */
        B->hbat_h = hb; B->heavy_h = hi; B->roff_h = (int *)malloc(sizeof(int) * (ns + 1)); memcpy(B->roff_h, roff, sizeof(int) * (ns + 1));
        const size_t K = B->maxnr_heavy;
        const size_t needL = (size_t)HB * n * K, needT = (size_t)HB * K * n, needY = (size_t)HB * n * n;
        if (nh && needL > A->l_cap) { cudaFree(A->dL); A->l_cap = needL; CKI(cudaMalloc((void **)&A->dL, sizeof(double) * needL)); }
        if (nh && needT > A->tp_cap) { cudaFree(A->dTp); A->tp_cap = needT; CKI(cudaMalloc((void **)&A->dTp, sizeof(double) * needT)); }
        if (nh && needY > A->y_cap) { cudaFree(A->dY); cudaFree(A->dYt); A->y_cap = needY; CKI(cudaMalloc((void **)&A->dY, sizeof(double) * needY)); CKI(cudaMalloc((void **)&A->dYt, sizeof(double) * needY)); }
        B->hamin_h = (int *)malloc(sizeof(int) * (nbat + 1));
        for (int q = 0; q < nbat; q++) { int mn = ns; for (int i = hb[q]; i < hb[q + 1]; i++) if (hi[i] < mn) mn = hi[i]; B->hamin_h[q] = mn; }
        B->HB = HB;
        if (getenv("CUSKY_VERBOSE")) {
            long long snr = roff[ns]; int mxl = 0; for (int i = 0; i < nl; i++) { const int r = roff[li[i] + 1] - roff[li[i]]; if (r > mxl) mxl = r; }
            printf("   [cuSKY GPU assembly: block %d (n %d): %d sparse constraints, %d entries, %lld rows in all; light (rows <= %d) %d, heavy %d (rows %d to %d) in %d batches of %d]\n",
                   k, n, ns, foff[ns], snr, lnr, nl, nh, nh ? roff[hi[0] + 1] - roff[hi[0]] : 0, B->maxnr_heavy, nbat, HB);
            (void)mxl;
        }
        free(li);
    }
    if ((size_t)n * n > A->xz_cap) { cudaFree(A->dX); cudaFree(A->dZ); A->xz_cap = (size_t)n * n;
        CKI(cudaMalloc((void **)&A->dX, sizeof(double) * A->xz_cap)); CKI(cudaMalloc((void **)&A->dZ, sizeof(double) * A->xz_cap)); }
    if (B->tsize > A->t_cap) { cudaFree(A->dT); A->t_cap = B->tsize; CKI(cudaMalloc((void **)&A->dT, sizeof(double) * (size_t)A->t_cap)); }
    return 0;
}
/* ---- dense constraints of an SDP block (BRISK's phase 2) ---- */
extern "C" int cusky_asm_dense_data(CuskyAsm *A, int k, int nd, const int *dcon, const double *Ad, const int *drk,
                                    const double *const *drW, const double *const *drS) {
    if (A->ext) cudaSetDevice(A->dev);
    BlkDev *B = &A->b[k];
    if (!B->ok || nd <= 0 || !Ad) return 1;
    const int n = B->n; const size_t n2 = (size_t)n * n;
    if (up(&B->dcon, dcon, nd, A->st) || up(&B->dAd, Ad, (size_t)nd * n2, A->st)) return 1;
    if (drk) {
        long long R = 0; B->drk_h = (int *)malloc(sizeof(int) * nd); B->woff_h = (long long *)malloc(sizeof(long long) * (nd + 1));
        for (int a = 0; a < nd; a++) { B->drk_h[a] = drk[a] > 0 ? drk[a] : 0; B->woff_h[a] = R; R += B->drk_h[a]; }
        B->woff_h[nd] = R;
        if (R > 0) {
            double *W = (double *)malloc(sizeof(double) * (size_t)R * n), *S = (double *)malloc(sizeof(double) * R);
            for (int a = 0; a < nd; a++) if (B->drk_h[a] > 0) {
                memcpy(W + (size_t)B->woff_h[a] * n, drW[a], sizeof(double) * (size_t)B->drk_h[a] * n);
                memcpy(S + B->woff_h[a], drS[a], sizeof(double) * B->drk_h[a]);
            }
            const int bad = up(&B->dWr, W, (size_t)R * n, A->st) || up(&B->dSr, S, (size_t)R, A->st);
            CKI(cudaStreamSynchronize(A->st));
            free(W); free(S);
            if (bad) return 1;
        }
    }
    CKI(cudaStreamSynchronize(A->st));
    /* G_a for a chunk of dense constraints at once: at most CUSKY_ASM_GBYTES (default 2e9) bytes, at least one */
    const char *e = getenv("CUSKY_ASM_GBYTES"); const double gb = e ? atof(e) : 2e9;
    int ch = (int)(gb / (8.0 * n2)); if (ch < 1) ch = 1; if (ch > nd) ch = nd;
    B->dchunk = ch; B->nd = nd;
    if ((size_t)ch * n2 > A->g_cap) { cudaFree(A->dG); A->g_cap = (size_t)ch * n2; CKI(cudaMalloc((void **)&A->dG, sizeof(double) * A->g_cap)); }
    if (n2 > A->wk_cap) { cudaFree(A->dWk); A->wk_cap = n2; CKI(cudaMalloc((void **)&A->dWk, sizeof(double) * A->wk_cap)); }
    if ((size_t)nd * ch > A->mdd_cap) { cudaFree(A->dMdd); A->mdd_cap = (size_t)nd * ch; CKI(cudaMalloc((void **)&A->dMdd, sizeof(double) * A->mdd_cap)); }
    return 0;
}

/* ---- LP blocks ---- */
struct LpPair { long long key; int p; double w; };
extern "C" int cusky_asm_lp_data(CuskyAsm *A, int k, int n, const int *lp_ptr, const int *lp_con, const double *lp_val, long long *npairs) {
    if (A->ext) cudaSetDevice(A->dev);
    LpDev *L = &A->lp[k];
    const long long m = A->m;
    long long P = 0;
    for (int p = 0; p < n; p++) { const long long d = lp_ptr[p + 1] - lp_ptr[p]; P += d * (d + 1) / 2; }
    if (npairs) *npairs = P;
    const char *e = getenv("CUSKY_ASM_LPMAX"); const double cap = e ? atof(e) : 2e8;
    if ((double)P > cap) return 2;
    std::vector<LpPair> v; v.reserve((size_t)P);
    for (int p = 0; p < n; p++)
        for (int a = lp_ptr[p]; a < lp_ptr[p + 1]; a++)
            for (int b = a; b < lp_ptr[p + 1]; b++) {
                const long long ca = lp_con[a], cb = lp_con[b];
                const long long i = ca > cb ? ca : cb, j = ca > cb ? cb : ca;
                v.push_back({ i + j * m, p, lp_val[a] * lp_val[b] });
            }
    std::stable_sort(v.begin(), v.end(), [](const LpPair &x, const LpPair &y) { return x.key < y.key; });
    std::vector<long long> key, seg; std::vector<int> pv((size_t)P + 1); std::vector<double> w((size_t)P + 1);
    for (long long t = 0; t < P; t++) {
        if (t == 0 || v[t].key != v[t - 1].key) { key.push_back(v[t].key); seg.push_back(t); }
        pv[t] = v[t].p; w[t] = v[t].w;
    }
    seg.push_back(P);
    std::vector<LpPair>().swap(v);
    L->n = n; L->npairs = P; L->nu = (long long)key.size();
    if (up(&L->key, key.data(), key.size(), A->st) || up(&L->seg, seg.data(), seg.size(), A->st) || up(&L->pv, pv.data(), (size_t)P, A->st)
        || up(&L->w, w.data(), (size_t)P, A->st) || cudaMalloc((void **)&L->dd, sizeof(double) * (n ? n : 1)) != cudaSuccess) return 1;
    CKI(cudaStreamSynchronize(A->st));
    L->hd = (double *)malloc(sizeof(double) * (n ? n : 1));
    L->ok = 1;
    return 0;
}
/* M[key[u]] += sum over the entry's pairs of w_t d_{p_t}, in the stored order: one thread per entry */
__global__ void k_lp(double *M, const long long *__restrict__ key, const long long *__restrict__ seg, const int *__restrict__ pv,
                     const double *__restrict__ w, const double *__restrict__ d, long long nu) {
    for (long long u = blockIdx.x * (long long)blockDim.x + threadIdx.x; u < nu; u += (long long)gridDim.x * blockDim.x) {
        double acc = 0.0;
        for (long long t = seg[u]; t < seg[u + 1]; t++) acc += w[t] * d[pv[t]];
        M[key[u]] += acc;
    }
}
/* hardening test (b33): CUSKY_ASM_INJECT=k makes the k-th block or LP assembly of the run (counted from 1) report a
 * device failure before it starts; the solver then takes BRISK's CPU assembly (tools/apply_asm_hooks.py) */
static int asm_inject(void) {
    static long left = -2;
    if (left == -2) { const char *e = getenv("CUSKY_ASM_INJECT"); left = e ? atol(e) : -1; }
    if (left <= 0) return 0;
    if (--left == 0) { fprintf(stderr, "cuSKY asm: injected device failure (CUSKY_ASM_INJECT)\n"); return 1; }
    return 0;
}
extern "C" int cusky_asm_lp(CuskyAsm *A, int k, const double *x, const double *zi, double *t_upload, double *t_kernels) {
    LpDev *L = &A->lp[k];
    if (!L->ok) return 0;
    if (asm_inject()) return 1;
    if (A->ext) cudaSetDevice(A->dev);
    const double t0 = now();
    for (int p = 0; p < L->n; p++) L->hd[p] = x[p] * zi[p];
    CKI(cudaMemcpyAsync(L->dd, L->hd, sizeof(double) * (L->n ? L->n : 1), cudaMemcpyHostToDevice, A->st));
    CKI(cudaStreamSynchronize(A->st));
    const double t1 = now();
    if (L->nu > 0) {
        const long long nb = (L->nu + 255) / 256;
        k_lp<<<(unsigned)(nb < 65535 ? nb : 65535), 256, 0, A->st>>>(A->dM, L->key, L->seg, L->pv, L->w, L->dd, L->nu);
    }
    CKI(cudaGetLastError());
    CKI(cudaStreamSynchronize(A->st));
    *t_upload += t1 - t0; *t_kernels += now() - t1;
    return 0;
}

extern "C" int cusky_asm_zero(CuskyAsm *A) {
    if (A->ext) cudaSetDevice(A->dev);
    if (cudaMemsetAsync(A->dM, 0, sizeof(double) * (size_t)A->m * A->m, A->st) != cudaSuccess || cudaStreamSynchronize(A->st) != cudaSuccess) {
        (void)cudaGetLastError(); fprintf(stderr, "cuSKY asm: CUDA error zeroing M\n"); return 1; }
    return 0;
}

/* T_a[q, l] = sum over entries e of A_a with row R_a(q) of v_e Z^-1[c_e, l] (Z^-1 symmetric: column c_e) */
/* grid (constraint a, chunk of blockDim.x columns l): each thread owns one l of its chunk, zeroes T_a[:, l], then adds
 * the entries in order (the same operations per element as one block per constraint: a constraint with many entries
 * no longer runs on one block) */
__global__ void k_rows(double *T, const double *__restrict__ Zi, int n, const int *__restrict__ foff, const int *__restrict__ fc,
                       const int *__restrict__ eq, const double *__restrict__ fv, const int *__restrict__ roff) {
    const int a = blockIdx.x, l = blockIdx.y * blockDim.x + threadIdx.x;
    if (l >= n) return;
    double *Ta = T + (long long)roff[a] * n;
    const int nra = roff[a + 1] - roff[a];
    for (int q = 0; q < nra; q++) Ta[(long long)q * n + l] = 0.0;
    for (int e = foff[a]; e < foff[a + 1]; e++) {
        const double v = fv[e]; const double *zc = Zi + (long long)fc[e] * n; double *tq = Ta + (long long)eq[e] * n;
        tq[l] += v * zc[l];
    }
}
/* M[max(t,u), min(t,u)] += sum_{f in A_b} v_f sum_q X[r_f, R_a(q)] T_a[q, c_f], for every b >= a: one warp per b */
__global__ void k_pairs(double *M, int m, const double *__restrict__ X, const double *__restrict__ T, int n, int ns,
                        const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                        const double *__restrict__ fv, const int *__restrict__ roff, const int *__restrict__ rows) {
    const int a = blockIdx.x, lane = threadIdx.x & 31, warp = threadIdx.x >> 5, nw = blockDim.x >> 5;
    const int r0 = roff[a], nra = roff[a + 1] - r0;
    const double *Ta = T + (long long)r0 * n;
    const int t = con[a];
    for (int b = a + warp; b < ns; b += nw) {
        double acc = 0.0;
        for (int f = foff[b] + lane; f < foff[b + 1]; f += 32) {
            const int r = fr[f], c = fc[f];
            double s = 0.0;
            for (int q = 0; q < nra; q++) s += X[r + (long long)rows[r0 + q] * n] * Ta[(long long)q * n + c];
            acc += fv[f] * s;
        }
        for (int o = 16; o > 0; o >>= 1) acc += __shfl_down_sync(0xffffffffu, acc, o);
        if (lane == 0) {
            const int u = con[b]; const int i = t > u ? t : u, j = t > u ? u : t;
            M[i + (long long)j * m] += acc;
        }
    }
}


/* the same sums, one thread per later constraint b, with X[:, R_a] (nr_a columns) and T_a staged in shared memory */
__global__ void k_pairs_sm(double *M, int m, const double *__restrict__ X, const double *__restrict__ T, int n, int ns,
                           const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                           const double *__restrict__ fv, const int *__restrict__ roff, const int *__restrict__ rows) {
    extern __shared__ double sm[];
    const int a = blockIdx.x;
    const int r0 = roff[a], nra = roff[a + 1] - r0;
    double *sX = sm, *sT = sm + (long long)nra * n;
    const double *Ta = T + (long long)r0 * n;
    for (int idx = threadIdx.x; idx < nra * n; idx += blockDim.x) {
        const int q = idx / n, r = idx - q * n;
        sX[idx] = X[r + (long long)rows[r0 + q] * n];
        sT[idx] = Ta[idx];
    }
    __syncthreads();
    const int t = con[a];
    for (int b = a + threadIdx.x; b < ns; b += blockDim.x) {
        double acc = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) {
            const int r = fr[f], c = fc[f];
            double s = 0.0;
            for (int q = 0; q < nra; q++) s += sX[q * n + r] * sT[q * n + c];
            acc += fv[f] * s;
        }
        const int u = con[b]; const int i = t > u ? t : u, j = t > u ? u : t;
        M[i + (long long)j * m] += acc;
    }
}

/* light constraints (index list): as k_pairs_sm, a = light[blockIdx.x] */
__global__ void k_pairs_light(double *M, int m, const double *__restrict__ X, const double *__restrict__ T, int n, int ns, const int *__restrict__ list,
                              const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                              const double *__restrict__ fv, const int *__restrict__ roff, const int *__restrict__ rows) {
    extern __shared__ double sm[];
    const int a = list[blockIdx.x];
    const int r0 = roff[a], nra = roff[a + 1] - r0;
    double *sX = sm, *sT = sm + (long long)nra * n;
    const double *Ta = T + (long long)r0 * n;
    for (int idx = threadIdx.x; idx < nra * n; idx += blockDim.x) {
        const int q = idx / n, r = idx - q * n;
        sX[idx] = X[r + (long long)rows[r0 + q] * n];
        sT[idx] = Ta[idx];
    }
    __syncthreads();
    const int t = con[a];
    for (int b = a + threadIdx.x; b < ns; b += blockDim.x) {
        double acc = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) {
            const int r = fr[f], c = fc[f];
            double s = 0.0;
            for (int q = 0; q < nra; q++) s += sX[q * n + r] * sT[q * n + c];
            acc += fv[f] * s;
        }
        const int u = con[b]; const int i = t > u ? t : u, j = t > u ? u : t;
        M[i + (long long)j * m] += acc;
    }
}
/* light constraints of a large block (X[:, R_a] and T_a do not fit in shared memory): as k_pairs_light, reading them from
 * global memory (the same sums in the same order) */
__global__ void k_pairs_light_g(double *M, int m, const double *__restrict__ X, const double *__restrict__ T, int n, int ns, const int *__restrict__ list,
                                const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                                const double *__restrict__ fv, const int *__restrict__ roff, const int *__restrict__ rows,
                                const unsigned char *__restrict__ hflag) {
    const int a = list[blockIdx.x];
    const int r0 = roff[a], nra = roff[a + 1] - r0;
    const double *Ta = T + (long long)r0 * n;
    const int t = con[a];
    for (int b = a + threadIdx.x; b < ns; b += blockDim.x) {
        if (hflag && hflag[b]) continue;                 /* (from the heavy constraint's product) */
        double acc = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) {
            const int r = fr[f], c = fc[f];
            double s = 0.0;
            for (int q = 0; q < nra; q++) s += X[r + (long long)rows[r0 + q] * n] * Ta[(long long)q * n + c];
            acc += fv[f] * s;
        }
        const int u = con[b]; const int i = t > u ? t : u, j = t > u ? u : t;
        M[i + (long long)j * m] += acc;
    }
}
/* heavy batch: L_i = X[:, R_a] (n x K, zero columns past nr_a) and Tp_i = T_a (K x n, zero rows past nr_a), a = heavy[h0 + i] */
__global__ void k_heavy_pack(double *L, double *Tp, const double *__restrict__ X, const double *__restrict__ T, int n, int K,
                             const int *__restrict__ heavy, int h0, const int *__restrict__ roff, const int *__restrict__ rows) {
    const int i = blockIdx.y, a = heavy[h0 + i];
    const int r0 = roff[a], nra = roff[a + 1] - r0;
    double *Li = L + (long long)i * n * K, *Ti = Tp + (long long)i * K * n;
    for (long long idx = blockIdx.x * (long long)blockDim.x + threadIdx.x; idx < (long long)n * K; idx += (long long)gridDim.x * blockDim.x) {
        const int q = (int)(idx / n), r = (int)(idx - (long long)q * n);           /* L column-major n x K: L[r + q n] */
        Li[idx] = q < nra ? X[r + (long long)rows[r0 + q] * n] : 0.0;
        const int qq = (int)(idx % K), c = (int)(idx / K);                        /* Tp column-major K x n: Tp[qq + c K] */
        Ti[idx] = qq < nra ? T[(long long)(r0 + qq) * n + c] : 0.0;
    }
}
/* heavy batch: M[t, u] += sum_{f in A_b} v_f Y_i[r_f, c_f] for every b >= a, a = heavy[h0 + blockIdx.x] */
__global__ void k_heavy_gather(double *M, int m, const double *__restrict__ Y, int n, int ns, const int *__restrict__ heavy, int h0,
                               const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                               const double *__restrict__ fv, const unsigned char *__restrict__ hflag) {
    const int i = blockIdx.y, a = heavy[h0 + i];
    const double *Yi = Y + (long long)i * n * n;
    const int t = con[a];
    /* hflag (a large block): also the light b before a */
    for (int b = (hflag ? 0 : a) + blockIdx.x * blockDim.x + threadIdx.x; b < ns; b += gridDim.x * blockDim.x) {
        if (b < a && hflag[b]) continue;
        double acc = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) acc += fv[f] * Yi[fr[f] + (long long)fc[f] * n];
        const int u = con[b]; const int ii = t > u ? t : u, j = t > u ? u : t;
        M[ii + (long long)j * m] += acc;
    }
}

/* dense constraint a = c0 + blockIdx.y against every sparse b: M[dcon[a], con[b]] += sum_{f in A_b} v_f G_a[r_f, c_f] */
__global__ void k_dense_sparse(double *M, int m, const double *__restrict__ G, int n, int ns, int c0, const int *__restrict__ dcon,
                               const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr, const int *__restrict__ fc,
                               const double *__restrict__ fv) {
    const int ia = blockIdx.y;
    const double *Ga = G + (long long)ia * n * n;
    const int t = dcon[c0 + ia];
    for (int b = blockIdx.x * blockDim.x + threadIdx.x; b < ns; b += gridDim.x * blockDim.x) {
        double acc = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) acc += fv[f] * Ga[fr[f] + (long long)fc[f] * n];
        const int u = con[b]; const int i = t > u ? t : u, j = t > u ? u : t;
        M[i + (long long)j * m] += acc;
    }
}
/* dense-dense pairs of the chunk: M[dcon[a], dcon[b]] += Mdd[(b - c0) + (a - c0) rows] for a in [c0, c1), b in [a, nd) */
__global__ void k_dense_dense(double *M, int m, const double *__restrict__ Mdd, int rows, int c0, int nd, const int *__restrict__ dcon) {
    const int a = c0 + blockIdx.x, t = dcon[a];
    for (int b = a + threadIdx.x; b < nd; b += blockDim.x) {
        const int u = dcon[b]; const int i = t > u ? t : u, j = t > u ? u : t;
        M[i + (long long)j * m] += Mdd[(b - c0) + (long long)(a - c0) * rows];
    }
}
/* columns of V (n x r) times sig */
__global__ void k_colscale(double *V, int n, int r, const double *__restrict__ sig) {
    for (long long idx = blockIdx.x * (long long)blockDim.x + threadIdx.x; idx < (long long)n * r; idx += (long long)gridDim.x * blockDim.x)
        V[idx] *= sig[idx / n];
}

/* heavy batch, interleaved: Yt[i + pos hn] = Y_i[pos]. One warp per later constraint b (from the batch's smallest member
 * on), lanes over the batch members i (two each): every entry of A_b reads the hn values of its position at once.
 * M[con[a_i], con[b]] += sum_f v_f Y_i[r_f, c_f] for the members with a_i <= b. */
__global__ void k_heavy_gather_il(double *M, int m, const double *__restrict__ Yt, int hn, int n, int ns, const int *__restrict__ heavy,
                                  int h0, int amin, const int *__restrict__ con, const int *__restrict__ foff, const int *__restrict__ fr,
                                  const int *__restrict__ fc, const double *__restrict__ fv, const unsigned char *__restrict__ hflag) {
    const int lane = threadIdx.x & 31;
    const long long w0 = ((long long)blockIdx.x * blockDim.x + threadIdx.x) >> 5, nw = ((long long)gridDim.x * blockDim.x) >> 5;
    const int i0 = lane, i1 = lane + 32;
    const int a0 = i0 < hn ? heavy[h0 + i0] : ns, a1 = i1 < hn ? heavy[h0 + i1] : ns;
    for (long long bb = (hflag ? 0 : amin) + w0; bb < ns; bb += nw) {   /* hflag (a large block): also the light b before */
        const int b = (int)bb;
        const int lb = hflag && !hflag[b];
        if (!lb && b < amin) continue;
        double acc0 = 0.0, acc1 = 0.0;
        for (int f = foff[b]; f < foff[b + 1]; f++) {
            const double *yp = Yt + ((long long)fr[f] + (long long)fc[f] * n) * hn;
            const double v = fv[f];
            if (i0 < hn) acc0 += v * yp[i0];
            if (i1 < hn) acc1 += v * yp[i1];
        }
        const int u = con[b];
        if (a0 < ns && (a0 <= b || lb)) { const int t = con[a0]; M[(t > u ? t : u) + (long long)(t > u ? u : t) * m] += acc0; }
        if (a1 < ns && (a1 <= b || lb)) { const int t = con[a1]; M[(t > u ? t : u) + (long long)(t > u ? u : t) * m] += acc1; }
    }
}

extern "C" int cusky_asm_block(CuskyAsm *A, int k, const double *X, const double *Zi, double *t_upload, double *t_kernels) {
    BlkDev *B = &A->b[k];
    if (!B->ok || (B->ns == 0 && B->nd == 0)) return 0;
    if (asm_inject()) return 1;
    int cbad = 0;   /* (b33) a cuBLAS call's failure */
    if (A->ext) cudaSetDevice(A->dev);
    const int n = B->n;
    const double t0 = now();
    CKI(cudaMemcpyAsync(A->dX, X, sizeof(double) * (size_t)n * n, cudaMemcpyHostToDevice, A->st));
    CKI(cudaMemcpyAsync(A->dZ, Zi, sizeof(double) * (size_t)n * n, cudaMemcpyHostToDevice, A->st));
    CKI(cudaStreamSynchronize(A->st));
    const double t1 = now();
    if (B->ns) k_rows<<<dim3((unsigned)B->ns, (unsigned)((n + 127) / 128)), 128, 0, A->st>>>(A->dT, A->dZ, n, B->foff, B->fc, B->eq, B->fv, B->roff);
    static int smax = -1, mode = -1;
    if (smax < 0) { int dev = 0; cudaGetDevice(&dev); cudaDeviceGetAttribute(&smax, cudaDevAttrMaxSharedMemoryPerBlockOptin, dev);
                    cudaFuncSetAttribute(k_pairs_sm, cudaFuncAttributeMaxDynamicSharedMemorySize, smax);
                    cudaFuncSetAttribute(k_pairs_light, cudaFuncAttributeMaxDynamicSharedMemorySize, smax);
                    const char *e = getenv("CUSKY_ASM_KERNEL"); mode = e ? atoi(e) : 3; }
    static int timing = -1; if (timing < 0) { const char *e = getenv("CUSKY_ASM_TIMING"); timing = e && atoi(e); }
    cudaEvent_t ev[4];
    if (timing) { for (int q = 0; q < 4; q++) cudaEventCreate(&ev[q]); cudaEventRecord(ev[0], A->st); }
    if (B->ns == 0) { }
    else if (mode == 1) {
        k_pairs<<<B->ns, 256, 0, A->st>>>(A->dM, A->m, A->dX, A->dT, n, B->ns, B->con, B->foff, B->fr, B->fc, B->fv, B->roff, B->rows);
    } else if (mode == 2) {
        const size_t need = sizeof(double) * 2 * (size_t)B->maxnr * n;
        if (need <= (size_t)smax) k_pairs_sm<<<B->ns, 256, need, A->st>>>(A->dM, A->m, A->dX, A->dT, n, B->ns, B->con, B->foff, B->fr, B->fc, B->fv, B->roff, B->rows);
        else k_pairs<<<B->ns, 256, 0, A->st>>>(A->dM, A->m, A->dX, A->dT, n, B->ns, B->con, B->foff, B->fr, B->fc, B->fv, B->roff, B->rows);
    } else {
        if (B->nlight && B->lglob) k_pairs_light_g<<<B->nlight, 256, 0, A->st>>>(A->dM, A->m, A->dX, A->dT, n, B->ns, B->light,
                                                                     B->con, B->foff, B->fr, B->fc, B->fv, B->roff, B->rows, B->hflag);
        else if (B->nlight) k_pairs_light<<<B->nlight, 256, sizeof(double) * 2 * (size_t)B->light_nr * n, A->st>>>(A->dM, A->m, A->dX, A->dT, n, B->ns, B->light,
                                                                     B->con, B->foff, B->fr, B->fc, B->fv, B->roff, B->rows);
        if (timing) cudaEventRecord(ev[1], A->st);
        for (int q = 0; q < B->nbat; q++) {
            const int h0 = B->hbat_h[q], hn = B->hbat_h[q + 1] - h0;
            const int alast = B->heavy_h[h0 + hn - 1];
            const int K = B->roff_h[alast + 1] - B->roff_h[alast];        /* the batch's largest row count (sorted) */
            const long long nk = (long long)n * K;
            dim3 g((unsigned)((nk + 255) / 256 < 4096 ? (nk + 255) / 256 : 4096), (unsigned)hn);
            k_heavy_pack<<<g, 256, 0, A->st>>>(A->dL, A->dTp, A->dX, A->dT, n, K, B->heavy, h0, B->roff, B->rows);
            const double one = 1.0, zero = 0.0;
            cbad |= CUBLAS_STATUS_SUCCESS != cublasDgemmStridedBatched(A->cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, K, &one, A->dL, n, (long long)n * K,
                                      A->dTp, K, (long long)K * n, &zero, A->dY, n, (long long)n * n, hn);
            static int il = -1; if (il < 0) { const char *e = getenv("CUSKY_ASM_IL"); il = !(e && atoi(e) == 0); }
            if (il && hn <= 64) {   /* interleave the products (one transpose), then the coalesced gather */
                const long long nn2 = (long long)n * n;
                cbad |= CUBLAS_STATUS_SUCCESS != cublasDgeam(A->cb, CUBLAS_OP_T, CUBLAS_OP_N, hn, (int)nn2, &one, A->dY, (int)nn2, &zero, A->dYt, hn, A->dYt, hn);
                const int amin = B->hamin_h[q];
                long long warps = B->ns - (B->hflag ? 0 : amin); if (warps < 1) warps = 1;
                long long nb = (warps * 32 + 255) / 256; if (nb > 8192) nb = 8192;
                k_heavy_gather_il<<<(unsigned)nb, 256, 0, A->st>>>(A->dM, A->m, A->dYt, hn, n, B->ns, B->heavy, h0, amin, B->con, B->foff, B->fr, B->fc, B->fv, B->hflag);
            } else {
                const int span = B->hflag ? B->ns : B->ns - B->heavy_h[h0];   /* (later constraints of the batch's first member, an upper bound) */
                int gx = (span + 255) / 256; if (gx > 64) gx = 64; if (gx < 1) gx = 1;
                k_heavy_gather<<<dim3((unsigned)gx, (unsigned)hn), 256, 0, A->st>>>(A->dM, A->m, A->dY, n, B->ns, B->heavy, h0, B->con, B->foff, B->fr, B->fc, B->fv, B->hflag);
            }
        }
    }
    if (timing) { if (B->ns == 0 || mode != 3) cudaEventRecord(ev[1], A->st); cudaEventRecord(ev[2], A->st); }
    if (B->nd) {   /* BRISK's phase 2: G_a = X A_a Z^-1, chunk by chunk */
        const int nd = B->nd, ch = B->dchunk; const long long n2 = (long long)n * n;
        const double one = 1.0, zero = 0.0;
        for (int c0 = 0; c0 < nd; c0 += ch) {
            const int c1 = c0 + ch < nd ? c0 + ch : nd;
            for (int a = c0; a < c1; a++) {
                double *G = A->dG + (size_t)(a - c0) * n2;
                const int r = B->drk_h ? B->drk_h[a] : 0;
                if (r > 0) {   /* G = sum_k sig_k (X w_k)(Zi w_k)': U = X W, V = Zi W diag(sig), G = U V' */
                    const double *Wa = B->dWr + (size_t)B->woff_h[a] * n;
                    double *U = A->dWk, *V = A->dWk + (size_t)n * r;
                    cbad |= CUBLAS_STATUS_SUCCESS != cublasDsymm(A->cb, CUBLAS_SIDE_LEFT, CUBLAS_FILL_MODE_LOWER, n, r, &one, A->dX, n, Wa, n, &zero, U, n);
                    cbad |= CUBLAS_STATUS_SUCCESS != cublasDsymm(A->cb, CUBLAS_SIDE_LEFT, CUBLAS_FILL_MODE_LOWER, n, r, &one, A->dZ, n, Wa, n, &zero, V, n);
                    k_colscale<<<(unsigned)(((long long)n * r + 255) / 256 < 4096 ? ((long long)n * r + 255) / 256 : 4096), 256, 0, A->st>>>(V, n, r, B->dSr + B->woff_h[a]);
                    cbad |= CUBLAS_STATUS_SUCCESS != cublasDgemm(A->cb, CUBLAS_OP_N, CUBLAS_OP_T, n, n, r, &one, U, n, V, n, &zero, G, n);
                } else {       /* W = A_a Zi, G = X W (BRISK: xsymm R L, then xsymm L L) */
                    cbad |= CUBLAS_STATUS_SUCCESS != cublasDsymm(A->cb, CUBLAS_SIDE_RIGHT, CUBLAS_FILL_MODE_LOWER, n, n, &one, A->dZ, n, B->dAd + (size_t)a * n2, n, &zero, A->dWk, n);
                    cbad |= CUBLAS_STATUS_SUCCESS != cublasDsymm(A->cb, CUBLAS_SIDE_LEFT, CUBLAS_FILL_MODE_LOWER, n, n, &one, A->dX, n, A->dWk, n, &zero, G, n);
                }
            }
            if (B->ns) {
                dim3 g((unsigned)((B->ns + 255) / 256 < 1024 ? (B->ns + 255) / 256 : 1024), (unsigned)(c1 - c0));
                k_dense_sparse<<<g, 256, 0, A->st>>>(A->dM, A->m, A->dG, n, B->ns, c0, B->dcon, B->con, B->foff, B->fr, B->fc, B->fv);
            }
            const int rows = nd - c0, cols = c1 - c0, nn = (int)n2;
            cbad |= CUBLAS_STATUS_SUCCESS != cublasDgemm(A->cb, CUBLAS_OP_T, CUBLAS_OP_N, rows, cols, nn, &one, B->dAd + (size_t)c0 * n2, nn, A->dG, nn, &zero, A->dMdd, rows);
            k_dense_dense<<<cols, 256, 0, A->st>>>(A->dM, A->m, A->dMdd, rows, c0, nd, B->dcon);
        }
    }
    if (timing) cudaEventRecord(ev[3], A->st);
    if (cbad) { (void)cudaGetLastError(); fprintf(stderr, "cuSKY asm: cuBLAS failure in block %d\n", k); return 1; }
    CKI(cudaGetLastError());
    CKI(cudaStreamSynchronize(A->st));
    const double t2 = now();
    if (timing) {
        float a1 = 0, a2 = 0, a3 = 0; cudaEventElapsedTime(&a1, ev[0], ev[1]); cudaEventElapsedTime(&a2, ev[1], ev[2]); cudaEventElapsedTime(&a3, ev[2], ev[3]);
        printf("   [cuSKY asm timing: block %d: rows + light %.2f ms, heavy %.2f ms (%d batches), dense %.2f ms]\n", k, a1, a2, B->nbat, a3);
        for (int q = 0; q < 4; q++) cudaEventDestroy(ev[q]);
    }
    *t_upload += t1 - t0; *t_kernels += t2 - t1;
    return 0;
}

extern "C" void cusky_asm_compare(CuskyAsm *A, const double *Mh, double *max_scaled, double *max_abs, double *max_ref, long *n_bad) {
    const int m = A->m;
    double *G = (double *)malloc(sizeof(double) * (size_t)m * m);
    *max_scaled = *max_abs = *max_ref = -1; *n_bad = -1;
    if (!G) return;
    CK(cudaMemcpy(G, A->dM, sizeof(double) * (size_t)m * m, cudaMemcpyDeviceToHost));
    double ms = 0, ma = 0, mr = 0; long bad = 0;
    #pragma omp parallel for reduction(max: ms, ma, mr) reduction(+: bad) schedule(dynamic, 16)
    for (int j = 0; j < m; j++) {
        const double djj = fabs(Mh[j + (size_t)j * m]);
        for (int i = j; i < m; i++) {
            const double h = Mh[i + (size_t)j * m], g = G[i + (size_t)j * m], d = fabs(g - h);
            const double sc = sqrt(fabs(Mh[i + (size_t)i * m]) * djj);
            const double rel = sc > 0 ? d / sc : (d > 0 ? INFINITY : 0);
            if (rel > ms) ms = rel;
            if (d > ma) ma = d;
            if (fabs(h) > mr) mr = fabs(h);
            if (rel > 1e-6) bad++;
        }
    }
    *max_scaled = ms; *max_abs = ma; *max_ref = mr; *n_bad = bad;
    free(G);
}
