/* cuSKY: GPU backend for BRISK's dense Schur complement (factorization, solves, products).
 *
 * Stage 2 of the cuSKY plan (docs/PLAN.md): BRISK keeps its whole control flow on the CPU (assembly,
 * equilibration, the regularization ladder, the mixed-precision rule, PCG refinement, stopping rules);
 * only the O(m^3) Cholesky and the O(m^2) triangular solves and products with M run on the device.
 *
 * Device layout (one m x m FP64 array, the layout BRISK 4.26 uses on the host):
 *   strict upper triangle = M (mirror of the uploaded lower triangle), Md = diag(M) in its own vector,
 *   lower triangle        = the factor of D M D + reg I (or M itself right after an upload).
 * An optional FP32 array holds the single-precision factor when BRISK's rule asks for one.
 * Products with M read the upper triangle with the diagonal swapped in; the factor is never needed
 * to rebuild M, so the regularization ladder re-loads from the upper copy without a new upload.
 *
 * Every function is synchronous for the host (results are in host memory on return).
 * Environment (read once):
 *   CUSKY_GPU=0         use BRISK's CPU code everywhere (the binary then behaves as BRISK 1.6.5)
 *   CUSKY_GPU_MINM=k    smallest Schur order sent to the device (default 1000)
 *   CUSKY_DEVICE=d      CUDA device index (default 0)
 *   CUSKY_MV=cpu        products with M on the host instead of the device
 *   CUSKY_PIN=0         do not page-lock the host M (pageable uploads)
 *   CUSKY_VERBOSE=1|2   a summary at exit (1) and one line per factorization (2)
 *   CUSKY_INJECT_NOMEM=1        testing: pretend the device has no room (the CPU path is taken)
 *   CUSKY_INJECT_FACTFAIL=k     testing: the first k FP64 factorizations report failure (the ladder runs)
 *   CUSKY_INJECT_FLOATFAIL=k    testing: the first k FP32 factorizations report failure
 */
#ifndef CUSKY_GPU_H
#define CUSKY_GPU_H
#include <stddef.h>
#include <stdlib.h>
static inline int cusky_gpu_enabled(void) {
    const char *value = getenv("CUSKY_GPU");
    return !value || !*value || atoi(value) != 0;
}
#ifdef __cplusplus
extern "C" {
#endif

typedef struct CuskyDense CuskyDense;

/* 1 if the dense Schur complement of order m should go to the device (CUSKY_GPU, CUSKY_GPU_MINM) */
int cusky_gpu_wanted(int m);
/* device state for one dense Schur complement of order m; NULL if no device or not enough memory
 * (the caller then keeps BRISK's CPU path). The FP32 factor array is allocated on first use. */
CuskyDense *cusky_dense_create(int m);
void cusky_dense_destroy(CuskyDense *G);

/* M (host, column-major, leading dimension m) holds the assembled Schur complement in its lower
 * triangle: copy the lower trapezoid to the device, mirror it into the strict upper triangle, keep
 * the diagonal. Returns 0, or nonzero on a CUDA error (the caller then falls back to the CPU). */
int cusky_dense_upload(CuskyDense *G, const double *M);

/* FP64: lower := D M D + reg I from the upper copy, Cholesky in place (cusolverDnXpotrf).
 * Returns LAPACK's info (0 = success); on success *pmin = min_i L_ii^2. A NaN pivot is a failure. */
int cusky_dense_factor_d(CuskyDense *G, const double *D, double reg, double *pmin);
/* FP32: F := float(D M D) (entries below 1e-30 flushed to 0, as BRISK does), Cholesky.
 * Returns info (negative: no device memory for the FP32 array); on success *pmin = min_i F_ii^2. */
int cusky_dense_factor_f(CuskyDense *G, const double *D, double *pmin);

/* Z(:,c) = D .* (L L')^{-1} (D .* R(:,c)) for c < k, with the current factor (FP64 or FP32;
 * FP32: the right-hand side is rounded to float after the scaling, as BRISK's schur_prec does). */
void cusky_dense_prec(CuskyDense *G, int k, const double *R, double *Z);
/* Y = alpha M X + beta Y (k columns, ld m) with the assembled, unshifted, unscaled M */
void cusky_dense_mv(CuskyDense *G, int k, double alpha, const double *X, double beta, double *Y);
/* w = L^{-1} (D .* v) and y = D .* (L^{-T} z) with the FP64 factor (BRISK's lhat_solveN/T) */
void cusky_dense_lhatN(CuskyDense *G, const double *v, double *w);
void cusky_dense_lhatT(CuskyDense *G, const double *z, double *y);

/* stage 3 (CUSKY_GPUASM): the device array (lower triangle = M after a device assembly), its device, and the step
 * that replaces an upload: host copy of the lower trapezoid, mirror, diagonal */
double *cusky_dense_dev_M(CuskyDense *G);
int cusky_dense_device(CuskyDense *G);
long cusky_dense_id(CuskyDense *G);      /* distinct for every handle ever created */
int cusky_dense_after_device_assembly(CuskyDense *G, double *Mhost);
/* the diagonal of the device-assembled M to the host (Mhost NULL above: M on the device only) */
int cusky_dense_get_diag(CuskyDense *G, double *Md);

int cusky_mv_on_gpu(void);          /* CUSKY_MV != cpu */
/* 1 if a dense Schur complement of order m would be factored on the device now (switch, threshold, free memory) */
int cusky_gpu_fits(int m);
void cusky_report(void);            /* totals of all handles (also printed at exit with CUSKY_VERBOSE) */

#ifdef __cplusplus
}
#endif
#endif
