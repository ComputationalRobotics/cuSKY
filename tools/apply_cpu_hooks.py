#!/usr/bin/env python3
"""cuSKY: CPU-side changes to BRISK that keep its results bit for bit (under #ifdef CUSKY_CPUFAST).

1. presolve.c, sp_from_entries: the entries of a rebuilt constraint matrix are sorted by (column, row) with a stable
   two-pass counting sort (by row, then by column) instead of qsort. glibc's qsort (2.28) sorts these arrays with its
   merge sort (msort_with_tmp: stable), so the order is the same, and the sums of duplicate entries that follow round as
   before. biomedP's facial reduction spent about 10 s in this qsort (gdb samples, results/sample_biomedp/).
   Run time switch: CUSKY_SORT=0 restores qsort.
usage: python3 apply_cpu_hooks.py <brisk dir>   (in place; idempotent)"""
import sys, pathlib
d = pathlib.Path(sys.argv[1])
p = d / "presolve.c"
s = p.read_text()
if "cusky_ent_sort" not in s:
    anchor = "static void sp_from_entries(SpSym *S, Ent *E, size_t ne, int n, int is_lp) {\n"
    if s.count(anchor) != 1: sys.exit("apply_cpu_hooks: sp_from_entries anchor")
    helper = r"""#ifdef CUSKY_CPUFAST
/* cuSKY: the stable order of the entries by (c, r) in two counting passes (by r, then by c): the order of glibc's merge
 * sort for cmp_ent, duplicates in their original order. 0 when not taken (CUSKY_SORT=0, small arrays, no memory). */
static int cusky_ent_sort(Ent *E, size_t ne) {
    static int on = -1; if (on < 0) { const char *e = getenv("CUSKY_SORT"); on = !(e && atoi(e) == 0); }
    if (!on || ne < 4096) return 0;
    int kmax = 0;
    for (size_t k = 0; k < ne; k++) { if (E[k].r < 0 || E[k].c < 0) return 0; if (E[k].c > kmax) kmax = E[k].c; if (E[k].r > kmax) kmax = E[k].r; }
    const size_t K = (size_t)kmax + 1;
    size_t *cnt = calloc(K + 1, sizeof(size_t)); Ent *T = malloc(sizeof(Ent) * ne);
    if (!cnt || !T) { free(cnt); free(T); return 0; }
    for (size_t k = 0; k < ne; k++) cnt[E[k].r + 1]++;
    for (size_t i = 0; i < K; i++) cnt[i + 1] += cnt[i];
    for (size_t k = 0; k < ne; k++) T[cnt[E[k].r]++] = E[k];
    memset(cnt, 0, sizeof(size_t) * (K + 1));
    for (size_t k = 0; k < ne; k++) cnt[T[k].c + 1]++;
    for (size_t i = 0; i < K; i++) cnt[i + 1] += cnt[i];
    for (size_t k = 0; k < ne; k++) E[cnt[T[k].c]++] = T[k];
    free(cnt); free(T);
    return 1;
}
#endif
"""
    s = s.replace(anchor, helper + anchor)
    old = "    if (!sorted) qsort(E, ne, sizeof(Ent), cmp_ent);"
    if s.count(old) != 1: sys.exit("apply_cpu_hooks: sp_from_entries qsort anchor")
    s = s.replace(old, "#ifdef CUSKY_CPUFAST\n    if (!sorted && cusky_ent_sort(E, ne)) sorted = 1;\n#endif\n" + old)
    p.write_text(s)
    print("apply_cpu_hooks: presolve.c: sp_from_entries sorted by counting passes")
# 2. solver.c, Aop_ZR0X (the infeasible-start loop's A(Zi R0 X) on the constraints' union pattern): its loop over the
#    pattern's entries ran on one thread (diamond_patch: 32,857 entries times R0's entries, every iteration; 8 % of a
#    gdb-sampled round-2 run). Each entry writes its own element of G with the same sum in the same order: the loop on
#    the threads gives the same bits. The n x n zeroing by BRISK's parallel pzero.
p = d / "solver.c"
s = p.read_text()
if "cusky: Aop_ZR0X" not in s:
    old = '''    const Pat *u = &s->upat;
    memset(s->G, 0, sizeof(double) * (size_t)n * n);
    for (int k = 0; k < u->nf; k++) {
        const double *zp = s->Zi + (size_t)u->fr[k] * n;      /* Zi[p, r] = Zi[r, p] */'''
    new = '''    const Pat *u = &s->upat;
#ifdef CUSKY_CPUFAST
    /* cusky: Aop_ZR0X on the threads (tools/apply_cpu_hooks.py) */
    pzero((size_t)n * n, s->G);
    #pragma omp parallel for schedule(dynamic, 64) if (u->nf >= 1024 && !omp_in_parallel())
#else
    memset(s->G, 0, sizeof(double) * (size_t)n * n);
#endif
    for (int k = 0; k < u->nf; k++) {
        const double *zp = s->Zi + (size_t)u->fr[k] * n;      /* Zi[p, r] = Zi[r, p] */'''
    if s.count(old) != 1: sys.exit("apply_cpu_hooks: Aop_ZR0X anchor")
    s = s.replace(old, new)
    p.write_text(s)
    print("apply_cpu_hooks: solver.c: Aop_ZR0X on the threads")
