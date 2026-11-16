/* cuSKY: GPU backend for BRISK's dense Schur complement. See cusky_gpu.h for the contract. */
#include "cusky_gpu.h"
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cusolverDn.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

/* ---------------------------------------------------------------------------------------------- */
/* configuration and global statistics                                                            */
static int g_cfg_read = 0, g_gpu_on = 1, g_minm = 1000, g_dev = 0, g_mv_gpu = 1, g_pin = 1, g_verbose = 0;
static int g_inj_nomem = 0, g_inj_factfail = 0, g_inj_floatfail = 0;
static pthread_mutex_t g_mu = PTHREAD_MUTEX_INITIALIZER;
static double g_wall0 = 0;
typedef struct {
    long n_devasm, handles, uploads, fact_d, fact_d_fail, fact_f, fact_f_fail, prec_calls, prec_cols, mv_calls, mv_cols, lhat_calls;
    double bytes_up, t_register, t_upload, t_mirror, t_fact_d, t_fact_f, t_load, t_prec, t_mv, t_lhat, peak_used;
    int max_m;
} Stats;
static Stats g_st;
static char g_devname[256] = "?";        /* recorded at the first create (the runtime may be gone at exit) */

static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + 1e-9 * ts.tv_nsec; }
static int envi(const char *k, int d) { const char *e = getenv(k); return e && *e ? atoi(e) : d; }
static void read_cfg(void) {
    if (g_cfg_read) return;
    g_gpu_on = envi("CUSKY_GPU", 1);
    g_minm = envi("CUSKY_GPU_MINM", 1000);
    g_dev = envi("CUSKY_DEVICE", 0);
    { const char *e = getenv("CUSKY_MV"); g_mv_gpu = !(e && strcmp(e, "cpu") == 0); }
    g_pin = envi("CUSKY_PIN", 1);
    g_verbose = envi("CUSKY_VERBOSE", 0);
    g_inj_nomem = envi("CUSKY_INJECT_NOMEM", 0);
    g_inj_factfail = envi("CUSKY_INJECT_FACTFAIL", 0);
    g_inj_floatfail = envi("CUSKY_INJECT_FLOATFAIL", 0);
    g_cfg_read = 1;
}
static void at_exit_report(void) { if (g_verbose && g_st.handles) cusky_report(); }

#define CUDA_OK(call) do { cudaError_t e_ = (call); if (e_ != cudaSuccess) { \
    fprintf(stderr, "cuSKY: CUDA error %s at %s:%d (%s)\n", cudaGetErrorString(e_), __FILE__, __LINE__, #call); fatal(); } } while (0)
#define CUBLAS_OK(call) do { cublasStatus_t s_ = (call); if (s_ != CUBLAS_STATUS_SUCCESS) { \
    fprintf(stderr, "cuSKY: cuBLAS status %d at %s:%d (%s)\n", (int)s_, __FILE__, __LINE__, #call); fatal(); } } while (0)
#define CUSOLVER_OK(call) do { cusolverStatus_t s_ = (call); if (s_ != CUSOLVER_STATUS_SUCCESS) { \
    fprintf(stderr, "cuSKY: cuSOLVER status %d at %s:%d (%s)\n", (int)s_, __FILE__, __LINE__, #call); fatal(); } } while (0)
/* a failed device call in the middle of a solve leaves no factor on the host: stop with a clear message
 * (the run can be repeated with CUSKY_GPU=0, which is BRISK's own code path) */
static void fatal(void) { fprintf(stderr, "cuSKY: unrecoverable device error; rerun with CUSKY_GPU=0 for BRISK's CPU path\n"); fflush(stderr); exit(3); }

/* ---------------------------------------------------------------------------------------------- */
struct CuskyDense {
    long id;
    int m, dev;
    long long mm;            /* m * m */
    double *dA;              /* m x m: strict upper = M, lower = factor (or M right after an upload) */
    double *dMd;             /* diag(M) */
    double *dLd;             /* the factor's diagonal, while Md is swapped in for a product */
    double *dD;              /* equilibration D = diag(M)^-1/2 (BRISK's) */
    float  *dF;              /* FP32 factor (allocated on first use) */
    float  *dFd;             /* its diagonal (pivot test) */
    double *dV, *dW;         /* k_cap x m vector work */
    float  *dFv;             /* k_cap x m float vector work */
    void *dWork; size_t lwork_d;  void *hWork; size_t lwork_h;     /* potrf workspaces */
    int *dInfo;
    double *hPin;            /* pinned staging, k_cap x m (also the diagonal of the pivot test) */
    float *hPinF;
    int k_cap;
    int is_float;            /* the solves use the FP32 factor */
    int have_d, have_f;      /* a valid FP64 / FP32 factor is in place */
    int diag_factor;         /* the diagonal of dA holds the FP64 factor's (else Md) */
    const double *hM_reg;    /* the host M page-locked by cudaHostRegister (NULL: pageable) */
    size_t hM_bytes;
    cudaStream_t st;
    cublasHandle_t cb;
    cusolverDnHandle_t cs;
    cusolverDnParams_t prm;
};

#define TILE 32
#define BROWS 8
/* strict upper := strict lower (transposed); one 32 x 32 tile pair per block, lower tiles only */
__global__ void k_mirror(double *A, long long m) {
    const int tj = blockIdx.x, ti = blockIdx.y;
    if (ti < tj) return;
    __shared__ double t[TILE][TILE + 1];
    const long long j0 = (long long)tj * TILE, i0 = (long long)ti * TILE;
    for (int k = 0; k < TILE; k += BROWS) {
        const long long i = i0 + threadIdx.x, j = j0 + threadIdx.y + k;
        if (i < m && j < m) t[threadIdx.y + k][threadIdx.x] = A[i + j * m];
    }
    __syncthreads();
    for (int k = 0; k < TILE; k += BROWS) {
        const long long r = j0 + threadIdx.x, c = i0 + threadIdx.y + k;
        if (r < m && c < m && c > r) A[r + c * m] = t[threadIdx.x][threadIdx.y + k];
    }
}
/* lower := D M D + reg I, M read from the strict upper copy and Md (BRISK's schur_dense_load) */
__global__ void k_load_d(double *A, long long m, const double *__restrict__ D, const double *__restrict__ Md, double reg) {
    const int tj = blockIdx.x, ti = blockIdx.y;
    if (ti < tj) return;
    __shared__ double t[TILE][TILE + 1];
    const long long j0 = (long long)tj * TILE, i0 = (long long)ti * TILE;
    for (int k = 0; k < TILE; k += BROWS) {
        const long long r = j0 + threadIdx.x, c = i0 + threadIdx.y + k;      /* upper element (r, c) = M(c, r) */
        if (r < m && c < m && c > r) t[threadIdx.y + k][threadIdx.x] = A[r + c * m];
    }
    __syncthreads();
    for (int k = 0; k < TILE; k += BROWS) {
        const long long i = i0 + threadIdx.x, j = j0 + threadIdx.y + k;
        if (i >= m || j >= m || i < j) continue;
        if (i > j) A[i + j * m] = __dmul_rn(__dmul_rn(t[threadIdx.x][threadIdx.y + k], D[i]), D[j]);
        else A[i + j * m] = __dadd_rn(__dmul_rn(__dmul_rn(Md[j], D[j]), D[j]), reg);
    }
}
/* F := float(D M D) with the entries below 1e-30 in magnitude flushed to 0 (BRISK's single copy) */
__device__ __forceinline__ float flush_f(double v) { return fabs(v) < 1e-30 ? 0.0f : (float)v; }
__global__ void k_load_f(float *F, const double *__restrict__ A, long long m, const double *__restrict__ D, const double *__restrict__ Md) {
    const int tj = blockIdx.x, ti = blockIdx.y;
    if (ti < tj) return;
    __shared__ double t[TILE][TILE + 1];
    const long long j0 = (long long)tj * TILE, i0 = (long long)ti * TILE;
    for (int k = 0; k < TILE; k += BROWS) {
        const long long r = j0 + threadIdx.x, c = i0 + threadIdx.y + k;
        if (r < m && c < m && c > r) t[threadIdx.y + k][threadIdx.x] = A[r + c * m];
    }
    __syncthreads();
    for (int k = 0; k < TILE; k += BROWS) {
        const long long i = i0 + threadIdx.x, j = j0 + threadIdx.y + k;
        if (i >= m || j >= m || i < j) continue;
        if (i > j) F[i + j * m] = flush_f(__dmul_rn(__dmul_rn(t[threadIdx.x][threadIdx.y + k], D[i]), D[j]));
        else F[i + j * m] = flush_f(__dmul_rn(__dmul_rn(Md[j], D[j]), D[j]));
    }
}
__global__ void k_scale(double *V, const double *__restrict__ D, long long m, long long n) {
    for (long long q = blockIdx.x * (long long)blockDim.x + threadIdx.x; q < n; q += (long long)gridDim.x * blockDim.x) V[q] = __dmul_rn(V[q], D[q % m]);
}
__global__ void k_scale_to_f(float *Fv, const double *__restrict__ V, const double *__restrict__ D, long long m, long long n) {
    for (long long q = blockIdx.x * (long long)blockDim.x + threadIdx.x; q < n; q += (long long)gridDim.x * blockDim.x) Fv[q] = (float)__dmul_rn(V[q], D[q % m]);
}
__global__ void k_f_to_d_scale(double *V, const float *__restrict__ Fv, const double *__restrict__ D, long long m, long long n) {
    for (long long q = blockIdx.x * (long long)blockDim.x + threadIdx.x; q < n; q += (long long)gridDim.x * blockDim.x) V[q] = __dmul_rn((double)Fv[q], D[q % m]);
}

static dim3 tile_grid(long long m) { const unsigned T = (unsigned)((m + TILE - 1) / TILE); return dim3(T, T); }
static int vec_blocks(long long n) { long long b = (n + 255) / 256; return (int)(b < 65535 ? (b > 0 ? b : 1) : 65535); }
static void note_mem(void) {
    size_t fr = 0, tot = 0;
    if (cudaMemGetInfo(&fr, &tot) == cudaSuccess) { double u = (double)(tot - fr); if (u > g_st.peak_used) g_st.peak_used = u; }
}

/* b32: tells the dense offload layer (cusky_dn.cu) that CUDA runs in this process (its cold start then ends); weak:
 * test_backend links this file alone */
extern "C" void cusky_cuda_warm(void) __attribute__((weak));
static void mark_warm(void) { if (cusky_cuda_warm) cusky_cuda_warm(); }
/* ---------------------------------------------------------------------------------------------- */
extern "C" int cusky_gpu_wanted(int m) {
    read_cfg();
    return g_gpu_on && m >= g_minm;
}
extern "C" int cusky_mv_on_gpu(void) { read_cfg(); return g_mv_gpu; }
/* stage 5 (the matrix-free attempt's rule priced with the device): 1 if a dense Schur complement of order m would be
 * factored on the device now (switch on, m >= CUSKY_GPU_MINM, the FP64 array and its workspace fit in free memory) */
extern "C" int cusky_gpu_fits(int m) {
    read_cfg();
    if (!g_gpu_on || m < g_minm) return 0;
    pthread_mutex_lock(&g_mu);
    int ndev = 0, ok = 0;
    if (cudaGetDeviceCount(&ndev) == cudaSuccess && ndev > g_dev && cudaSetDevice(g_dev) == cudaSuccess) {
        mark_warm();
        size_t fr = 0, tot = 0;
        if (cudaMemGetInfo(&fr, &tot) == cudaSuccess) {
            const double mm = (double)m * m; const int k_cap = 8;
            const double need = 8.0 * mm + 8.0 * 3 * m + 8.0 * 2 * k_cap * m + 4.0 * k_cap * m + 256e6;
            ok = need <= (double)fr && !g_inj_nomem;
        }
    }
    (void)cudaGetLastError();
    pthread_mutex_unlock(&g_mu);
    return ok;
}

static void free_handle(CuskyDense *G) {
    if (!G) return;
    cudaSetDevice(G->dev);
    if (G->hM_reg) cudaHostUnregister((void *)G->hM_reg);
    cudaFree(G->dA); cudaFree(G->dMd); cudaFree(G->dLd); cudaFree(G->dD); cudaFree(G->dF); cudaFree(G->dFd);
    cudaFree(G->dV); cudaFree(G->dW); cudaFree(G->dFv); cudaFree(G->dWork); cudaFree(G->dInfo);
    free(G->hWork);
    if (G->hPin) cudaFreeHost(G->hPin);
    if (G->hPinF) cudaFreeHost(G->hPinF);
    if (G->prm) cusolverDnDestroyParams(G->prm);
    if (G->cs) cusolverDnDestroy(G->cs);
    if (G->cb) cublasDestroy(G->cb);
    if (G->st) cudaStreamDestroy(G->st);
    free(G);
}

extern "C" CuskyDense *cusky_dense_create(int m) {
    read_cfg();
    if (!g_gpu_on || m <= 0) return NULL;
    pthread_mutex_lock(&g_mu);
    if (g_wall0 == 0) { g_wall0 = now(); atexit(at_exit_report); }
    CuskyDense *G = NULL;
    int ndev = 0;
    if (cudaGetDeviceCount(&ndev) != cudaSuccess || ndev <= g_dev) {
        fprintf(stderr, "cuSKY: no CUDA device %d (%d found): BRISK's CPU path\n", g_dev, ndev);
        g_gpu_on = 0; pthread_mutex_unlock(&g_mu); return NULL;
    }
    if (cudaSetDevice(g_dev) != cudaSuccess) { g_gpu_on = 0; pthread_mutex_unlock(&g_mu); return NULL; }
    mark_warm();
    const long long mm = (long long)m * m;
    size_t fr = 0, tot = 0;
    cudaMemGetInfo(&fr, &tot);
    const int k_cap = 8;
    const double need = 8.0 * (double)mm + 8.0 * 3 * m + 8.0 * 2 * k_cap * m + 4.0 * k_cap * m + 256e6;   /* + workspace margin */
    if (g_inj_nomem || need > (double)fr) {
        fprintf(stderr, "cuSKY: the dense Schur complement (m = %d, %.1f GB) does not fit on the device (%.1f GB free)%s: BRISK's CPU path\n",
                m, 8.0 * (double)mm / 1e9, (double)fr / 1e9, g_inj_nomem ? " [CUSKY_INJECT_NOMEM]" : "");
        pthread_mutex_unlock(&g_mu); return NULL;
    }
    G = (CuskyDense *)calloc(1, sizeof(CuskyDense));
    { static long ids = 0; G->id = ++ids; }
    G->m = m; G->dev = g_dev; G->mm = mm; G->k_cap = k_cap;
    int ok = 1;
    ok = ok && cudaStreamCreateWithFlags(&G->st, cudaStreamNonBlocking) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dA, sizeof(double) * (size_t)mm) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dMd, sizeof(double) * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dLd, sizeof(double) * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dD, sizeof(double) * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dV, sizeof(double) * (size_t)k_cap * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dW, sizeof(double) * (size_t)k_cap * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dFv, sizeof(float) * (size_t)k_cap * m) == cudaSuccess;
    ok = ok && cudaMalloc((void **)&G->dInfo, sizeof(int)) == cudaSuccess;
    ok = ok && cudaMallocHost((void **)&G->hPin, sizeof(double) * (size_t)k_cap * m) == cudaSuccess;
    ok = ok && cudaMallocHost((void **)&G->hPinF, sizeof(float) * (size_t)m) == cudaSuccess;
    ok = ok && cublasCreate(&G->cb) == CUBLAS_STATUS_SUCCESS;
    ok = ok && cusolverDnCreate(&G->cs) == CUSOLVER_STATUS_SUCCESS;
    ok = ok && cusolverDnCreateParams(&G->prm) == CUSOLVER_STATUS_SUCCESS;
    if (ok) {
        cublasSetStream(G->cb, G->st);
        cusolverDnSetStream(G->cs, G->st);
        cublasSetAtomicsMode(G->cb, CUBLAS_ATOMICS_NOT_ALLOWED);     /* reproducible products (cuBLAS docs) */
        cublasSetMathMode(G->cb, CUBLAS_DEFAULT_MATH);
        cublasSetPointerMode(G->cb, CUBLAS_POINTER_MODE_HOST);
#if defined(CUSOLVER_VER_MAJOR) && (CUSOLVER_VER_MAJOR > 11 || (CUSOLVER_VER_MAJOR == 11 && CUSOLVER_VER_MINOR >= 5))
        cusolverDnSetDeterministicMode(G->cs, CUSOLVER_DETERMINISTIC_RESULTS);
#endif
        size_t ld = 0, lh = 0, ld2 = 0, lh2 = 0;
        ok = cusolverDnXpotrf_bufferSize(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, CUDA_R_64F, G->dA, m, CUDA_R_64F, &ld, &lh) == CUSOLVER_STATUS_SUCCESS
          && cusolverDnXpotrf_bufferSize(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, CUDA_R_32F, G->dA, m, CUDA_R_32F, &ld2, &lh2) == CUSOLVER_STATUS_SUCCESS;
        if (ok) {
            G->lwork_d = (ld > ld2 ? ld : ld2) + 64; G->lwork_h = (lh > lh2 ? lh : lh2) + 64;
            ok = cudaMalloc(&G->dWork, G->lwork_d) == cudaSuccess;
            G->hWork = malloc(G->lwork_h);
        }
    }
    if (!ok) {
        cudaGetLastError();
        fprintf(stderr, "cuSKY: device setup failed for m = %d: BRISK's CPU path\n", m);
        free_handle(G);
        pthread_mutex_unlock(&g_mu); return NULL;
    }
    note_mem();
    g_st.handles++; if (m > g_st.max_m) g_st.max_m = m;
    { cudaDeviceProp pp; if (cudaGetDeviceProperties(&pp, g_dev) == cudaSuccess) snprintf(g_devname, sizeof g_devname, "%s", pp.name); }
    if (g_verbose) {
        cudaDeviceProp p; cudaGetDeviceProperties(&p, g_dev);
        size_t f2 = 0, t2 = 0; cudaMemGetInfo(&f2, &t2);
        fprintf(stderr, "cuSKY: dense Schur complement m = %d on %s (device %d): %.2f GB allocated, %.1f of %.1f GB free\n",
                m, p.name, g_dev, (8.0 * (double)mm + 8.0 * (5.0 + 2 * k_cap) * m + G->lwork_d) / 1e9, f2 / 1e9, t2 / 1e9);
    }
    pthread_mutex_unlock(&g_mu);
    return G;
}

extern "C" void cusky_dense_destroy(CuskyDense *G) {
    if (!G) return;
    pthread_mutex_lock(&g_mu);
    free_handle(G);
    pthread_mutex_unlock(&g_mu);
}

extern "C" int cusky_dense_upload(CuskyDense *G, const double *M) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const size_t bytes = sizeof(double) * (size_t)G->mm;
    if (g_pin && G->hM_reg != M) {
        if (G->hM_reg) { cudaHostUnregister((void *)G->hM_reg); G->hM_reg = NULL; }
        const double t0 = now();
        if (cudaHostRegister((void *)M, bytes, cudaHostRegisterDefault) == cudaSuccess) { G->hM_reg = M; G->hM_bytes = bytes; }
        else {
            cudaGetLastError();
            static int warned = 0;
            if (!warned) { fprintf(stderr, "cuSKY: cudaHostRegister of %.1f GB failed: pageable uploads\n", bytes / 1e9); warned = 1; }
        }
        g_st.t_register += now() - t0;
    }
    const double t0 = now();
    /* the lower trapezoid, by panels of columns (rows j0..m-1 of columns j0..j0+nb-1) */
    const int nb = 512;
    double up = 0;
    for (int j0 = 0; j0 < m; j0 += nb) {
        const int jb = m - j0 < nb ? m - j0 : nb;
        const size_t off = (size_t)j0 + (size_t)j0 * m;
        CUDA_OK(cudaMemcpy2DAsync(G->dA + off, sizeof(double) * (size_t)m, M + off, sizeof(double) * (size_t)m,
                                  sizeof(double) * (size_t)(m - j0), jb, cudaMemcpyHostToDevice, G->st));
        up += 8.0 * (double)(m - j0) * jb;
    }
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t1 = now();
    k_mirror<<<tile_grid(m), dim3(TILE, BROWS), 0, G->st>>>(G->dA, m);
    CUDA_OK(cudaGetLastError());
    CUBLAS_OK(cublasDcopy_64(G->cb, m, G->dA, (long long)m + 1, G->dMd, 1));
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t2 = now();
    G->have_d = G->have_f = 0; G->is_float = 0; G->diag_factor = 0;
    g_st.uploads++; g_st.bytes_up += up; g_st.t_upload += t1 - t0; g_st.t_mirror += t2 - t1;
    if (g_verbose >= 2) fprintf(stderr, "cuSKY: upload m = %d: %.2f GB in %.3f s (%.1f GB/s%s), mirror %.3f s\n",
                                m, up / 1e9, t1 - t0, up / 1e9 / (t1 - t0 + 1e-12), G->hM_reg ? ", page-locked" : ", pageable", t2 - t1);
    pthread_mutex_unlock(&g_mu);
    return 0;
}

/* min squared pivot of the diagonal now in G->hPin (n values) or the float staging; NaN -> failure */
static int pivots_d(const double *d, int m, double *pmin) {
    double p = 1.0;
    for (int i = 0; i < m; i++) { const double v = d[i]; if (v != v) return i + 1; if (v * v < p) p = v * v; }
    *pmin = p; return 0;
}
static int pivots_f(const float *d, int m, double *pmin) {
    double p = 1.0;
    for (int i = 0; i < m; i++) { const double v = d[i]; if (v != v) return i + 1; if (v * v < p) p = v * v; }
    *pmin = p; return 0;
}

extern "C" int cusky_dense_factor_d(CuskyDense *G, const double *D, double reg, double *pmin) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const double t0 = now();
    memcpy(G->hPin, D, sizeof(double) * m);
    CUDA_OK(cudaMemcpyAsync(G->dD, G->hPin, sizeof(double) * m, cudaMemcpyHostToDevice, G->st));
    k_load_d<<<tile_grid(m), dim3(TILE, BROWS), 0, G->st>>>(G->dA, m, G->dD, G->dMd, reg);
    CUDA_OK(cudaGetLastError());
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t1 = now();
    CUSOLVER_OK(cusolverDnXpotrf(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, CUDA_R_64F, G->dA, m, CUDA_R_64F,
                                 G->dWork, G->lwork_d, G->hWork, G->lwork_h, G->dInfo));
    int info = 0;
    CUDA_OK(cudaMemcpyAsync(&info, G->dInfo, sizeof(int), cudaMemcpyDeviceToHost, G->st));
    CUBLAS_OK(cublasDcopy_64(G->cb, m, G->dA, (long long)m + 1, G->dLd, 1));
    CUDA_OK(cudaMemcpyAsync(G->hPin, G->dLd, sizeof(double) * m, cudaMemcpyDeviceToHost, G->st));
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t2 = now();
    G->diag_factor = 1; G->is_float = 0;
    if (info == 0) info = pivots_d(G->hPin, m, pmin);
    if (info == 0 && g_inj_factfail > 0) { g_inj_factfail--; info = m; }
    G->have_d = info == 0;
    g_st.fact_d++; if (info) g_st.fact_d_fail++;
    g_st.t_load += t1 - t0; g_st.t_fact_d += t2 - t1;
    note_mem();
    if (g_verbose >= 2) fprintf(stderr, "cuSKY: FP64 Cholesky m = %d reg %.1e: info %d pmin %.2e, load %.3f s, potrf %.3f s\n",
                                m, reg, info, info ? -1.0 : *pmin, t1 - t0, t2 - t1);
    pthread_mutex_unlock(&g_mu);
    return info;
}

extern "C" int cusky_dense_factor_f(CuskyDense *G, const double *D, double *pmin) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    if (!G->dF) {
        size_t fr = 0, tot = 0;
        cudaMemGetInfo(&fr, &tot);
        const size_t bytes = sizeof(float) * (size_t)G->mm;
        if ((double)bytes + 256e6 > (double)fr || cudaMalloc((void **)&G->dF, bytes) != cudaSuccess
            || cudaMalloc((void **)&G->dFd, sizeof(float) * m) != cudaSuccess) {
            cudaGetLastError();
            if (G->dF) { cudaFree(G->dF); G->dF = NULL; }
            static int warned = 0;
            if (!warned) { fprintf(stderr, "cuSKY: no device room for the FP32 factor (m = %d, %.1f GB; %.1f GB free): FP64 only\n", m, bytes / 1e9, fr / 1e9); warned = 1; }
            pthread_mutex_unlock(&g_mu);
            return -1;
        }
        note_mem();
    }
    const double t0 = now();
    memcpy(G->hPin, D, sizeof(double) * m);
    CUDA_OK(cudaMemcpyAsync(G->dD, G->hPin, sizeof(double) * m, cudaMemcpyHostToDevice, G->st));
    k_load_f<<<tile_grid(m), dim3(TILE, BROWS), 0, G->st>>>(G->dF, G->dA, m, G->dD, G->dMd);
    CUDA_OK(cudaGetLastError());
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t1 = now();
    CUSOLVER_OK(cusolverDnXpotrf(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, CUDA_R_32F, G->dF, m, CUDA_R_32F,
                                 G->dWork, G->lwork_d, G->hWork, G->lwork_h, G->dInfo));
    int info = 0;
    CUDA_OK(cudaMemcpyAsync(&info, G->dInfo, sizeof(int), cudaMemcpyDeviceToHost, G->st));
    CUBLAS_OK(cublasScopy_64(G->cb, m, G->dF, (long long)m + 1, G->dFd, 1));
    CUDA_OK(cudaMemcpyAsync(G->hPinF, G->dFd, sizeof(float) * m, cudaMemcpyDeviceToHost, G->st));
    CUDA_OK(cudaStreamSynchronize(G->st));
    const double t2 = now();
    if (info == 0) info = pivots_f(G->hPinF, m, pmin);
    if (info == 0 && g_inj_floatfail > 0) { g_inj_floatfail--; info = m; }
    G->have_f = info == 0;
    G->is_float = 1;                /* the host keeps it only if the pivot test passes; else it factors in FP64 next */
    g_st.fact_f++; if (info) g_st.fact_f_fail++;
    g_st.t_load += t1 - t0; g_st.t_fact_f += t2 - t1;
    if (g_verbose >= 2) fprintf(stderr, "cuSKY: FP32 Cholesky m = %d: info %d pmin %.2e, load %.3f s, potrf %.3f s\n",
                                m, info, info ? -1.0 : *pmin, t1 - t0, t2 - t1);
    pthread_mutex_unlock(&g_mu);
    return info;
}

extern "C" void cusky_dense_prec(CuskyDense *G, int k, const double *R, double *Z) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const double t0 = now();
    if ((G->is_float && !G->have_f) || (!G->is_float && !G->have_d)) {
        fprintf(stderr, "cuSKY: a solve without a valid factor (float %d, have_d %d, have_f %d)\n", G->is_float, G->have_d, G->have_f);
        fatal();
    }
    for (int c0 = 0; c0 < k; c0 += G->k_cap) {
        const int kb = k - c0 < G->k_cap ? k - c0 : G->k_cap;
        const long long n = (long long)kb * m;
        memcpy(G->hPin, R + (size_t)c0 * m, sizeof(double) * (size_t)n);
        CUDA_OK(cudaMemcpyAsync(G->dV, G->hPin, sizeof(double) * (size_t)n, cudaMemcpyHostToDevice, G->st));
        if (G->is_float) {
            k_scale_to_f<<<vec_blocks(n), 256, 0, G->st>>>(G->dFv, G->dV, G->dD, m, n);
            CUSOLVER_OK(cusolverDnXpotrs(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, kb, CUDA_R_32F, G->dF, m, CUDA_R_32F, G->dFv, m, G->dInfo));
            k_f_to_d_scale<<<vec_blocks(n), 256, 0, G->st>>>(G->dV, G->dFv, G->dD, m, n);
        } else {
            k_scale<<<vec_blocks(n), 256, 0, G->st>>>(G->dV, G->dD, m, n);
            CUSOLVER_OK(cusolverDnXpotrs(G->cs, G->prm, CUBLAS_FILL_MODE_LOWER, m, kb, CUDA_R_64F, G->dA, m, CUDA_R_64F, G->dV, m, G->dInfo));
            k_scale<<<vec_blocks(n), 256, 0, G->st>>>(G->dV, G->dD, m, n);
        }
        CUDA_OK(cudaGetLastError());
        CUDA_OK(cudaMemcpyAsync(G->hPin, G->dV, sizeof(double) * (size_t)n, cudaMemcpyDeviceToHost, G->st));
        CUDA_OK(cudaStreamSynchronize(G->st));
        memcpy(Z + (size_t)c0 * m, G->hPin, sizeof(double) * (size_t)n);
    }
    g_st.prec_calls++; g_st.prec_cols += k; g_st.t_prec += now() - t0;
    pthread_mutex_unlock(&g_mu);
}

extern "C" void cusky_dense_mv(CuskyDense *G, int k, double alpha, const double *X, double beta, double *Y) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const double t0 = now();
    if (G->diag_factor) CUBLAS_OK(cublasDcopy_64(G->cb, m, G->dMd, 1, G->dA, (long long)m + 1));   /* M's diagonal in */
    for (int c0 = 0; c0 < k; c0 += G->k_cap) {
        const int kb = k - c0 < G->k_cap ? k - c0 : G->k_cap;
        const size_t n = (size_t)kb * m;
        memcpy(G->hPin, X + (size_t)c0 * m, sizeof(double) * n);
        CUDA_OK(cudaMemcpyAsync(G->dV, G->hPin, sizeof(double) * n, cudaMemcpyHostToDevice, G->st));
        if (beta != 0.0) {
            CUDA_OK(cudaStreamSynchronize(G->st));
            memcpy(G->hPin, Y + (size_t)c0 * m, sizeof(double) * n);
            CUDA_OK(cudaMemcpyAsync(G->dW, G->hPin, sizeof(double) * n, cudaMemcpyHostToDevice, G->st));
        }
        for (int c = 0; c < kb; c++)
            CUBLAS_OK(cublasDsymv_64(G->cb, CUBLAS_FILL_MODE_UPPER, m, &alpha, G->dA, m, G->dV + (size_t)c * m, 1, &beta, G->dW + (size_t)c * m, 1));
        CUDA_OK(cudaMemcpyAsync(G->hPin, G->dW, sizeof(double) * n, cudaMemcpyDeviceToHost, G->st));
        CUDA_OK(cudaStreamSynchronize(G->st));
        memcpy(Y + (size_t)c0 * m, G->hPin, sizeof(double) * n);
    }
    if (G->diag_factor) CUBLAS_OK(cublasDcopy_64(G->cb, m, G->dLd, 1, G->dA, (long long)m + 1));   /* the factor's back */
    CUDA_OK(cudaStreamSynchronize(G->st));
    g_st.mv_calls++; g_st.mv_cols += k; g_st.t_mv += now() - t0;
    pthread_mutex_unlock(&g_mu);
}

static void lhat(CuskyDense *G, const double *v, double *w, int trans) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const double t0 = now();
    if (!G->have_d || G->is_float) { fprintf(stderr, "cuSKY: lhat without an FP64 factor\n"); fatal(); }
    memcpy(G->hPin, v, sizeof(double) * m);
    CUDA_OK(cudaMemcpyAsync(G->dV, G->hPin, sizeof(double) * m, cudaMemcpyHostToDevice, G->st));
    if (!trans) k_scale<<<vec_blocks(m), 256, 0, G->st>>>(G->dV, G->dD, m, m);
    CUBLAS_OK(cublasDtrsv_64(G->cb, CUBLAS_FILL_MODE_LOWER, trans ? CUBLAS_OP_T : CUBLAS_OP_N, CUBLAS_DIAG_NON_UNIT, m, G->dA, m, G->dV, 1));
    if (trans) k_scale<<<vec_blocks(m), 256, 0, G->st>>>(G->dV, G->dD, m, m);
    CUDA_OK(cudaGetLastError());
    CUDA_OK(cudaMemcpyAsync(G->hPin, G->dV, sizeof(double) * m, cudaMemcpyDeviceToHost, G->st));
    CUDA_OK(cudaStreamSynchronize(G->st));
    memcpy(w, G->hPin, sizeof(double) * m);
    g_st.lhat_calls++; g_st.t_lhat += now() - t0;
    pthread_mutex_unlock(&g_mu);
}
extern "C" void cusky_dense_lhatN(CuskyDense *G, const double *v, double *w) { lhat(G, v, w, 0); }
extern "C" void cusky_dense_lhatT(CuskyDense *G, const double *z, double *y) { lhat(G, z, y, 1); }

extern "C" double *cusky_dense_dev_M(CuskyDense *G) { return G->dA; }
extern "C" int cusky_dense_device(CuskyDense *G) { return G->dev; }
extern "C" long cusky_dense_id(CuskyDense *G) { return G->id; }
/* the device lower triangle holds M assembled on the device: copy it to the host M (lower trapezoid, so every host
 * consumer of M stays valid), mirror it into the upper triangle, keep the diagonal; replaces an upload */
extern "C" int cusky_dense_after_device_assembly(CuskyDense *G, double *Mhost) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    const int m = G->m;
    const size_t bytes = sizeof(double) * (size_t)G->mm;
    if (Mhost && g_pin && G->hM_reg != Mhost) {
        if (G->hM_reg) { cudaHostUnregister((void *)G->hM_reg); G->hM_reg = NULL; }
        const double t0 = now();
        if (cudaHostRegister((void *)Mhost, bytes, cudaHostRegisterDefault) == cudaSuccess) { G->hM_reg = Mhost; G->hM_bytes = bytes; }
        else cudaGetLastError();
        g_st.t_register += now() - t0;
    }
    const double t0 = now();
    const int nb = 512;
    if (Mhost) for (int j0 = 0; j0 < m; j0 += nb) {   /* (Mhost NULL: M stays on the device only, CUSKY_GPUASM_NOHOST) */
        const int jb = m - j0 < nb ? m - j0 : nb;
        const size_t off = (size_t)j0 + (size_t)j0 * m;
        CUDA_OK(cudaMemcpy2DAsync(Mhost + off, sizeof(double) * (size_t)m, G->dA + off, sizeof(double) * (size_t)m,
                                  sizeof(double) * (size_t)(m - j0), jb, cudaMemcpyDeviceToHost, G->st));
    }
    k_mirror<<<tile_grid(m), dim3(TILE, BROWS), 0, G->st>>>(G->dA, m);
    CUDA_OK(cudaGetLastError());
    CUBLAS_OK(cublasDcopy_64(G->cb, m, G->dA, (long long)m + 1, G->dMd, 1));
    CUDA_OK(cudaStreamSynchronize(G->st));
    G->have_d = G->have_f = 0; G->is_float = 0; G->diag_factor = 0;
    g_st.t_mirror += now() - t0; g_st.n_devasm++;
    pthread_mutex_unlock(&g_mu);
    return 0;
}

/* the diagonal of the device-assembled M (kept by cusky_dense_after_device_assembly) to the host */
extern "C" int cusky_dense_get_diag(CuskyDense *G, double *Md) {
    pthread_mutex_lock(&g_mu);
    CUDA_OK(cudaSetDevice(G->dev));
    CUDA_OK(cudaMemcpyAsync(Md, G->dMd, sizeof(double) * (size_t)G->m, cudaMemcpyDeviceToHost, G->st));
    CUDA_OK(cudaStreamSynchronize(G->st));
    pthread_mutex_unlock(&g_mu);
    return 0;
}

extern "C" void cusky_report(void) {
    const Stats *s = &g_st;
    const char *name = g_devname;
    fprintf(stderr, "cuSKY summary: %s, %ld dense Schur handle(s), largest m %d, peak device memory in use %.2f GB\n",
            name, s->handles, s->max_m, s->peak_used / 1e9);
    fprintf(stderr, "cuSKY summary: uploads %ld (%.2f GB, %.3f s, %.1f GB/s; page-locking %.3f s), device assemblies %ld, mirror (and host copies) %.3f s\n",
            s->uploads, s->bytes_up / 1e9, s->t_upload, s->bytes_up / 1e9 / (s->t_upload + 1e-12), s->t_register, s->n_devasm, s->t_mirror);
    fprintf(stderr, "cuSKY summary: FP64 Cholesky %ld (%ld failed) %.3f s, FP32 Cholesky %ld (%ld failed) %.3f s, loads %.3f s\n",
            s->fact_d, s->fact_d_fail, s->t_fact_d, s->fact_f, s->fact_f_fail, s->t_fact_f, s->t_load);
    fprintf(stderr, "cuSKY summary: solves %ld calls / %ld columns %.3f s, products %ld calls / %ld columns %.3f s, triangular %ld %.3f s\n",
            s->prec_calls, s->prec_cols, s->t_prec, s->mv_calls, s->mv_cols, s->t_mv, s->lhat_calls, s->t_lhat);
}
