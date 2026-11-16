// cuSKY: the DGEMM rate cuBLAS gives the sparse-Z product's out = T Z^-1 (n x n x n) at odd and padded orders, with
// atomics disallowed (cuSKY's setting) and allowed. usage: gemm_bench [n ...]   (default 5477 5504 6513 6528 4096)
#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    int ns[16], k = 0;
    if (argc > 1) for (int i = 1; i < argc && k < 16; i++) ns[k++] = atoi(argv[i]);
    else { int d[] = { 5477, 5504, 6513, 6528, 4096 }; for (int i = 0; i < 5; i++) ns[k++] = d[i]; }
    cublasHandle_t cb; cublasCreate(&cb);
    cudaEvent_t e0, e1; cudaEventCreate(&e0); cudaEventCreate(&e1);
    for (int q = 0; q < k; q++) {
        const int n = ns[q]; const size_t nn = (size_t)n * n;
        double *A, *B, *C;
        if (cudaMalloc((void **)&A, 8 * nn) || cudaMalloc((void **)&B, 8 * nn) || cudaMalloc((void **)&C, 8 * nn)) { printf("n %d: no memory\n", n); return 1; }
        cudaMemset(A, 0, 8 * nn); cudaMemset(B, 0, 8 * nn);
        const double one = 1, zero = 0;
        for (int at = 0; at < 2; at++) {
            cublasSetAtomicsMode(cb, at ? CUBLAS_ATOMICS_ALLOWED : CUBLAS_ATOMICS_NOT_ALLOWED);
            cublasDgemm(cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, A, n, B, n, &zero, C, n);
            cudaDeviceSynchronize();
            float best = 1e30f;
            for (int r = 0; r < 3; r++) {
                cudaEventRecord(e0);
                cublasDgemm(cb, CUBLAS_OP_N, CUBLAS_OP_N, n, n, n, &one, A, n, B, n, &zero, C, n);
                cudaEventRecord(e1); cudaEventSynchronize(e1);
                float ms; cudaEventElapsedTime(&ms, e0, e1); if (ms < best) best = ms;
            }
            printf("n %5d  atomics %-11s  %8.2f ms  %6.2f TF/s\n", n, at ? "allowed" : "not allowed", best, 2.0 * n * (double)n * n / (best * 1e-3) / 1e12);
        }
        cudaFree(A); cudaFree(B); cudaFree(C);
    }
    return 0;
}
