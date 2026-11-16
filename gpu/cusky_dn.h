/* cuSKY stage 4, first step: BRISK's large dense block kernels on the GPU, operands copied in and out per call.
 * Each function returns 1 when it did the work (the caller then returns its result), 0 to let BRISK's own CPU code
 * run: CUSKY_DENSE unset or 0, below the size threshold, inside an OpenMP parallel region, no device, or a device
 * error before any output was written (the layer then turns itself off for the run and says so once).
 * Deterministic: cuBLAS without atomics, cuSOLVER in deterministic mode, one stream. FP64 throughout.
 * Thresholds: CUSKY_DENSE_MINN (default 1000) for the cubic kernels' order, and m n k >= MINN^3 with every
 * dimension >= 128 for the products. */
#ifndef CUSKY_DN_H
#define CUSKY_DN_H
#ifdef __cplusplus
extern "C" {
#endif
int cusky_dn_gemm(const char *ta, const char *tb, int m, int n, int k, double alpha, const double *A, int lda,
                  const double *B, int ldb, double beta, double *C, int ldc);
int cusky_dn_symm(const char *side, const char *uplo, int m, int n, double alpha, const double *A, int lda,
                  const double *B, int ldb, double beta, double *C, int ldc);
int cusky_dn_trsm(const char *side, const char *uplo, const char *ta, const char *diag, int m, int n, double alpha,
                  const double *A, int lda, double *B, int ldb);
int cusky_dn_trmm(const char *side, const char *uplo, const char *ta, const char *diag, int m, int n, double alpha,
                  const double *A, int lda, double *B, int ldb);
/* C = alpha A A' + beta C ("N") or alpha A' A + beta C ("T"), lower triangle only ("L"; "U" is declined) */
int cusky_dn_syrk(const char *uplo, const char *trans, int n, int k, double alpha, const double *A, int lda,
                  double beta, double *C, int ldc);
/* lower Cholesky in place; *info as LAPACK's dpotrf */
int cusky_dn_potrf(int n, double *A, int lda, int *info);
/* from the lower Cholesky factor in A: the full inverse (both triangles); *info as LAPACK's dpotri */
int cusky_dn_potri_full(int n, double *A, int lda, int *info);
/* LAPACK's dsytrd("L") output: Householder vectors below the subdiagonal, d, e, tau */
int cusky_dn_sytrd(int n, double *A, int lda, double *d, double *e, double *tau, int *info);
/* LAPACK's dsyevd("V", "L") output: eigenvalues ascending in w, eigenvectors in A */
int cusky_dn_syevd(int n, double *A, int lda, double *w, int *info);
/* out = A F C (n x n, ld n; A and C in full symmetric storage): BRISK's prod_pat / prod3 (Zi F R) */
int cusky_dn_prod3(int n, const double *A, const double *F, const double *C, double *out);
/* eigenvalues only (ascending) of the symmetric matrix with lower triangle A (ld n), as LAPACK's dsyev("N", "L"); A not written */
int cusky_dn_syev_n(int n, const double *A, double *w, int *info);
/* the Lanczos operator of BRISK's step lengths, x -> L^-1 D L^-T x (L lower, D symmetric lower, ld n): begin uploads both
 * (1 when active; the layer's lock is held until end), op applies it to one vector */
int cusky_dn_lz_begin(int n, const double *L, const double *D);
int  cusky_dn_lz_op(const double *x, double *y);   /* (b33) 0 after a device failure: apply the CPU operator */
void cusky_dn_lz_end(void);
/* the sparse-Z route (BRISK 5.12; CUSKY_ZSP=1, blocks of order >= CUSKY_ZSP_MINN, default 1024; also inside parallel
 * regions, serialized): cusky_zsp_zi uploads the dense Z^-1 BRISK just formed from the sparse factor (key = the factor,
 * gen = its factorization count; zcp/zri = the pattern of Z, CSC, symmetric, sorted columns); cusky_zsp_prod computes
 * prod_zsp's / prod_zsp2's out = (R1 Fp' + R2 F2p') Z^-1 for that factor (f2, R2 NULL: prod_zsp), 0 when it has none;
 * cusky_zsp_forget drops a factor's entry (before BRISK frees it) */
int cusky_zsp_zi(const void *key, long gen, int n, const int *zcp, const int *zri, const double *Zi);
int cusky_zsp_prod(const void *key, long gen, int n, const double *F1, const double *R1, const double *f2,
                   const double *R2, double *out);
void cusky_zsp_forget(const void *key);
#ifdef __cplusplus
}
#endif
/* b32: CUDA runs in this process (called by the Schur backend and the GPU assembly): the layer's cold start ends */
#ifdef __cplusplus
extern "C"
#endif
void cusky_cuda_warm(void);
#endif
