// Compare sparse GPU panels with dense contractions on overlapping stages.
// Two stages share several columns at different local indices.
#include "cusky_stage_asm.h"
#include <math.h>
#include <string.h>

#include "cusky_struct.h"

/* Standalone tests use the base memory budget for symbolic fill limits. */
double brisk_mem_scale(void) { return 1.0; }

int test_stage_pattern_cache(void) {
    enum { M = 9, K = 4 };
    const int starts[] = {0, 3, 6, 9, 12};
    const int chain[] = {0,1,2, 2,3,4, 4,5,6, 6,7,8};
    const int repeated[] = {0,1,2, 0,1,2, 0,1,2, 0,1,2};
    for (int trial = 0; trial < 3; ++trial) {
        const int *ids = trial == 1 ? repeated : chain;
        int ptr[M+1] = {0}, next[M], edges[12];
        for (int i = 0; i < 12; ++i) ++ptr[ids[i]+1];
        for (int i = 0; i < M; ++i) ptr[i+1] += ptr[i];
        memcpy(next,ptr,sizeof(next));
        for (int i = 0; i < 12; ++i) edges[next[ids[i]]++] = i/3;
        if (cusky_struct_detect(M,K,starts,ids,ptr,edges,0) != (trial != 1)) return 1;
    }
    return 0;
}

int test_stage_asm(void) {
    enum { M = 6, K = 3, N = 2, C = 4 };
    int ids[K][C] = {{0, 2, 3, 5}, {0, 1, 2, 5}, {0, 1, 4, 5}};
    int local[C] = {0, 1, 2, 3}, offsets[C+1], rows[4*C], cols[4*C];
    double coeff[K][4*C], X[K][4], Z[K][4];
    const double *xp[K], *zp[K];
    Block blocks[K] = {0};
    for (int a = 0; a <= C; ++a) offsets[a] = 4*a;
    for (int i = 0; i < 4*C; ++i) { rows[i] = i%2; cols[i] = (i/2)%2; }
    for (int k = 0; k < K; ++k) {
        Block *b = &blocks[k];
        b->type = BLK_SDP; b->n = N; b->ns = b->ncon = C;
        b->con = ids[k]; b->slist = local; b->foff = offsets;
        b->ffr = rows; b->ffc = cols; b->ffv = coeff[k];
        for (int i = 0; i < 4*C; ++i)
            coeff[k][i] = sin(k + i/4 + 2*rows[i] + 2*cols[i] + rows[i]*cols[i]);
        xp[k] = X[k]; zp[k] = Z[k];
    }
    Problem problem = {0}; problem.m = M; problem.nblk = K; problem.blk = blocks;
    int degree[M], *neighbors[M], adjacent[M][M];
    for (int i = 0; i < M; ++i) {
        degree[i] = 0; neighbors[i] = adjacent[i];
        for (int j = 0; j < M; ++j) if (j != i) adjacent[i][degree[i]++] = j;
    }
    SChol *factor = schol_analyze_adj(M, degree, neighbors, 10000);
    if (!factor) return 1;
    CuskyStageAsm *plan = cusky_stage_create(&problem, factor, NULL);
    const size_t count = schol_pansz(factor);
    double *actual = calloc(count,sizeof(double)), *repeat = calloc(count,sizeof(double));
    int failed = !plan || !actual || !repeat;
    for (int trial = 0; !failed && trial < 2; ++trial) {
        schol_zero(factor);
        for (int k = 0; k < K; ++k) {
            for (int i = 0; i < 4; ++i) {
                X[k][i] = (i==1 || i==2) ? 0.23 : 2.31 + k + i;
                Z[k][i] = (i==1 || i==2) ? -0.16 : 1.21 + trial + (double)i/(k+1);
            }
            for (int a = 0; a < C; ++a) for (int b = a; b < C; ++b) {
                long double value = 0;
                for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j)
                    for (int u = 0; u < N; ++u) for (int v = 0; v < N; ++v)
                        value += (long double)coeff[k][4*b+i+j*N] * X[k][i+u*N] *
                                 coeff[k][4*a+u+v*N] * Z[k][v+j*N];
                schol_add(factor,ids[k][b],ids[k][a],(double)value);
            }
        }
        const double *ref = schol_values(factor);
        failed = !cusky_stage_run(plan,xp,zp,actual) || !cusky_stage_run(plan,xp,zp,repeat) ||
                 memcmp(actual,repeat,count*sizeof(double)) != 0;
        for (size_t i = 0; i < count; ++i)
            if (!(fabs(ref[i]-actual[i]) <= 1e-12*(1.0+fabs(ref[i])))) failed = 1;
    }
    free(actual); free(repeat); cusky_stage_destroy(plan); schol_free(factor);
    return failed;
}
