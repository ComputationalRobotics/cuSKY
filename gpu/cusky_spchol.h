/* cuSKY structured Direct IPM (2026-11-23): GPU numeric factorization and solves for BRISK's supernodal sparse
 * Cholesky (sparsechol.c, SChol). The symbolic analysis (ordering, supernodes, row lists) is BRISK's; this computes the
 * same factor L (M + shift diag|M| = L L', BRISK's tiny-pivot rule) by the multifrontal method on the GPU, level by
 * level of the supernodal elimination tree (cuBLAS for large fronts, one kernel per level for small ones), and writes it
 * into the host panels, where all of BRISK's own code (solves, residual checks, refinement) reads it unchanged.
 * cuBLAS and the CUDA runtime only (no cuDSS, no cuSOLVER call: the pivots need BRISK's rule).
 * Off unless the caller enables it (CUSKY_SPGPU / CUSKY_STRUCT, sparsechol.c's hook). */
#ifndef CUSKY_SPCHOL_H
#define CUSKY_SPCHOL_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    long uid;                         /* the analysis (plans are cached on it) */
    int m, ns;
    const int *ss, *pnr, *prow, *prp, *spar;
    const size_t *pbase; size_t pansz;
    const double *pmat;               /* the assembled values (read) */
    double *pan;                      /* the factor (written on success only) */
    double shift;                     /* BRISK's diagonal shift: d += shift * (|d| > 0 ? |d| : 1) on the assembled diagonal */
    double tinypiv, treg, tfloor;     /* tinypiv > 0: the tiny-pivot rule (sparsechol.c chol_tiny_blocked_f / fnode_factor) */
    unsigned char *tflag;             /* may be NULL: columns whose tiny pivot was regularized and kept (treg > 0) */
    double flops;                     /* BRISK's count for this factor (statistics) */
    int download;                     /* 1: the factor into pan now; 0: left on the device (cusky_sp_download, the owner flush) */
    int pmat_registered;              /* pmat is pinned (cusky_sp_register): the upload is one DMA */
    int cache_products;               /* caller tracks writes to pmat */
} CuskySpView;

/* 0: factored on the GPU, V->pan holds L, *ntiny the replaced pivots; 1: a pivot <= 0 without the tiny-pivot rule (the
 * matrix is not numerically positive definite: the caller's CPU factorization decides); 2: not done (no device, out of
 * device memory, a CUDA error, an unsupported layout): the caller factors on the CPU. why: a short reason (static). */
int cusky_sp_factor(const CuskySpView *V, int *ntiny, const char **why);
/* x = (L L')^-1 x (permuted order: x[i] belongs to column i of L) for nrhs columns (ld m) with the device factor of the
 * last successful cusky_sp_factor of analysis uid and generation fgen; 0 done, else not (the caller solves on the CPU) */
int cusky_sp_solve(long uid, long fgen, double *x, int nrhs);
int cusky_sp_download(long uid, long fgen, double *pan);   /* the device factor of (uid, fgen) into pan; 0 done */
int cusky_sp_register(void *p, size_t ndouble);           /* pins the assembled values in place (0 done); unpinned before they are freed */
void cusky_sp_unregister(void *p);
/* y = M x, ya = |M||x| (ya may be NULL), permuted order, with the device copy of the values of the last GPU factorization
 * of analysis uid, while the caller holds a valid assembly snapshot; 0 done, else the caller computes */
int cusky_sp_mv(long uid, const double *x, double *y, double *ya);
int cusky_sp_has_M(long uid);                       /* the device holds the values of analysis uid (cheap check) */
/* the factor left on the device with a stale host copy: before the device buffer holds another analysis's factor, the
 * owner's is downloaded into pan and *stale cleared */
void cusky_sp_set_owner(long uid, long fgen, double *pan, size_t pansz, int *stale);
void cusky_sp_drop_owner(long uid);
void cusky_sp_set_fgen(long uid, long fgen);       /* the generation the device factor belongs to (after a success) */
void cusky_sp_invalidate(long uid);                 /* the device factor no longer matches (a CPU factorization) */
void cusky_sp_note(const char *what, double value); /* instrumentation from the caller: counters by name */
void cusky_sp_print(void);                          /* the summary on stdout ("cuSKY sparse GPU: ...") */
int cusky_sp_available(void);                       /* a CUDA device usable (cached) */

#ifdef __cplusplus
}
#endif
#endif
