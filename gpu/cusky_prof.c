/* cuSKY scope timers: see cusky_prof.h
 * Each thread accumulates into its own block (allocated once on the heap, registered in a list, summed at exit), so
 * a timed call takes no lock. Until b31 every call took one global mutex: with 12 threads timing hundreds of thousands
 * of small calls in parallel regions (prod3, eig_outside_, sdp_maxstep_lam on many small blocks), the contended lock
 * cost 0.14-0.28 s on mater-6, chs_5000 and ros_2000 (round 2 on the H200, results/plato_h200_r2/). */
#include "cusky_prof.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef _OPENMP
#include <omp.h>
#endif
#define NMAX 128
typedef struct Acc { double t[NMAX], tpar[NMAX]; long n[NMAX], npar[NMAX]; struct Acc *next; } Acc;
static const char *g_name[NMAX];
static int g_k = 0, g_reg = 0;
static Acc *g_list = NULL;                       /* every thread's block (never freed: read at exit) */
static __thread Acc *t_acc = NULL;
static pthread_mutex_t g_mu = PTHREAD_MUTEX_INITIALIZER;
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
static Acc *acc(void) {
    if (t_acc) return t_acc;
    Acc *a = (Acc *)calloc(1, sizeof(Acc));
    if (!a) return NULL;
    pthread_mutex_lock(&g_mu); a->next = g_list; g_list = a; pthread_mutex_unlock(&g_mu);
    return t_acc = a;
}
static void report(void) {
    double t[NMAX] = { 0 }, tp[NMAX] = { 0 }; long n[NMAX] = { 0 }, np[NMAX] = { 0 };
    pthread_mutex_lock(&g_mu);
    for (const Acc *a = g_list; a; a = a->next)
        for (int i = 0; i < g_k; i++) { t[i] += a->t[i]; tp[i] += a->tpar[i]; n[i] += a->n[i]; np[i] += a->npar[i]; }
    pthread_mutex_unlock(&g_mu);
    int idx[NMAX];
    for (int i = 0; i < g_k; i++) idx[i] = i;
    for (int i = 0; i < g_k; i++) for (int j = i + 1; j < g_k; j++) if (t[idx[j]] + tp[idx[j]] > t[idx[i]] + tp[idx[i]]) { int q = idx[i]; idx[i] = idx[j]; idx[j] = q; }
    for (int q = 0; q < g_k; q++) {
        const int i = idx[q];
        if (!n[i] && !np[i]) continue;
        printf("cuSKY profile: %-26s %6ld calls %10.3f s", g_name[i], n[i], t[i]);
        if (np[i]) printf("   (+ %ld calls in parallel regions, %.3f thread-s)", np[i], tp[i]);
        printf("\n");
    }
    fflush(stdout);
}
int cusky_prof_id(const char *name) {
    pthread_mutex_lock(&g_mu);
    int id = -1;
    for (int i = 0; i < g_k; i++) if (strcmp(g_name[i], name) == 0) { id = i; break; }
    if (id < 0 && g_k < NMAX) { id = g_k++; g_name[id] = name; }
    if (!g_reg) { atexit(report); g_reg = 1; }
    pthread_mutex_unlock(&g_mu);
    return id < 0 ? 0 : id;
}
int cusky_prof_dense_on(void) { static int on = -1; if (on < 0) { const char *e = getenv("CUSKY_PROF_DENSE"); on = e && atoi(e) != 0; } return on; }
CuskyPT cusky_prof_begin(int id) {
    CuskyPT p; p.id = id; p.t0 = id < 0 ? 0 : now();
#ifdef _OPENMP
    p.par = omp_in_parallel();
#else
    p.par = 0;
#endif
    return p;
}
void cusky_prof_end(CuskyPT *p) {
    if (p->id < 0) return;
    const double dt = now() - p->t0;
    Acc *a = acc();
    if (!a) return;
    if (p->par) { a->tpar[p->id] += dt; a->npar[p->id]++; } else { a->t[p->id] += dt; a->n[p->id]++; }
}
