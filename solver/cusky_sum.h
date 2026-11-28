#ifndef CUSKY_SUM_H
#define CUSKY_SUM_H
#include <float.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
/* Nonoverlapping floating-point expansion, in increasing order. A binary64
 * product is split before summation. Extended exponents also accommodate a
 * product outside the binary64 range whose final dot product is finite. */
#if LDBL_MAX_EXP < 4000
#error "cuSKY requires extended-range long double for verified reductions"
#endif
typedef struct {
    long double local[2], *heap;
    unsigned count, capacity;
} CuskySum;
static inline void cusky_sum_add(CuskySum *s, long double value) {
    if (value == 0) return;
    long double *p = s->heap ? s->heap : s->local;
    unsigned used = 0;
    for (unsigned k = 0; k < s->count; ++k) {
        long double a = value, b = p[k];
        if (fabsl(a) < fabsl(b)) { long double t=a; a=b; b=t; }
        value = a + b;
        long double error = b - (value - a);
        if (error != 0) p[used++] = error;
    }
    if (used == (s->heap ? s->capacity : 2)) {
        unsigned capacity = 2 * used;
        long double *more = realloc(s->heap, capacity * sizeof(*more));
        if (!more) abort();
        if (!s->heap) memcpy(more, s->local, sizeof(s->local));
        s->heap = p = more;
        s->capacity = capacity;
    }
    if (value != 0) p[used++] = value;
    s->count = used;
}
static inline void cusky_sum_product(CuskySum *s, double a, double b, int twice) {
    if (!a || !b) return;
    int shift = twice;
    double hi = a*b;
    if (!isfinite(hi) || fabs(hi) < 0x1p-968) {
        int ea, eb;
        a=frexp(a,&ea); b=frexp(b,&eb); shift += ea+eb; hi=a*b;
    }
    double lo = fma(a,b,-hi);
    if (lo != 0) cusky_sum_add(s, ldexpl((long double)lo,shift));
    cusky_sum_add(s, shift ? ldexpl((long double)hi,shift) : (long double)hi);
}
static inline long double cusky_sum_take(CuskySum *s) {
    long double value = 0, *p = s->heap ? s->heap : s->local;
    for (unsigned i=0;i<s->count;++i) value+=p[i];
    free(s->heap); s->heap=NULL; s->count=s->capacity=0;
    return value;
}
static inline double cusky_dot(int n,const double *a,const double *b) {
    CuskySum s={0};
    for(int i=0;i<n;++i) cusky_sum_product(&s,a[i],b[i],0);
    return (double)cusky_sum_take(&s);
}
#endif
