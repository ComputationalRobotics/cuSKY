/* cuSKY structured Direct IPM (2026-11-23): structure detection on the Schur complement's pattern (cusky_struct.c) */
#ifndef CUSKY_STRUCT_H
#define CUSKY_STRUCT_H
typedef struct {
    int ran, found, order_ready, m, hyperedges, components, chains, levels_max, border, isolated, violations, amd_failures;
    int interiors, interior_max, interfaces, interface_max;
    long interior_total, interface_total, reduced_dim, check_failures;
    double border_thr, seconds;
    char why[160];
} CuskyStructInfo;
int cusky_struct_on(void);                   /* CUSKY_STRUCT=1: the structured path (detection, order, GPU factorization) */
int cusky_struct_order_on(void);             /* the structured order considered (CUSKY_STRUCT_ORDER, default 1 under CUSKY_STRUCT) */
int cusky_struct_gpu_on(void);               /* the GPU factorization (CUSKY_SPGPU, default = CUSKY_STRUCT) */
double cusky_struct_order_factor(void);      /* the structured order is taken if its flops < factor x the default's (1.0) */
long cusky_struct_adjcap(void);              /* schur_pattern's adjacency cap */
int cusky_struct_detect(int m, int ncl, const int *cptr, const int *cidx, const int *nptr, const int *ncl_of, int verbose);
const CuskyStructInfo *cusky_struct_info(void);
const int *cusky_struct_perm(int m);         /* perm[new] = old of the last detection, NULL if none for this m */
#endif
