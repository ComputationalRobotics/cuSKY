// cuSKY stage 5: where the CUDA start-up time goes (the ~0.8 s added to BRISK's "solver setup" on the H200 campaign's
// small instances). Times, in ms, each step of what cuSKY's three modules do on first use, in the order they do it.
// usage: init_bench [repeat the handle creation k times]
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cusolverDn.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static double now() { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec * 1e-6; }
#define STEP(name, call) do { double t0 = now(); call; cudaDeviceSynchronize(); printf("%-44s %9.2f ms\n", name, now() - t0); } while (0)
int main(int argc, char **argv) {
    const int k = argc > 1 ? atoi(argv[1]) : 2;
    int nd = 0;
    STEP("cudaGetDeviceCount", cudaGetDeviceCount(&nd));
    STEP("cudaSetDevice(0)", cudaSetDevice(0));
    STEP("cudaFree(0) (context)", cudaFree(0));
    cudaStream_t st; STEP("cudaStreamCreate", cudaStreamCreateWithFlags(&st, cudaStreamNonBlocking));
    cublasHandle_t cb[8]; cusolverDnHandle_t cs[8];
    for (int i = 0; i < k && i < 8; i++) {
        char nm[64];
        snprintf(nm, sizeof nm, "cublasCreate #%d", i + 1); STEP(nm, cublasCreate(&cb[i]));
        snprintf(nm, sizeof nm, "cusolverDnCreate #%d", i + 1); STEP(nm, cusolverDnCreate(&cs[i]));
    }
    cublasSetStream(cb[0], st); cusolverDnSetStream(cs[0], st);
#if defined(CUSOLVER_VER_MAJOR) && (CUSOLVER_VER_MAJOR > 11 || (CUSOLVER_VER_MAJOR == 11 && CUSOLVER_VER_MINOR >= 5))
    STEP("cusolverDnSetDeterministicMode", cusolverDnSetDeterministicMode(cs[0], CUSOLVER_DETERMINISTIC_RESULTS));
#endif
    const int n = 1024; double *A, *B, *C; int *info; double *ws; int lw = 0;
    STEP("cudaMalloc 3 x 8 MB", (cudaMalloc((void **)&A, 8.0 * n * n), cudaMalloc((void **)&B, 8.0 * n * n), cudaMalloc((void **)&C, 8.0 * n * n), cudaMalloc((void **)&info, 4)));
    cudaMemset(A, 0, 8.0 * n * n); cudaMemset(B, 0, 8.0 * n * n);
    const double one = 1, zero = 0;
    STEP("first DGEMM 1024", cublasDgemm(cb[0], CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, A, n, B, n, &zero, C, n));
    STEP("second DGEMM 1024", cublasDgemm(cb[0], CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, A, n, B, n, &zero, C, n));
    // an SPD matrix: identity
    double *h = (double *)calloc((size_t)n * n, 8); for (int i = 0; i < n; i++) h[i + (size_t)i * n] = 1;
    cudaMemcpy(A, h, 8.0 * n * n, cudaMemcpyHostToDevice);
    STEP("potrf bufferSize", cusolverDnDpotrf_bufferSize(cs[0], CUBLAS_FILL_MODE_LOWER, n, A, n, &lw));
    cudaMalloc((void **)&ws, 8.0 * (lw + 1));
    STEP("first potrf 1024", cusolverDnDpotrf(cs[0], CUBLAS_FILL_MODE_LOWER, n, A, n, ws, lw, info));
    cudaMemcpy(A, h, 8.0 * n * n, cudaMemcpyHostToDevice);
    STEP("second potrf 1024", cusolverDnDpotrf(cs[0], CUBLAS_FILL_MODE_LOWER, n, A, n, ws, lw, info));
    double *pin[2];
    STEP("cudaHostAlloc 2 x 64 MB", (cudaHostAlloc((void **)&pin[0], 64 << 20, 0), cudaHostAlloc((void **)&pin[1], 64 << 20, 0)));
    double *big = (double *)malloc((size_t)200 << 20);
    for (size_t i = 0; i < ((size_t)200 << 20) / 8; i += 512) big[i] = 0;
    STEP("cudaHostRegister 200 MB", cudaHostRegister(big, (size_t)200 << 20, 0));
    STEP("cudaHostUnregister 200 MB", cudaHostUnregister(big));
    printf("CUDA_MODULE_LOADING=%s\n", getenv("CUDA_MODULE_LOADING") ? getenv("CUDA_MODULE_LOADING") : "(unset)");
    return 0;
}
