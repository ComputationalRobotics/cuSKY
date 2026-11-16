// cuSKY: does the H200's FP64 rate depend on the leading dimension or on the order itself? (round 2: cuBLAS DGEMM ran
// at 42-43 TF/s at orders 5477 and 6513 and at 63-65 TF/s at 5504, 6528 and 4096; results/plato_h200_r2/gemm_bench.txt)
// For each operation and order n, five layouts: lda = n (cuSKY now), lda rounded up to a multiple of 8, 32 and 128
// doubles (the order unchanged), and the order itself rounded up to a multiple of 128 (lda the same).
// Operations: cusolverDnXpotrf (lower, FP64, deterministic mode: the Schur backend's call), cublasDgemm NN (n x n x n:
// the sparse-Z product's out = T Z^-1), cublasDsyrk (lower, N, n x n), cublasDtrsm (right, lower, transposed, n x n).
// Best of three timed calls after one warm-up, cudaEvent times. The potrf matrix is n I + a symmetric matrix with
// entries in [0, 1): diagonally dominant, so every factorization runs to the end (info checked).
// usage: pad_bench [potrf n ...] [-- gemm n ...]   (defaults: potrf 7001 25201 37467 90020; gemm 1450 3721 5477 6514 7000)
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cusolverDn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CK(x) do { cudaError_t e_ = (x); if (e_ != cudaSuccess) { printf("CUDA error %s at %d\n", cudaGetErrorString(e_), __LINE__); exit(1); } } while (0)
static long up(long n, long p) { return (n + p - 1) / p * p; }
__global__ void k_fill_off(double *A, long n, long lda, long np, long j0) {
    const long j = j0 + blockIdx.y, i0 = (long)blockIdx.x * blockDim.x + threadIdx.x;
    if (j >= np) return;
    for (long i = i0; i < np; i += (long)gridDim.x * blockDim.x) {
        double v;
        if (i < n && j < n) {
            const unsigned long a = i < j ? i : j, b = i < j ? j : i;
            unsigned long h = a * 0x9E3779B97F4A7C15ull ^ (b + 0x632BE59BD9B4E019ull); h ^= h >> 31; h *= 0xBF58476D1CE4E5B9ull; h ^= h >> 29;
            v = (double)(h >> 11) * (1.0 / 9007199254740992.0) + (i == j ? (double)n : 0.0);
        } else v = (i == j) ? 1.0 : 0.0;
        A[i + j * lda] = v;
    }
}
static void fill2(double *A, long n, long lda, long np) {
    for (long j0 = 0; j0 < np; j0 += 65535) { dim3 g(64, (unsigned)((np - j0) < 65535 ? (np - j0) : 65535)); k_fill_off<<<g, 256>>>(A, n, lda, np, j0); }
    CK(cudaDeviceSynchronize());
}
int main(int argc, char **argv) {
    long pn[16], gn[16]; int np_ = 0, ng = 0, mode = 0;
    for (int i = 1; i < argc; i++) { if (!strcmp(argv[i], "--")) { mode = 1; continue; } if (mode) { if (ng < 16) gn[ng++] = atol(argv[i]); } else if (np_ < 16) pn[np_++] = atol(argv[i]); }
    if (!np_ && !ng) { long a[] = { 7001, 25201, 37467, 90020 }, b[] = { 1450, 3721, 5477, 6514, 7000 }; for (int i = 0; i < 4; i++) pn[np_++] = a[i]; for (int i = 0; i < 5; i++) gn[ng++] = b[i]; }
    cublasHandle_t cb; cublasCreate(&cb); cublasSetMathMode(cb, CUBLAS_DEFAULT_MATH);
    cusolverDnHandle_t cs; cusolverDnCreate(&cs); cusolverDnSetDeterministicMode(cs, CUSOLVER_DETERMINISTIC_RESULTS);
    cusolverDnParams_t prm; cusolverDnCreateParams(&prm);
    cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
    int *dInfo; CK(cudaMalloc((void **)&dInfo, sizeof(int)));
    const char *lname[5] = { "lda=n", "lda%8", "lda%32", "lda%128", "n%128" };
    // potrf
    for (int q = 0; q < np_; q++) {
        const long n = pn[q];
        for (int v = 0; v < 5; v++) {
            const long nn = v == 4 ? up(n, 128) : n;
            const long lda = v == 0 ? n : v == 1 ? up(n, 8) : v == 2 ? up(n, 32) : up(n, 128);
            double *A = 0; void *dW = 0; void *hW = 0;
            if (cudaMalloc((void **)&A, sizeof(double) * (size_t)lda * nn) != cudaSuccess) { printf("potrf n %ld %s: no memory\n", n, lname[v]); cudaGetLastError(); continue; }
            size_t wd = 0, wh = 0;
            cusolverDnXpotrf_bufferSize(cs, prm, CUBLAS_FILL_MODE_LOWER, nn, CUDA_R_64F, A, lda, CUDA_R_64F, &wd, &wh);
            if (cudaMalloc(&dW, wd ? wd : 8) != cudaSuccess) { printf("potrf n %ld: no workspace\n", n); cudaFree(A); cudaGetLastError(); continue; }
            hW = malloc(wh ? wh : 8);
            float best = 1e30f; int info = -1;
            for (int r = 0; r < 4; r++) {
                fill2(A, n, lda, nn);
                cudaEventRecord(e0);
                cusolverDnXpotrf(cs, prm, CUBLAS_FILL_MODE_LOWER, nn, CUDA_R_64F, A, lda, CUDA_R_64F, dW, wd, hW, wh, dInfo);
                cudaEventRecord(e1); cudaEventSynchronize(e1);
                float ms; cudaEventElapsedTime(&ms, e0, e1); if (r > 0 && ms < best) best = ms;
                CK(cudaMemcpy(&info, dInfo, sizeof(int), cudaMemcpyDeviceToHost));
                if (n >= 60000 && r >= 1) break;   // the largest: one timed call (about 5 s each)
            }
            printf("potrf  n %6ld  %-8s order %6ld lda %6ld  %10.2f ms  %6.2f TF/s (counting n^3/3 of the order n)  info %d\n",
                   n, lname[v], nn, lda, best, (double)n * n * n / 3.0 / (best * 1e-3) / 1e12, info);
            fflush(stdout);
            cudaFree(A); cudaFree(dW); free(hW);
        }
    }
    // gemm, syrk, trsm
    const double one = 1, zero = 0;
    for (int q = 0; q < ng; q++) {
        const long n = gn[q];
        for (int v = 0; v < 5; v++) {
            const long nn = v == 4 ? up(n, 128) : n;
            const long lda = v == 0 ? n : v == 1 ? up(n, 8) : v == 2 ? up(n, 32) : up(n, 128);
            double *A, *B, *C;
            if (cudaMalloc((void **)&A, sizeof(double) * (size_t)lda * nn) || cudaMalloc((void **)&B, sizeof(double) * (size_t)lda * nn)
                || cudaMalloc((void **)&C, sizeof(double) * (size_t)lda * nn)) { printf("n %ld: no memory\n", n); return 1; }
            fill2(A, n, lda, nn); fill2(B, n, lda, nn); fill2(C, n, lda, nn);
            for (int op = 0; op < 3; op++) {
                float best = 1e30f;
                for (int r = 0; r < 4; r++) {
                    cudaEventRecord(e0);
                    if (op == 0) cublasDgemm(cb, CUBLAS_OP_N, CUBLAS_OP_N, nn, nn, nn, &one, A, lda, B, lda, &zero, C, lda);
                    else if (op == 1) cublasDsyrk(cb, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_N, nn, nn, &one, A, lda, &zero, C, lda);
                    else cublasDtrsm(cb, CUBLAS_SIDE_RIGHT, CUBLAS_FILL_MODE_LOWER, CUBLAS_OP_T, CUBLAS_DIAG_NON_UNIT, nn, nn, &one, A, lda, C, lda);
                    cudaEventRecord(e1); cudaEventSynchronize(e1);
                    float ms; cudaEventElapsedTime(&ms, e0, e1); if (r > 0 && ms < best) best = ms;
                    if (op == 2) fill2(C, n, lda, nn);
                }
                const double fl = op == 0 ? 2.0 * n * n * (double)n : (double)n * n * (double)n;
                printf("%-6s n %6ld  %-8s order %6ld lda %6ld  %10.3f ms  %6.2f TF/s (counting the flops of order n)\n",
                       op == 0 ? "gemm" : op == 1 ? "syrk" : "trsm", n, lname[v], nn, lda, best, fl / (best * 1e-3) / 1e12);
                fflush(stdout);
            }
            cudaFree(A); cudaFree(B); cudaFree(C);
        }
    }
    return 0;
}
