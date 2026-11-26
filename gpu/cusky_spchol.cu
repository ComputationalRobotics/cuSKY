// cuSKY structured Direct IPM (2026-11-23): GPU numeric factorization and solves for BRISK's supernodal sparse Cholesky.
// See cusky_spchol.h. The method:
//   * BRISK's symbolic analysis gives the supernodes k (columns ss[k] .. ss[k+1]-1, sorted row list prow + prp[k] of
//     pnr[k] rows, the first w_k the supernode's own columns), their dense column-major panels (pnr[k] x w_k at
//     pbase[k]) and the supernodal elimination tree (spar[k] > k).
//   * Multifrontal: the front of k is its panel plus a trailing update matrix U_k ((nr-w) x (nr-w), lower part). The
//     children's U are added into the parent's front (extend-add through the positions of the child's rows in the
//     parent's row list), then the panel is factored (diagonal block, rows below by trsm, BRISK's tiny-pivot rule) and
//     U_k -= L_below L_below'. All arithmetic of one level of the tree (its height above the leaves) is independent:
//     levels run in order, the fronts of a level together (small fronts: one kernel launch; large: cuBLAS on 4 streams).
//   * Deterministic: the extend-adds into one parent are applied child by child in increasing child order (one launch per
//     child slot), no atomics in the arithmetic; cuBLAS gives the same bits for the same calls.
//   * With an ordering that eliminates the interiors of a chain first, the interfaces in cyclic-reduction order and the
//     border last (cusky_struct.c), this is the exact Schur condensation S = H_RR - sum F_j' D_j^-1 F_j (by factors and
//     triangular solves, no inverse) followed by block cyclic reduction on the interface chain; recovery = the solves.
// Build: nvcc (build.sh). Instrumentation: cusky_sp_print.
#include "cusky_gpu.h"
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <vector>
#include <algorithm>
#include <chrono>
#include <string>
#include <map>
#include <omp.h>
#include <thread>
#include "cusky_spchol.h"

namespace {

const int NSTREAM = 4;
const int NB = 64;                 // diagonal block of the large-front path (BRISK's chol_tiny_blocked_f: 64)
const int SMALL_W = 32, SMALL_NR = 256;
int g_nb2 = -1;                    // the strip width of the two-level blocking (CUSKY_SPGPU_NB2, default 256; 64 = one level)
int g_pinned = -1;                 // pinned staged transfers (CUSKY_SPGPU_PINNED, default 1)
const size_t STG = (size_t)8 << 20;   // doubles per staging chunk (64 MB)

struct Stats {
    long nfact = 0, nfail_pd = 0, nsolve_calls = 0, nsolve_rhs = 0, nplans = 0, ngraph = 0, ndown = 0, nflush = 0;
    double t_down = 0, gb_up = 0, gb_down = 0, t_mv = 0; long nmv = 0;
    std::map<std::string, long> fallback;          // reasons
    double t_plan = 0, t_h2d = 0, t_kern = 0, t_d2h = 0, t_solve = 0, flops = 0;
    double max_dev_gb = 0;
    std::map<std::string, double> notes;
    // the last plan
    int ns = 0, H = 0, nsmall = 0, nlarge = 0, maxnr = 0, maxw = 0; long m = 0; double pan_gb = 0, u_gb = 0, u_total_gb = 0;
};
Stats g_st;

double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

int g_avail = -1;
cudaStream_t g_stream[NSTREAM];
cublasHandle_t g_h[NSTREAM];
cudaEvent_t g_ev[NSTREAM + 1];
void *g_cublas_ws[NSTREAM] = {};

struct Plan {
    long uid = -1; int m = 0, ns = 0, H = 0; bool ok = false; const char *why = "";
    size_t pansz = 0, arena = 0; double flops = 0;
    std::vector<int> ss, pnr, prp, spar, level;
    std::vector<size_t> pbase;
    std::vector<int> lvsmall_ptr, lvsmall, lvlarge_ptr, lvlarge;
    std::vector<size_t> uoff, chunkoff, chunksz;
    std::vector<int> relptr, lvslot;
    std::vector<int> slotptr;
    int maxrest = 0, solve_streams = 1;
    // device
    int *d_ss = nullptr, *d_pnr = nullptr, *d_spar = nullptr, *d_relptr = nullptr, *d_rel = nullptr, *d_small = nullptr, *d_prp = nullptr, *d_rows = nullptr;
    size_t *d_pbase = nullptr, *d_uoff = nullptr, *d_diagoff = nullptr;
    int2 *d_tasks = nullptr;
    double *d_d0 = nullptr; unsigned char *d_dflag = nullptr, *d_tflag = nullptr;
    int *d_cnt = nullptr;                // [0] tiny pivots, [1] failed pivots
    // the solve
    double *d_x = nullptr, *d_t = nullptr; int xcap = 0;
    cudaGraphExec_t gexec = nullptr; double *g_pan = nullptr; int g_ok = 0;
    long fgen = -1;                      // the generation of the factor on the device (-1: none)
    // the product with M on the device (cusky_sp_mv): row chunks, the rows' occurrences below other supernodes, the column map
    bool mv_ready = false; int nmvtask = 0; int2 *d_mvtask = nullptr; int *d_occp = nullptr, *d_occi = nullptr, *d_snof = nullptr;
    double *d_mvbuf = nullptr;           // x, y1, ya1, y2, ya2, y, ya (m each), T, TA (relptr[ns] each)
    long last_use = 0;
};
std::vector<Plan *> g_plans;
long g_use = 0;
double *d_pan = nullptr; size_t d_pan_cap = 0;          // the panels (shared by the plans: the last factored one)
double *d_U = nullptr; size_t d_U_cap = 0;
double *d_M = nullptr; size_t d_M_cap = 0;               // the assembled values of the last GPU factorization (cusky_sp_mv)
long g_M_uid = -1;
int g_mv_on = -1;
long g_pan_uid = -1;                                     // whose factor d_pan holds
double *h_stage = nullptr; size_t h_stage_cap = 0;      // pinned staging for the solves
double *g_stg[2] = {nullptr, nullptr}; cudaEvent_t g_stg_ev[2];   // pinned double buffer of the factor's transfers
struct Owner { long uid = -1, fgen = -1; double *pan = nullptr; size_t pansz = 0; int *stale = nullptr; };
Owner g_owner;                                           // the factor left on the device with a stale host copy

// a copy by 8 threads of its own (the caller may run inside an OpenMP region, where a nested team would have one thread)
void par_copy(double *dst, const double *src, size_t n) {
    const int T = n >= ((size_t)1 << 20) ? 8 : 1;
    if (T == 1) { memcpy(dst, src, sizeof(double) * n); return; }
    std::thread th[8];
    const size_t per = (n + T - 1) / T;
    for (int t = 0; t < T; t++) { const size_t a = std::min(n, (size_t)t * per), l = std::min(per, n - a); th[t] = std::thread([=] { if (l) memcpy(dst + a, src + a, sizeof(double) * l); }); }
    for (int t = 0; t < T; t++) th[t].join();
}
bool stg_ok() {
    if (g_pinned < 0) { const char *e = getenv("CUSKY_SPGPU_PINNED"); g_pinned = !(e && atoi(e) == 0); }
    if (!g_pinned) return false;
    if (g_stg[0]) return true;
    for (int i = 0; i < 2; i++) {
        if (cudaMallocHost(&g_stg[i], sizeof(double) * STG) != cudaSuccess) { cudaGetLastError(); g_pinned = 0; return false; }
        cudaEventCreateWithFlags(&g_stg_ev[i], cudaEventDisableTiming);
    }
    return true;
}
// host -> device through the pinned double buffer: the copy of chunk i+1 into one buffer overlaps the DMA of chunk i
cudaError_t h2d(double *d, const double *h, size_t n, cudaStream_t s, int registered) {
    g_st.gb_up += 8e-9 * (double)n;
    if (registered) { cudaError_t e = cudaMemcpyAsync(d, h, sizeof(double) * n, cudaMemcpyHostToDevice, s); return e != cudaSuccess ? e : cudaStreamSynchronize(s); }
    if (!stg_ok()) return cudaMemcpy(d, h, sizeof(double) * n, cudaMemcpyHostToDevice);
    for (size_t off = 0, i = 0; off < n; off += STG, i++) {
        const size_t len = std::min(STG, n - off); const int b = (int)(i & 1);
        cudaError_t e = cudaEventSynchronize(g_stg_ev[b]); if (e != cudaSuccess) return e;
        par_copy(g_stg[b], h + off, len);
        if ((e = cudaMemcpyAsync(d + off, g_stg[b], sizeof(double) * len, cudaMemcpyHostToDevice, s)) != cudaSuccess) return e;
        if ((e = cudaEventRecord(g_stg_ev[b], s)) != cudaSuccess) return e;
    }
    return cudaStreamSynchronize(s);
}
// device -> host: the DMA of chunk i+1 into one buffer overlaps the copy of chunk i out of the other
cudaError_t d2h(double *h, const double *d, size_t n, cudaStream_t s) {
    g_st.gb_down += 8e-9 * (double)n;
    if (!stg_ok()) return cudaMemcpy(h, d, sizeof(double) * n, cudaMemcpyDeviceToHost);
    const size_t nch = (n + STG - 1) / STG;
    cudaError_t e = cudaStreamSynchronize(s); if (e != cudaSuccess) return e;
    for (size_t i = 0; i < nch; i++) {
        const int b = (int)(i & 1);
        if (i == 0) {
            if ((e = cudaMemcpyAsync(g_stg[0], d, sizeof(double) * std::min(STG, n), cudaMemcpyDeviceToHost, s)) != cudaSuccess) return e;
            if ((e = cudaEventRecord(g_stg_ev[0], s)) != cudaSuccess) return e;
        }
        if (i + 1 < nch) {
            const size_t o2 = (i + 1) * STG, l2 = std::min(STG, n - o2); const int b2 = (int)((i + 1) & 1);
            if ((e = cudaMemcpyAsync(g_stg[b2], d + o2, sizeof(double) * l2, cudaMemcpyDeviceToHost, s)) != cudaSuccess) return e;
            if ((e = cudaEventRecord(g_stg_ev[b2], s)) != cudaSuccess) return e;
        }
        if ((e = cudaEventSynchronize(g_stg_ev[b])) != cudaSuccess) return e;
        const size_t off = i * STG; par_copy(h + off, g_stg[b], std::min(STG, n - off));
    }
    return cudaSuccess;
}

#define CKR(x, w) do { cudaError_t e_ = (x); if (e_ != cudaSuccess) { why_s = w; fprintf(stderr, "cuSKY sparse GPU: %s: %s (%s:%d)\n", w, cudaGetErrorString(e_), __FILE__, __LINE__); goto fail; } } while (0)
#define CKB(x, w) do { cublasStatus_t s_ = (x); if (s_ != CUBLAS_STATUS_SUCCESS) { why_s = w; fprintf(stderr, "cuSKY sparse GPU: %s: cuBLAS status %d (%s:%d)\n", w, (int)s_, __FILE__, __LINE__); goto fail; } } while (0)

// ------------------------------------------------------------------------------------------------------------ kernels
// the pivot rule of BRISK (sparsechol.c: fnode_factor's column loop for w <= 96, chol_tiny_blocked_f with 10 tinypiv
// above; tiny_replace): returns the pivot to take, drop = 1 when the column is dropped (1e128, zeroed below)
__device__ __forceinline__ double piv_rule(double d, double d0, double thr, double treg, double tfloor, int tiny, int *drop, int *kept, int *cnt) {
    *drop = 0; *kept = 0;
    if (tiny) {
        if (!(d > thr * d0) || !(d > 0)) {
            atomicAdd(&cnt[0], 1);
            if (treg > 0 && d0 > 0) { d = fmax(treg * d0, tfloor); *kept = 1; }
            else { d = 1e128; *drop = 1; }
        }
    } else if (!(d > 0)) { atomicAdd(&cnt[1], 1); d = 1.0; }
    return d;
}

// d0[j] = |assembled diagonal|, then the shift (BRISK's fnode: d += shift * (|d| > 0 ? |d| : 1))
__global__ void k_diag_prep(double *pan, const size_t *diagoff, int m, double shift, double *d0) {
    for (int j = blockIdx.x * blockDim.x + threadIdx.x; j < m; j += gridDim.x * blockDim.x) {
        double *d = pan + diagoff[j];
        const double v = *d;
        d0[j] = fabs(v);
        if (shift != 0) *d = v + shift * (fabs(v) > 0 ? fabs(v) : 1.0);
    }
}

// extend-add of child slot: task (c, b) adds column b of U_c (rows a >= b) into the parent's front
__global__ void k_extend_add(const int2 *tasks, int ntask, const int *ss, const int *pnr, const int *spar, const size_t *pbase,
                             const size_t *uoff, const int *relptr, const int *rel, double *pan, double *U) {
    for (int t = blockIdx.x; t < ntask; t += gridDim.x) {
        const int c = tasks[t].x, b = tasks[t].y;
        const int wc = ss[c + 1] - ss[c], nuc = pnr[c] - wc, p = spar[c];
        const int wp = ss[p + 1] - ss[p], nrp = pnr[p], nup = nrp - wp;
        const double *Uc = U + uoff[c] + (size_t)b * nuc;
        const int *rl = rel + relptr[c];
        const int rb = rl[b];
        if (rb < wp) {
            double *dst = pan + pbase[p] + (size_t)rb * nrp;
            for (int a = b + threadIdx.x; a < nuc; a += blockDim.x) dst[rl[a]] += Uc[a];
        } else {
            double *dst = U + uoff[p] + (size_t)(rb - wp) * nup;
            for (int a = b + threadIdx.x; a < nuc; a += blockDim.x) dst[rl[a] - wp] += Uc[a];
        }
    }
}

// small fronts (w <= SMALL_W, nr <= SMALL_NR): one block per front, the panel by columns (right-looking), then U
__global__ void k_small_fronts(const int *list, int n, const int *ss, const int *pnr, const size_t *pbase, const size_t *uoff,
                               double *pan, double *U, const double *d0, double tinypiv, double treg, double tfloor, int tiny,
                               unsigned char *tflag, int *cnt) {
    __shared__ double s_il; __shared__ int s_drop;
    const int tid = threadIdx.x, nt = blockDim.x;
    for (int q = blockIdx.x; q < n; q += gridDim.x) {
        const int k = list[q], j0 = ss[k], w = ss[k + 1] - j0, nr = pnr[k], nu = nr - w;
        double *P = pan + pbase[k];
        const double thr = (w > 96 ? 10.0 : 1.0) * tinypiv;
        for (int c = 0; c < w; c++) {
            if (tid == 0) {
                int drop, kept;
                double d = piv_rule(P[c + (size_t)c * nr], d0[j0 + c], thr, treg, tfloor, tiny, &drop, &kept, cnt);
                if (kept && tflag) tflag[j0 + c] = 1;
                const double l = sqrt(d);
                P[c + (size_t)c * nr] = l; s_il = 1.0 / l; s_drop = drop;
            }
            __syncthreads();
            double *col = P + (size_t)c * nr;
            for (int r = c + 1 + tid; r < nr; r += nt) col[r] = s_drop ? 0.0 : col[r] * s_il;
            __syncthreads();
            const int n2 = w - c - 1;
            for (int idx = tid; idx < n2 * nr; idx += nt) {
                const int j = c + 1 + idx / nr, r = idx % nr;
                if (r >= j) P[r + (size_t)j * nr] -= col[r] * col[j];
            }
            __syncthreads();
        }
        if (nu > 0) {
            double *Uk = U + uoff[k];
            const double *Lb = P + w;
            for (int idx = tid; idx < nu * nu; idx += nt) {
                const int a = idx % nu, b = idx / nu;
                if (a < b) continue;
                double s = 0;
                for (int c = 0; c < w; c++) s += Lb[a + (size_t)c * nr] * Lb[b + (size_t)c * nr];
                Uk[a + (size_t)b * nu] -= s;
            }
        }
        __syncthreads();
    }
}

// the diagonal block (b <= NB) of a large front, in shared memory, with the pivot rule; dflag[c] = dropped
__global__ void k_diag_block(double *A, int ld, int b, const double *d0, double thr, double treg, double tfloor, int tiny,
                             unsigned char *dflag, unsigned char *tflag, int *cnt) {
    __shared__ double s[NB * (NB + 1)];
    __shared__ double s_il; __shared__ int s_drop;
    const int tid = threadIdx.x, nt = blockDim.x, L = NB + 1;
    for (int idx = tid; idx < b * b; idx += nt) { const int r = idx % b, c = idx / b; if (r >= c) s[r + c * L] = A[r + (size_t)c * ld]; }
    __syncthreads();
    for (int c = 0; c < b; c++) {
        if (tid == 0) {
            int drop, kept;
            double d = piv_rule(s[c + c * L], d0[c], thr, treg, tfloor, tiny, &drop, &kept, cnt);
            if (kept && tflag) tflag[c] = 1;
            const double l = sqrt(d);
            s[c + c * L] = l; s_il = 1.0 / l; s_drop = drop; dflag[c] = (unsigned char)drop;
        }
        __syncthreads();
        for (int r = c + 1 + tid; r < b; r += nt) s[r + c * L] = s_drop ? 0.0 : s[r + c * L] * s_il;
        __syncthreads();
        const int n2 = b - c - 1;
        for (int idx = tid; idx < n2 * n2; idx += nt) {
            const int r = c + 1 + idx % n2, j = c + 1 + idx / n2;
            if (r >= j) s[r + j * L] -= s[r + c * L] * s[j + c * L];
        }
        __syncthreads();
    }
    for (int idx = tid; idx < b * b; idx += nt) { const int r = idx % b, c = idx / b; if (r >= c) A[r + (size_t)c * ld] = s[r + c * L]; }
}

// the rows below a diagonal block in the columns of dropped pivots: exactly zero (as BRISK)
__global__ void k_zero_dropped(double *B, int ld, int rows, int b, const unsigned char *dflag) {
    for (int c = blockIdx.y; c < b; c += gridDim.y) {
        if (!dflag[c]) continue;
        double *col = B + (size_t)c * ld;
        for (int r = blockIdx.x * blockDim.x + threadIdx.x; r < rows; r += gridDim.x * blockDim.x) col[r] = 0.0;
    }
}

// Forward scatters run in order. Backward gathers for independent fronts can overlap.
__global__ void k_scatter_sub(double *x, int ldx, const int *rows, const double *t, int ldt, int rest, int nrhs) {
    for (int c = blockIdx.y; c < nrhs; c += gridDim.y)
        for (int q = blockIdx.x * blockDim.x + threadIdx.x; q < rest; q += gridDim.x * blockDim.x) x[rows[q] + (size_t)c * ldx] -= t[q + (size_t)c * ldt];
}
__global__ void k_gather(const double *x, int ldx, const int *rows, double *t, int ldt, int rest, int nrhs) {
    for (int c = blockIdx.y; c < nrhs; c += gridDim.y)
        for (int q = blockIdx.x * blockDim.x + threadIdx.x; q < rest; q += gridDim.x * blockDim.x) t[q + (size_t)c * ldt] = x[rows[q] + (size_t)c * ldx];
}

// the product y = M x, ya = |M||x| (M symmetric, its lower part in the panels; permuted order), deterministic:
// rows: each panel row q: the entries left of the diagonal (c <= q in the diagonal block, every column below it) times x
//   -> y1 (own rows) or T (rows below: an ancestor's column), combined per row in a fixed order (k_mv_combine);
// columns: each column c: its entries strictly below the diagonal times x at their rows -> y2 (one warp per column)
__global__ void k_mv_rows(const int2 *tasks, int ntask, const int *ss, const int *pnr, const size_t *pbase, const int *relptr,
                          const double *M, const double *x, double *y1, double *ya1, double *T, double *TA) {
    for (int t = blockIdx.x; t < ntask; t += gridDim.x) {
        const int k = tasks[t].x, q = tasks[t].y + threadIdx.x;
        const int j0 = ss[k], w = ss[k + 1] - j0, nr = pnr[k];
        if (q >= nr) continue;
        const double *P = M + pbase[k];
        const int cmax = q < w ? q : w - 1;
        double s = 0, sa = 0;
        for (int c = 0; c <= cmax; c++) { const double v = P[q + (size_t)c * nr], xv = x[j0 + c]; s += v * xv; sa += fabs(v) * fabs(xv); }
        if (q < w) { y1[j0 + q] = s; ya1[j0 + q] = sa; }
        else { T[relptr[k] + q - w] = s; TA[relptr[k] + q - w] = sa; }
    }
}
__global__ void k_mv_cols(int m, const int *snof, const int *ss, const int *pnr, const size_t *pbase, const int *prp, const int *rows,
                          const double *M, const double *x, double *y2, double *ya2) {
    const int lane = threadIdx.x & 31, wpb = blockDim.x >> 5;
    for (int j = blockIdx.x * wpb + (threadIdx.x >> 5); j < m; j += gridDim.x * wpb) {
        const int k = snof[j], j0 = ss[k], c = j - j0, nr = pnr[k];
        const double *col = M + pbase[k] + (size_t)c * nr; const int *rw = rows + prp[k];
        double s = 0, sa = 0;
        for (int q = c + 1 + lane; q < nr; q += 32) { const double v = col[q], xv = x[rw[q]]; s += v * xv; sa += fabs(v) * fabs(xv); }
        for (int o = 16; o > 0; o >>= 1) { s += __shfl_down_sync(0xffffffffu, s, o); sa += __shfl_down_sync(0xffffffffu, sa, o); }
        if (lane == 0) { y2[j] = s; ya2[j] = sa; }
    }
}
__global__ void k_mv_combine(int m, const int *occp, const int *occi, const double *T, const double *TA, const double *y1, const double *ya1,
                             const double *y2, const double *ya2, double *y, double *ya) {
    for (int i = blockIdx.x * blockDim.x + threadIdx.x; i < m; i += gridDim.x * blockDim.x) {
        double s = y1[i] + y2[i], sa = ya1[i] + ya2[i];
        for (int o = occp[i]; o < occp[i + 1]; o++) { s += T[occi[o]]; sa += TA[occi[o]]; }
        y[i] = s; ya[i] = sa;
    }
}

// ------------------------------------------------------------------------------------------------------------- setup
int avail() {
    if (!cusky_gpu_enabled()) return 0;
    if (g_avail >= 0) return g_avail;
    g_avail = 0;
    int n = 0;
    if (cudaGetDeviceCount(&n) != cudaSuccess || n < 1) { cudaGetLastError(); return 0; }
    for (int i = 0; i < NSTREAM; i++) {
        if (cudaStreamCreateWithFlags(&g_stream[i], cudaStreamNonBlocking) != cudaSuccess) return 0;
        if (cublasCreate(&g_h[i]) != CUBLAS_STATUS_SUCCESS) return 0;
        cublasSetStream(g_h[i], g_stream[i]);
        cublasSetPointerMode(g_h[i], CUBLAS_POINTER_MODE_HOST);
    }
    for (int i = 0; i <= NSTREAM; i++) cudaEventCreateWithFlags(&g_ev[i], cudaEventDisableTiming);
    // Independent cuBLAS workspaces make multi-stream graph capture reproducible.
    const size_t workspace_bytes = (size_t)32 << 20;
    for (int i = 0; i < NSTREAM; ++i) {
        if (cudaMalloc(&g_cublas_ws[i], workspace_bytes) == cudaSuccess)
            cublasSetWorkspace(g_h[i], g_cublas_ws[i], workspace_bytes);
        else cudaGetLastError();  // cuBLAS can still use its default workspace
    }
    g_avail = 1;
    return 1;
}

void plan_free_dev(Plan *P) {
    cudaFree(P->d_ss); cudaFree(P->d_pnr); cudaFree(P->d_spar); cudaFree(P->d_relptr); cudaFree(P->d_rel); cudaFree(P->d_small);
    cudaFree(P->d_prp); cudaFree(P->d_rows); cudaFree(P->d_pbase); cudaFree(P->d_uoff); cudaFree(P->d_diagoff); cudaFree(P->d_tasks);
    cudaFree(P->d_d0); cudaFree(P->d_dflag); cudaFree(P->d_tflag); cudaFree(P->d_cnt); cudaFree(P->d_x); cudaFree(P->d_t);
    cudaFree(P->d_mvtask); cudaFree(P->d_occp); cudaFree(P->d_occi); cudaFree(P->d_snof); cudaFree(P->d_mvbuf);
    if (P->gexec) cudaGraphExecDestroy(P->gexec);
    *P = Plan();
}

template <class T> bool upload(T **d, const T *h, size_t n) {
    if (cudaMalloc((void **)d, sizeof(T) * (n ? n : 1)) != cudaSuccess) return false;
    return n == 0 || cudaMemcpy(*d, h, sizeof(T) * n, cudaMemcpyHostToDevice) == cudaSuccess;
}

Plan *build_plan(const CuskySpView *V) {
    const double t0 = now();
    Plan *P = new Plan();
    P->uid = V->uid; P->m = V->m; P->ns = V->ns; P->pansz = V->pansz;
    const int ns = V->ns, m = V->m;
    P->ss.assign(V->ss, V->ss + ns + 1); P->pnr.assign(V->pnr, V->pnr + ns); P->prp.assign(V->prp, V->prp + ns);
    P->spar.assign(V->spar, V->spar + ns); P->pbase.assign(V->pbase, V->pbase + ns);
    // the tree: parents after children, levels (height above the leaves)
    P->level.assign(ns, 0);
    std::vector<int> nch(ns, 0);
    for (int k = 0; k < ns; k++) {
        const int p = P->spar[k];
        const int w = P->ss[k + 1] - P->ss[k], nr = P->pnr[k];
        if (w < 1 || nr < w) { P->why = "supernode layout"; return P; }
        if (p >= 0 && p <= k) { P->why = "tree order (parent before child)"; return P; }
        if ((p < 0) != (nr == w)) { P->why = "tree vs rows"; return P; }
        if (p >= 0) { P->level[p] = std::max(P->level[p], P->level[k] + 1); nch[p]++; }
        P->maxrest = std::max(P->maxrest, nr - w);
    }
    int H = 0; for (int k = 0; k < ns; k++) H = std::max(H, P->level[k] + 1);
    P->H = H;
    // children by parent, ascending
    std::vector<int> chp(ns + 1, 0), chi(ns > 0 ? ns : 1);
    for (int k = 0; k < ns; k++) chp[k + 1] = chp[k] + nch[k];
    { std::vector<int> f(chp.begin(), chp.end() - 1); for (int k = 0; k < ns; k++) if (P->spar[k] >= 0) chi[f[P->spar[k]]++] = k; }
    // the child's below rows in the parent's row list
    P->relptr.assign(ns + 1, 0);
    for (int k = 0; k < ns; k++) P->relptr[k + 1] = P->relptr[k] + (P->pnr[k] - (P->ss[k + 1] - P->ss[k]));
    std::vector<int> rel((size_t)P->relptr[ns] + 1);
    for (int k = 0; k < ns; k++) {
        const int p = P->spar[k]; if (p < 0) continue;
        const int w = P->ss[k + 1] - P->ss[k], nr = P->pnr[k];
        const int *rk = V->prow + V->prp[k], *rp = V->prow + V->prp[p];
        const int nrp = P->pnr[p];
        int q = 0;
        for (int a = w; a < nr; a++) {
            const int r = rk[a];
            while (q < nrp && rp[q] < r) q++;
            if (q >= nrp || rp[q] != r) { P->why = "child rows not in the parent's"; return P; }
            rel[P->relptr[k] + a - w] = q;
        }
    }
    // levels: small and large fronts
    std::vector<std::vector<int>> lvs(H), lvl(H), lvall(H);
    for (int k = 0; k < ns; k++) {
        const int w = P->ss[k + 1] - P->ss[k], nr = P->pnr[k];
        (w <= SMALL_W && nr <= SMALL_NR ? lvs : lvl)[P->level[k]].push_back(k);
        lvall[P->level[k]].push_back(k);
        g_st.maxnr = std::max(g_st.maxnr, nr); g_st.maxw = std::max(g_st.maxw, w);
        P->flops += (double)w * w * w / 3.0 + (double)(nr - w) * w * w + (double)(nr - w) * (nr - w) * w;
    }
    int nsmall = 0, nlarge = 0;
    P->lvsmall_ptr.push_back(0); P->lvlarge_ptr.push_back(0);
    for (int h = 0; h < H; h++) {
        for (int k : lvs[h]) P->lvsmall.push_back(k);
        for (int k : lvl[h]) P->lvlarge.push_back(k);
        P->lvsmall_ptr.push_back((int)P->lvsmall.size()); P->lvlarge_ptr.push_back((int)P->lvlarge.size());
        P->solve_streams = std::max(P->solve_streams, std::min(NSTREAM, (int)lvl[h].size()));
        nsmall += (int)lvs[h].size(); nlarge += (int)lvl[h].size();
    }
    // U: one chunk per level, live from its level until its last parent's assembly; first fit in one arena
    P->uoff.assign(ns, 0); P->chunkoff.assign(H, 0); P->chunksz.assign(H, 0);
    std::vector<int> last(H, -1);
    double utot = 0;
    for (int h = 0; h < H; h++) {
        size_t sz = 0;
        for (int k : lvall[h]) { const size_t nu = (size_t)(P->pnr[k] - (P->ss[k + 1] - P->ss[k])); P->uoff[k] = sz; sz += nu * nu; if (P->spar[k] >= 0) last[h] = std::max(last[h], P->level[P->spar[k]]); }
        P->chunksz[h] = sz; utot += (double)sz;
    }
    {
        struct Iv { size_t off, sz; int last; };
        std::vector<Iv> live;
        size_t top = 0;
        for (int h = 0; h < H; h++) {
            live.erase(std::remove_if(live.begin(), live.end(), [h](const Iv &v) { return v.last < h; }), live.end());
            if (P->chunksz[h] == 0) { P->chunkoff[h] = 0; continue; }
            std::sort(live.begin(), live.end(), [](const Iv &a, const Iv &b) { return a.off < b.off; });
            size_t cand = 0;
            for (const Iv &v : live) { if (cand + P->chunksz[h] <= v.off) break; cand = std::max(cand, v.off + v.sz); }
            P->chunkoff[h] = cand; top = std::max(top, cand + P->chunksz[h]);
            live.push_back({cand, P->chunksz[h], last[h]});
        }
        P->arena = top;
    }
    for (int k = 0; k < ns; k++) P->uoff[k] += P->chunkoff[P->level[k]];
    // assembly tasks: level h (parents at h), slot t (their t-th child), columns b of the child's U
    std::vector<int2> tasks;
    P->lvslot.push_back(0); P->slotptr.push_back(0);
    for (int h = 0; h < H; h++) {
        int maxc = 0;
        for (int p : lvall[h]) maxc = std::max(maxc, nch[p]);
        for (int t = 0; t < maxc; t++) {
            for (int p : lvall[h]) {
                if (nch[p] <= t) continue;
                const int c = chi[chp[p] + t];
                const int nuc = P->pnr[c] - (P->ss[c + 1] - P->ss[c]);
                for (int b = 0; b < nuc; b++) tasks.push_back(make_int2(c, b));
            }
            P->slotptr.push_back((int)tasks.size());
        }
        P->lvslot.push_back((int)P->slotptr.size() - 1);
    }
    // the diagonals' offsets
    std::vector<size_t> diagoff(m > 0 ? m : 1);
    for (int k = 0; k < ns; k++) { const int j0 = P->ss[k], w = P->ss[k + 1] - j0, nr = P->pnr[k]; for (int c = 0; c < w; c++) diagoff[j0 + c] = P->pbase[k] + (size_t)c * nr + c; }
    // device copies
    bool ok = upload(&P->d_ss, P->ss.data(), (size_t)ns + 1) && upload(&P->d_pnr, P->pnr.data(), (size_t)ns) && upload(&P->d_spar, P->spar.data(), (size_t)ns)
           && upload(&P->d_relptr, P->relptr.data(), (size_t)ns + 1) && upload(&P->d_rel, rel.data(), rel.size()) && upload(&P->d_small, P->lvsmall.data(), P->lvsmall.size())
           && upload(&P->d_prp, V->prp, (size_t)ns) && upload(&P->d_rows, V->prow, (size_t)(V->prp[ns - 1] + V->pnr[ns - 1]))
           && upload(&P->d_pbase, P->pbase.data(), (size_t)ns) && upload(&P->d_uoff, P->uoff.data(), (size_t)ns) && upload(&P->d_diagoff, diagoff.data(), (size_t)m)
           && upload(&P->d_tasks, tasks.data(), tasks.size());
    ok = ok && cudaMalloc(&P->d_d0, sizeof(double) * (m + 1)) == cudaSuccess && cudaMalloc(&P->d_dflag, (size_t)m + 1) == cudaSuccess
            && cudaMalloc(&P->d_tflag, (size_t)m + 1) == cudaSuccess && cudaMalloc(&P->d_cnt, sizeof(int) * 4) == cudaSuccess;
    if (!ok) { cudaGetLastError(); plan_free_dev(P); P->uid = V->uid; P->why = "device memory (plan)"; return P; }
    P->ok = true;
    g_st.nplans++; g_st.ns = ns; g_st.H = H; g_st.nsmall = nsmall; g_st.nlarge = nlarge; g_st.m = m;
    g_st.pan_gb = 8.0 * (double)P->pansz / 1e9; g_st.u_gb = 8.0 * (double)P->arena / 1e9; g_st.u_total_gb = 8.0 * utot / 1e9;
    g_st.t_plan += now() - t0;
    if (getenv("CUSKY_SPGPU_VERBOSE"))
        printf("   [cuSKY sparse GPU plan: m %d, %d supernodes, %d levels, %d small / %d large fronts, largest %d rows x %d columns, "
               "panels %.2f GB, U arena %.2f GB (%.2f GB without reuse), %zu assembly tasks, %.3g flops, %.2f s]\n",
               m, ns, H, nsmall, nlarge, g_st.maxnr, g_st.maxw, g_st.pan_gb, g_st.u_gb, g_st.u_total_gb, tasks.size(), P->flops, now() - t0);
    return P;
}

Plan *get_plan(const CuskySpView *V) {
    for (Plan *P : g_plans) if (P->uid == V->uid && P->m == V->m && P->ns == V->ns && P->pansz == V->pansz) { P->last_use = ++g_use; return P; }
    if (g_plans.size() >= 4) {      // the least recently used goes
        size_t lru = 0; for (size_t i = 1; i < g_plans.size(); i++) if (g_plans[i]->last_use < g_plans[lru]->last_use) lru = i;
        if (g_plans[lru]->uid == g_pan_uid) g_pan_uid = -1;
        plan_free_dev(g_plans[lru]); delete g_plans[lru]; g_plans.erase(g_plans.begin() + lru);
    }
    Plan *P = build_plan(V); P->last_use = ++g_use; g_plans.push_back(P);
    return P;
}

bool ensure(double **d, size_t *cap, size_t need) {
    if (*cap >= need && *d) return true;
    if (*d) { cudaFree(*d); *d = nullptr; *cap = 0; }
    if (cudaMalloc((void **)d, sizeof(double) * (need ? need : 1)) != cudaSuccess) { cudaGetLastError(); *d = nullptr; return false; }
    *cap = need;
    return true;
}

}  // namespace

extern "C" int cusky_sp_available(void) { return avail(); }

extern "C" int cusky_sp_factor(const CuskySpView *V, int *ntiny, const char **why) {
    const char *why_s = "";
    *ntiny = 0;
    if (!avail()) { *why = "no CUDA device"; return 2; }
    if (V->ns < 1 || V->m < 1) { *why = "empty"; return 2; }
    if (g_owner.uid >= 0 && g_owner.uid != V->uid) {      // another factor's host copy is stale: download it first
        if (g_owner.stale && *g_owner.stale && g_pan_uid == g_owner.uid) {
            const double tf = now();
            if (d2h(g_owner.pan, d_pan, g_owner.pansz, g_stream[0]) == cudaSuccess) { *g_owner.stale = 0; g_st.nflush++; }
            else { cudaGetLastError(); fprintf(stderr, "cuSKY sparse GPU: the flush of a stale host factor failed\n"); }
            g_st.t_down += now() - tf;
        }
        g_owner = Owner();
    }
    Plan *P = get_plan(V);
    if (!P->ok) { *why = P->why; return 2; }
    {
        size_t fr = 0, to = 0; cudaMemGetInfo(&fr, &to);
        const double need = 8.0 * ((double)(d_pan_cap >= P->pansz ? 0 : P->pansz) + (double)(d_U_cap >= P->arena ? 0 : P->arena));
        if (need > (double)fr - 2e9) { *why = "device memory"; return 2; }
    }
    if (!ensure(&d_pan, &d_pan_cap, P->pansz) || !ensure(&d_U, &d_U_cap, P->arena)) { *why = "device memory"; g_pan_uid = -1; return 2; }
    {
        const double dev = 8.0 * ((double)d_pan_cap + (double)d_U_cap) / 1e9; if (dev > g_st.max_dev_gb) g_st.max_dev_gb = dev;
        g_pan_uid = -1; P->fgen = -1;
        cudaStream_t s0 = g_stream[0];
        const int tiny = V->tinypiv > 0;
        if (g_nb2 < 0) { const char *e = getenv("CUSKY_SPGPU_NB2"); g_nb2 = e ? std::max(NB, atoi(e) / NB * NB) : 256; }
        const int nb2 = g_nb2;
        const double t0 = now();
        CKR(h2d(d_pan, V->pmat, P->pansz, s0, V->pmat_registered), "upload");
        if (g_mv_on < 0) { const char *e = getenv("CUSKY_SPGPU_MV"); g_mv_on = !(e && atoi(e) == 0); }
        g_M_uid = -1;
        if (g_mv_on && V->cache_products) {   // the values kept for the product with M (before the shift): when the device has room
            size_t fr = 0, to = 0; cudaMemGetInfo(&fr, &to);
            if ((d_M_cap >= P->pansz || (double)fr - 8.0 * (double)P->pansz > 4e9) && ensure(&d_M, &d_M_cap, P->pansz)) {
                CKR(cudaMemcpyAsync(d_M, d_pan, sizeof(double) * P->pansz, cudaMemcpyDeviceToDevice, s0), "copy of M");
                g_M_uid = P->uid;
            } else g_st.notes["product with M left to the CPU (device memory)"] += 1;
        }
        const double t1 = now();
        CKR(cudaMemsetAsync(P->d_cnt, 0, sizeof(int) * 4, s0), "memset");
        CKR(cudaMemsetAsync(P->d_tflag, 0, (size_t)P->m + 1, s0), "memset");
        k_diag_prep<<<std::min(4096, (P->m + 255) / 256), 256, 0, s0>>>(d_pan, P->d_diagoff, P->m, V->shift, P->d_d0);
        const double mone = -1.0, one = 1.0;
        for (int h = 0; h < P->H; h++) {
            if (P->chunksz[h]) CKR(cudaMemsetAsync(d_U + P->chunkoff[h], 0, sizeof(double) * P->chunksz[h], s0), "memset U");
            for (int sl = P->lvslot[h]; sl < P->lvslot[h + 1]; sl++) {
                const int a = P->slotptr[sl], n = P->slotptr[sl + 1] - a;
                if (n > 0) k_extend_add<<<std::min(n, 65535), 128, 0, s0>>>(P->d_tasks + a, n, P->d_ss, P->d_pnr, P->d_spar, P->d_pbase, P->d_uoff, P->d_relptr, P->d_rel, d_pan, d_U);
            }
            const int s_a = P->lvsmall_ptr[h], s_n = P->lvsmall_ptr[h + 1] - s_a;
            const int l_a = P->lvlarge_ptr[h], l_n = P->lvlarge_ptr[h + 1] - l_a;
            if (s_n > 0) k_small_fronts<<<std::min(s_n, 65535), 128, 0, s0>>>(P->d_small + s_a, s_n, P->d_ss, P->d_pnr, P->d_pbase, P->d_uoff, d_pan, d_U, P->d_d0,
                                                                              V->tinypiv, V->treg, V->tfloor, tiny, P->d_tflag, P->d_cnt);
            if (l_n > 0) {
                const int nstr = std::min(NSTREAM, l_n);
                if (nstr > 1) { CKR(cudaEventRecord(g_ev[0], s0), "event"); for (int i = 1; i < nstr; i++) CKR(cudaStreamWaitEvent(g_stream[i], g_ev[0], 0), "event"); }
                for (int i = 0; i < l_n; i++) {
                    const int k = P->lvlarge[l_a + i], si = i % nstr;
                    cudaStream_t st = g_stream[si]; cublasHandle_t hb = g_h[si];
                    const int j0 = P->ss[k], w = P->ss[k + 1] - j0, nr = P->pnr[k], nu = nr - w;
                    double *Pk = d_pan + P->pbase[k];
                    const double thr = (w > 96 ? 10.0 : 1.0) * V->tinypiv;
                    // strips of NB2 columns: inside a strip, diagonal blocks of NB (the pivot rule), the rows below by trsm and
                    // the strip's own columns updated by rank-NB products; then the columns right of the strip by one rank-NB2
                    // product (syrk on the square, gemm on the rows below)
                    for (int c0 = 0; c0 < w; c0 += nb2) {
                        const int b2 = std::min(nb2, w - c0);
                        for (int c1 = c0; c1 < c0 + b2; c1 += NB) {
                            const int b = std::min(NB, c0 + b2 - c1);
                            k_diag_block<<<1, 256, 0, st>>>(Pk + c1 + (size_t)c1 * nr, nr, b, P->d_d0 + j0 + c1, thr, V->treg, V->tfloor, tiny,
                                                           P->d_dflag + j0 + c1, P->d_tflag + j0 + c1, P->d_cnt);
                            const int below = nr - c1 - b;
                            if (below > 0) {
                                CKB(cublasDtrsm(hb, CUBLAS_SIDE_RIGHT, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_T, CUBLAS_DIAG_NON_UNIT, below, b, &one,
                                                Pk + c1 + (size_t)c1 * nr, nr, Pk + c1 + b + (size_t)c1 * nr, nr), "trsm");
                                if (tiny) { dim3 g(std::min((below + 255) / 256, 1024), std::min(b, 64)); k_zero_dropped<<<g, 256, 0, st>>>(Pk + c1 + b + (size_t)c1 * nr, nr, below, b, P->d_dflag + j0 + c1); }
                            }
                            const int tw1 = c0 + b2 - c1 - b;           // the strip's columns right of this block
                            if (tw1 > 0) {
                                CKB(cublasDsyrk(hb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, tw1, b, &mone, Pk + c1 + b + (size_t)c1 * nr, nr, &one,
                                                Pk + c1 + b + (size_t)(c1 + b) * nr, nr), "syrk");
                                const int rows = nr - c0 - b2;          // the rows below the strip
                                if (rows > 0) CKB(cublasDgemm(hb, CUBLAS_OP_N, CUBLAS_OP_T, rows, tw1, b, &mone, Pk + c0 + b2 + (size_t)c1 * nr, nr,
                                                              Pk + c1 + b + (size_t)c1 * nr, nr, &one, Pk + c0 + b2 + (size_t)(c1 + b) * nr, nr), "gemm");
                            }
                        }
                        const int tw = w - c0 - b2;
                        if (tw > 0) {
                            CKB(cublasDsyrk(hb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, tw, b2, &mone, Pk + c0 + b2 + (size_t)c0 * nr, nr, &one,
                                            Pk + c0 + b2 + (size_t)(c0 + b2) * nr, nr), "syrk");
                            if (nu > 0) CKB(cublasDgemm(hb, CUBLAS_OP_N, CUBLAS_OP_T, nu, tw, b2, &mone, Pk + w + (size_t)c0 * nr, nr, Pk + c0 + b2 + (size_t)c0 * nr, nr,
                                                        &one, Pk + w + (size_t)(c0 + b2) * nr, nr), "gemm");
                        }
                    }
                    if (nu > 0) CKB(cublasDsyrk(hb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, nu, w, &mone, Pk + w, nr, &one, d_U + P->uoff[k], nu), "syrk U");
                }
                if (nstr > 1) { for (int i = 1; i < nstr; i++) { CKR(cudaEventRecord(g_ev[i], g_stream[i]), "event"); CKR(cudaStreamWaitEvent(s0, g_ev[i], 0), "event"); } }
            }
        }
        CKR(cudaGetLastError(), "kernel launch");
        int cnt[4] = {0, 0, 0, 0};
        CKR(cudaMemcpyAsync(cnt, P->d_cnt, sizeof(int) * 4, cudaMemcpyDeviceToHost, s0), "counters");
        CKR(cudaStreamSynchronize(s0), "factorization");
        const double t2 = now();
        g_st.t_h2d += t1 - t0; g_st.t_kern += t2 - t1;
        if (cnt[1] > 0) { g_st.nfail_pd++; *why = "pivot <= 0 (not numerically positive definite)"; return 1; }
        if (V->download) { CKR(d2h(V->pan, d_pan, P->pansz, s0), "download"); g_st.ndown++; }
        if (V->tflag && V->treg > 0 && cnt[0] > 0) {
            std::vector<unsigned char> tf((size_t)P->m);
            CKR(cudaMemcpy(tf.data(), P->d_tflag, (size_t)P->m, cudaMemcpyDeviceToHost), "download");
            for (int j = 0; j < P->m; j++) if (tf[j]) V->tflag[j] = 1;
        }
        g_st.t_d2h += now() - t2;
        g_st.nfact++; g_st.flops += V->flops;
        g_pan_uid = P->uid;
        *ntiny = cnt[0];
        return 0;
    }
fail:
    cudaGetLastError();
    for (int i = 0; i < NSTREAM; i++) cudaStreamSynchronize(g_stream[i]);
    cudaGetLastError();
    g_pan_uid = -1; g_M_uid = -1;
    *why = why_s;
    return 2;
}

extern "C" int cusky_sp_download(long uid, long fgen, double *pan) {
    if (g_avail != 1 || g_pan_uid != uid) return 1;
    Plan *P = nullptr; for (Plan *Q : g_plans) if (Q->uid == uid) P = Q;
    if (!P || P->fgen != fgen || fgen < 0) return 1;
    const double t0 = now();
    if (d2h(pan, d_pan, P->pansz, g_stream[0]) != cudaSuccess) { cudaGetLastError(); return 1; }
    g_st.ndown++; g_st.t_down += now() - t0;
    return 0;
}
extern "C" int cusky_sp_register(void *p, size_t ndouble) {   // the assembled values pinned in place (their lifetime: the analysis's)
    if (!avail() || !p || !ndouble) return 1;
    const double t0 = now();
    if (cudaHostRegister(p, sizeof(double) * ndouble, cudaHostRegisterDefault) != cudaSuccess) { cudaGetLastError(); g_st.notes["pinning of the values refused"] += 1; return 1; }
    g_st.notes["values pinned in place (count)"] += 1; g_st.notes["values pinned in place (s)"] += now() - t0;
    return 0;
}
extern "C" void cusky_sp_unregister(void *p) { if (g_avail == 1 && p) { cudaHostUnregister(p); cudaGetLastError(); } }
extern "C" void cusky_sp_set_owner(long uid, long fgen, double *pan, size_t pansz, int *stale) { g_owner.uid = uid; g_owner.fgen = fgen; g_owner.pan = pan; g_owner.pansz = pansz; g_owner.stale = stale; }
extern "C" void cusky_sp_drop_owner(long uid) { if (g_owner.uid == uid) g_owner = Owner(); }
namespace {
bool mv_setup(Plan *P) {
    if (P->mv_ready) return true;
    const int ns = P->ns, m = P->m;
    std::vector<int2> tasks;
    for (int k = 0; k < ns; k++) for (int q0 = 0; q0 < P->pnr[k]; q0 += 256) tasks.push_back(make_int2(k, q0));
    std::vector<int> snof(m);
    for (int k = 0; k < ns; k++) for (int j = P->ss[k]; j < P->ss[k + 1]; j++) snof[j] = k;
    // each row's occurrences below other supernodes (positions in T), by supernode
    std::vector<int> rows_h; rows_h.resize((size_t)P->prp[ns - 1] + P->pnr[ns - 1]);
    if (cudaMemcpy(rows_h.data(), P->d_rows, sizeof(int) * rows_h.size(), cudaMemcpyDeviceToHost) != cudaSuccess) return false;
    std::vector<int> occp(m + 1, 0);
    for (int k = 0; k < ns; k++) { const int w = P->ss[k + 1] - P->ss[k]; for (int q = w; q < P->pnr[k]; q++) occp[rows_h[P->prp[k] + q] + 1]++; }
    for (int i = 0; i < m; i++) occp[i + 1] += occp[i];
    std::vector<int> occi(occp[m] > 0 ? occp[m] : 1), f(occp.begin(), occp.end() - 1);
    for (int k = 0; k < ns; k++) { const int w = P->ss[k + 1] - P->ss[k]; for (int q = w; q < P->pnr[k]; q++) occi[f[rows_h[P->prp[k] + q]]++] = P->relptr[k] + q - w; }
    const size_t nt = (size_t)P->relptr[ns];
    bool ok = upload(&P->d_mvtask, tasks.data(), tasks.size()) && upload(&P->d_occp, occp.data(), occp.size()) && upload(&P->d_occi, occi.data(), occi.size())
           && upload(&P->d_snof, snof.data(), snof.size()) && cudaMalloc(&P->d_mvbuf, sizeof(double) * (7 * (size_t)m + 2 * nt + 2)) == cudaSuccess;
    if (!ok) { cudaGetLastError(); return false; }
    P->nmvtask = (int)tasks.size(); P->mv_ready = true;
    return true;
}
}  // namespace

// y = M x and ya = |M||x| (permuted order, ya may be NULL) with the device copy of the values of analysis uid, when the
// caller has tracked every write since the factorization; 0 done, else not (the caller computes on the CPU)
extern "C" int cusky_sp_has_M(long uid) { return g_avail == 1 && g_M_uid == uid && d_M != nullptr; }
extern "C" int cusky_sp_mv(long uid, const double *x, double *y, double *ya) {
    if (g_avail != 1 || g_M_uid != uid || !d_M) return 1;
    Plan *P = nullptr; for (Plan *Q : g_plans) if (Q->uid == uid) P = Q;
    if (!P || !P->ok || !mv_setup(P)) return 1;
    const double t0 = now();
    const int m = P->m; const size_t nt = (size_t)P->relptr[P->ns];
    double *bx = P->d_mvbuf, *y1 = bx + m, *ya1 = y1 + m, *y2 = ya1 + m, *ya2 = y2 + m, *yy = ya2 + m, *yya = yy + m, *T = yya + m, *TA = T + nt + 1;
    cudaStream_t s0 = g_stream[0];
    const size_t bytes = sizeof(double) * (size_t)m;
    if (h_stage_cap < 2 * bytes) { if (h_stage) cudaFreeHost(h_stage); h_stage = nullptr; h_stage_cap = 0; if (cudaMallocHost(&h_stage, 2 * bytes) != cudaSuccess) { cudaGetLastError(); return 1; } h_stage_cap = 2 * bytes; }
    memcpy(h_stage, x, bytes);
    bool ok = cudaMemcpyAsync(bx, h_stage, bytes, cudaMemcpyHostToDevice, s0) == cudaSuccess;
    if (ok) {
        k_mv_rows<<<std::min(P->nmvtask, 65535), 256, 0, s0>>>(P->d_mvtask, P->nmvtask, P->d_ss, P->d_pnr, P->d_pbase, P->d_relptr, d_M, bx, y1, ya1, T, TA);
        k_mv_cols<<<std::min((m + 7) / 8, 65535), 256, 0, s0>>>(m, P->d_snof, P->d_ss, P->d_pnr, P->d_pbase, P->d_prp, P->d_rows, d_M, bx, y2, ya2);
        k_mv_combine<<<std::min((m + 255) / 256, 65535), 256, 0, s0>>>(m, P->d_occp, P->d_occi, T, TA, y1, ya1, y2, ya2, yy, yya);
        ok = cudaGetLastError() == cudaSuccess && cudaMemcpyAsync(h_stage, yy, bytes, cudaMemcpyDeviceToHost, s0) == cudaSuccess
             && (!ya || cudaMemcpyAsync(h_stage + m, yya, bytes, cudaMemcpyDeviceToHost, s0) == cudaSuccess) && cudaStreamSynchronize(s0) == cudaSuccess;
    }
    if (!ok) { cudaGetLastError(); return 1; }
    memcpy(y, h_stage, bytes); if (ya) memcpy(ya, h_stage + m, bytes);
    g_st.nmv++; g_st.t_mv += now() - t0;
    return 0;
}

extern "C" void cusky_sp_set_fgen(long uid, long fgen) { for (Plan *P : g_plans) if (P->uid == uid) P->fgen = (g_pan_uid == uid) ? fgen : -1; }
extern "C" void cusky_sp_invalidate(long uid) { for (Plan *P : g_plans) if (P->uid == uid) P->fgen = -1; }

namespace {
// Each block solves one small front and one right-hand side. Fronts at a common
// height read only solved ancestors and write disjoint ranges of x.
__global__ void k_backward_fronts(const int *nodes, const int *ss, const int *pnr,
                                  const int *prp, const int *rows, const size_t *base,
                                  const double *factor, double *x, int m) {
    const int k = nodes[blockIdx.x], j = ss[k], w = ss[k + 1] - j, nr = pnr[k];
    const double *L = factor + base[k];
    double *rhs = x + (size_t)blockIdx.y * m;
    const int lane = threadIdx.x % 32;
    __shared__ double partial[SMALL_W];
    for (int c = threadIdx.x / 32; c < w; c += blockDim.x / 32) {
        double sum = 0.0;
        for (int r = w + lane; r < nr; r += 32)
            sum += L[(size_t)c * nr + r] * rhs[rows[prp[k] + r]];
        for (int step = 16; step; step /= 2)
            sum += __shfl_down_sync(0xffffffffu, sum, step);
        if (lane == 0) partial[c] = rhs[j + c] - sum;
    }
    __syncthreads();
    if (threadIdx.x < 32) {
        double v = lane < w ? partial[lane] : 0.0;
        for (int pivot = w - 1; pivot >= 0; --pivot) {
            if (lane == pivot) v /= L[(size_t)pivot * nr + pivot];
            const double solved = __shfl_sync(0xffffffffu, v, pivot);
            if (lane < pivot) v -= L[(size_t)lane * nr + pivot] * solved;
        }
        if (lane < w) rhs[j + lane] = v;
    }
}

int solve_launch(Plan *P, double *dx, double *dt, int nrhs) {
    cudaStream_t s0 = g_stream[0]; cublasHandle_t hb = g_h[0];
    const double one = 1.0, mone = -1.0, zero = 0.0;
    const int m = P->m, ldt = std::max(P->maxrest, 1);
    for (int k = 0; k < P->ns; k++) {
        const int j0 = P->ss[k], w = P->ss[k + 1] - j0, nr = P->pnr[k], rest = nr - w;
        const double *Pk = d_pan + P->pbase[k];
        if (nrhs == 1) { if (cublasDtrsv(hb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, CUBLAS_DIAG_NON_UNIT, w, Pk, nr, dx + j0, 1) != CUBLAS_STATUS_SUCCESS) return 1; }
        else if (cublasDtrsm(hb, CUBLAS_SIDE_LEFT, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, CUBLAS_DIAG_NON_UNIT, w, nrhs, &one, Pk, nr, dx + j0, m) != CUBLAS_STATUS_SUCCESS) return 1;
        if (rest > 0) {
            if (nrhs == 1) { if (cublasDgemv(hb, CUBLAS_OP_N, rest, w, &one, Pk + w, nr, dx + j0, 1, &zero, dt, 1) != CUBLAS_STATUS_SUCCESS) return 1; }
            else if (cublasDgemm(hb, CUBLAS_OP_N, CUBLAS_OP_N, rest, nrhs, w, &one, Pk + w, nr, dx + j0, m, &zero, dt, ldt) != CUBLAS_STATUS_SUCCESS) return 1;
            dim3 g(std::min((rest + 255) / 256, 1024), std::min(nrhs, 64));
            k_scatter_sub<<<g, 256, 0, s0>>>(dx, m, P->d_rows + P->prp[k] + w, dt, ldt, rest, nrhs);
        }
    }
    for (int level = P->H - 1; level >= 0; --level) {
        const int first = P->lvsmall_ptr[level], end = P->lvsmall_ptr[level + 1];
        const int large = P->lvlarge_ptr[level], large_end = P->lvlarge_ptr[level + 1];
        const int streams = std::min(P->solve_streams, large_end - large);
        if (streams > 1) {
            if (cudaEventRecord(g_ev[0], s0) != cudaSuccess) return 1;
            for (int i = 1; i < streams; ++i)
                if (cudaStreamWaitEvent(g_stream[i], g_ev[0], 0) != cudaSuccess) return 1;
        }
        if (end > first) {
            k_backward_fronts<<<dim3(end - first, nrhs), 128, 0, s0>>>(P->d_small + first,
                P->d_ss, P->d_pnr, P->d_prp, P->d_rows, P->d_pbase, d_pan, dx, m);
        }
        for (int index = large; index < large_end; ++index) {
            const int stream = (index - large) % streams;
            const auto handle = g_h[stream];
            double *tmp = dt + (size_t)stream * ldt * nrhs;
            const int k = P->lvlarge[index];
            const int j0 = P->ss[k], w = P->ss[k + 1] - j0, nr = P->pnr[k], rest = nr - w;
            const double *Pk = d_pan + P->pbase[k];
            if (rest > 0) {
                dim3 g(std::min((rest + 255) / 256, 1024), std::min(nrhs, 64));
                k_gather<<<g, 256, 0, g_stream[stream]>>>(dx, m, P->d_rows + P->prp[k] + w, tmp, ldt, rest, nrhs);
                if (nrhs == 1) { if (cublasDgemv(handle, CUBLAS_OP_T, rest, w, &mone, Pk + w, nr, tmp, 1, &one, dx + j0, 1) != CUBLAS_STATUS_SUCCESS) return 1; }
                else if (cublasDgemm(handle, CUBLAS_OP_T, CUBLAS_OP_N, w, nrhs, rest, &mone, Pk + w, nr, tmp, ldt, &one, dx + j0, m) != CUBLAS_STATUS_SUCCESS) return 1;
            }
            if (nrhs == 1) { if (cublasDtrsv(handle, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_T, CUBLAS_DIAG_NON_UNIT, w, Pk, nr, dx + j0, 1) != CUBLAS_STATUS_SUCCESS) return 1; }
            else if (cublasDtrsm(handle, CUBLAS_SIDE_LEFT, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_T, CUBLAS_DIAG_NON_UNIT, w, nrhs, &one, Pk, nr, dx + j0, m) != CUBLAS_STATUS_SUCCESS) return 1;
        }
        // A child on the next level can read a solution from any stream here.
        for (int i = 1; i < streams; ++i) {
            if (cudaEventRecord(g_ev[i], g_stream[i]) != cudaSuccess ||
                cudaStreamWaitEvent(s0, g_ev[i], 0) != cudaSuccess) return 1;
        }
    }
    return cudaGetLastError() == cudaSuccess ? 0 : 1;
}
}  // namespace

extern "C" int cusky_sp_solve(long uid, long fgen, double *x, int nrhs) {
    if (g_avail != 1 || nrhs < 1 || g_pan_uid != uid) return 1;
    Plan *P = nullptr;
    for (Plan *Q : g_plans) if (Q->uid == uid) P = Q;
    if (!P || !P->ok || P->fgen != fgen || fgen < 0) return 1;
    const double t0 = now();
    const int m = P->m;
    if (P->xcap < nrhs) {
        cudaFree(P->d_x); cudaFree(P->d_t); P->d_x = P->d_t = nullptr; P->xcap = 0;
        if (P->gexec) { cudaGraphExecDestroy(P->gexec); P->gexec = nullptr; }
        if (cudaMalloc(&P->d_x, sizeof(double) * (size_t)m * nrhs) != cudaSuccess || cudaMalloc(&P->d_t, sizeof(double) * (size_t)std::max(P->maxrest, 1) * nrhs * P->solve_streams) != cudaSuccess) { cudaGetLastError(); return 1; }
        P->xcap = nrhs;
    }
    const size_t bytes = sizeof(double) * (size_t)m * nrhs;
    if (h_stage_cap < bytes) { if (h_stage) cudaFreeHost(h_stage); h_stage = nullptr; h_stage_cap = 0; if (cudaMallocHost(&h_stage, bytes) != cudaSuccess) { cudaGetLastError(); return 1; } h_stage_cap = bytes; }
    memcpy(h_stage, x, bytes);
    cudaStream_t s0 = g_stream[0];
    if (cudaMemcpyAsync(P->d_x, h_stage, bytes, cudaMemcpyHostToDevice, s0) != cudaSuccess) { cudaGetLastError(); return 1; }
    int rc = 0;
    static int use_graph = -1; if (use_graph < 0) { const char *e = getenv("CUSKY_SPGPU_GRAPH"); use_graph = !(e && atoi(e) == 0); }
    if (nrhs == 1 && use_graph) {
        if (!P->gexec || P->g_pan != d_pan) {
            if (P->gexec) { cudaGraphExecDestroy(P->gexec); P->gexec = nullptr; }
            cudaGraph_t g = nullptr;
            if (cudaStreamBeginCapture(s0, cudaStreamCaptureModeThreadLocal) == cudaSuccess) {
                const int r = solve_launch(P, P->d_x, P->d_t, 1);
                const cudaError_t e = cudaStreamEndCapture(s0, &g);
                if (r == 0 && e == cudaSuccess && g && cudaGraphInstantiate(&P->gexec, g, 0) == cudaSuccess) { P->g_pan = d_pan; g_st.ngraph++; }
                else P->gexec = nullptr;
                if (g) cudaGraphDestroy(g);
            }
            cudaGetLastError();
        }
        if (P->gexec) rc = cudaGraphLaunch(P->gexec, s0) == cudaSuccess ? 0 : 1;
        else rc = solve_launch(P, P->d_x, P->d_t, 1);
    } else rc = solve_launch(P, P->d_x, P->d_t, nrhs);
    if (rc == 0 && cudaMemcpyAsync(h_stage, P->d_x, bytes, cudaMemcpyDeviceToHost, s0) != cudaSuccess) rc = 1;
    if (rc == 0 && cudaStreamSynchronize(s0) != cudaSuccess) rc = 1;
    if (rc) { cudaDeviceSynchronize(); cudaGetLastError(); return 1; }
    memcpy(x, h_stage, bytes);
    g_st.nsolve_calls++; g_st.nsolve_rhs += nrhs; g_st.t_solve += now() - t0;
    return 0;
}

extern "C" void cusky_sp_note(const char *what, double value) {
    if (strncmp(what, "fallback:", 9) == 0) { g_st.fallback[what + 9] += (long)value; return; }
    g_st.notes[what] += value;
}

extern "C" void cusky_sp_print(void) {
    printf("cuSKY sparse GPU: %ld factorizations on the GPU (%.3g flops), %ld not positive definite there (CPU decided), "
           "plan %.3f s, upload %.3f s, kernels %.3f s, download %.3f s; %ld solves (%ld right-hand sides) %.3f s, %ld graphs; "
           "%ld factor downloads (%.3f s on demand, %ld flushes), %.2f GB up, %.2f GB down, pinned %d, strips %d; %ld products with M %.3f s\n",
           g_st.nfact, g_st.flops, g_st.nfail_pd, g_st.t_plan, g_st.t_h2d, g_st.t_kern, g_st.t_d2h, g_st.nsolve_calls, g_st.nsolve_rhs, g_st.t_solve, g_st.ngraph,
           g_st.ndown, g_st.t_down, g_st.nflush, g_st.gb_up, g_st.gb_down, g_pinned, g_nb2, g_st.nmv, g_st.t_mv);
    if (g_st.nplans)
        printf("cuSKY sparse GPU: last plan m %ld, %d supernodes, %d levels, %d small / %d large fronts, largest front %d rows, widest %d columns, "
               "panels %.2f GB, update arena %.2f GB (%.2f GB without reuse), device peak %.2f GB, %ld plans\n",
               g_st.m, g_st.ns, g_st.H, g_st.nsmall, g_st.nlarge, g_st.maxnr, g_st.maxw, g_st.pan_gb, g_st.u_gb, g_st.u_total_gb, g_st.max_dev_gb, g_st.nplans);
    for (auto &kv : g_st.fallback) printf("cuSKY sparse GPU: CPU factorization (%s): %ld\n", kv.first.c_str(), kv.second);
    for (auto &kv : g_st.notes) printf("cuSKY sparse GPU: %s %.6g\n", kv.first.c_str(), kv.second);
    fflush(stdout);
}
