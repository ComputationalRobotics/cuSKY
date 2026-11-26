/* cuSKY structured Direct IPM (2026-11-23): structure detection on the Newton (Schur complement) coupling and the
 * structure-aware elimination order. Called by BRISK's schur_pattern (solver.c, tools/apply_struct_hooks.py) with the
 * pattern's cliques: the Schur complement M = A W A' couples two constraints exactly when they share a PSD (or
 * second-order) block or an LP column, so M's pattern is the union of one clique ("hyperedge") per block and per LP
 * column (BRISK leaves out the dense LP columns, which it handles as a low-rank term). Nothing here reads names or files.
 *
 * Detection (the C form of bench/structured/detect_proto.py):
 *   1. border B: constraints in an outlying number of hyperedges (above max(16, 8 x the 99th percentile); at most 256);
 *   2. levels: breadth-first search over the hyperedges through shared non-border constraints, from a pseudo-peripheral
 *      hyperedge (two sweeps), per connected component;
 *   3. classes: a constraint whose hyperedges are all at level l of component c is interior to (c, l); one whose
 *      hyperedges are at levels l and l + 1 is on the interface R_(c,l); anything else is a violation;
 *   4. the check: every hyperedge at (c, l) holds only border constraints, interiors of (c, l) and interfaces R_(c,l-1),
 *      R_(c,l): then M restricted to the non-border constraints, in the order interiors, interfaces, is block
 *      tridiagonal along each chain after the interiors' elimination (S = H_RR - sum F_j' D_j^-1 F_j), with the border
 *      as a bordering block. A chain needs >= 3 levels; no violation is accepted (the structure is then "not found").
 * Order (perm[new] = old): isolated constraints, the interiors (each by AMD on its own induced pattern), the interfaces
 * in block-cyclic-reduction order (interface i = l + 1 of a chain: by the number of trailing zero bits of i, then i:
 * the odd ones first; that is nested dissection of the chain, depth log2(levels)), each by AMD on its own pattern, the
 * border last. The sparse factorization with this order is the exact Schur condensation onto the interfaces and border
 * followed by block cyclic reduction; whether it is used is decided by its symbolic flops against BRISK's own order
 * (sparse_build). */
#include "cusky_gpu.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
#include "amd.h"
#include "cusky_struct.h"

static CuskyStructInfo g_si;
static int *g_perm = NULL;     /* the structured order of the last detection (NULL: none) */
static int g_perm_m = -1;

const CuskyStructInfo *cusky_struct_info(void) { return &g_si; }
const int *cusky_struct_perm(int m) { return (g_perm && g_perm_m == m) ? g_perm : NULL; }

static int env_int(const char *n, int d) { const char *e = getenv(n); return e && *e ? atoi(e) : d; }
static double env_dbl(const char *n, double d) { const char *e = getenv(n); return e && *e ? atof(e) : d; }

int cusky_struct_on(void) { static int v = -1; if (v < 0) v = env_int("CUSKY_STRUCT", 0) != 0; return v; }
int cusky_struct_order_on(void) { return cusky_struct_on() && env_int("CUSKY_STRUCT_ORDER", 1) != 0; }
int cusky_struct_gpu_on(void) { if (!cusky_gpu_enabled()) return 0; const char *e = getenv("CUSKY_SPGPU"); if (e && *e) return atoi(e) != 0; return cusky_struct_on(); }
double cusky_struct_order_factor(void) { return env_dbl("CUSKY_STRUCT_ORDER_FACTOR", 1.0); }   /* taken iff flops < factor x BRISK's */
/* the raised adjacency cap of schur_pattern (BRISK: 2e8 entries, fixed): the fill cap that BRISK already scales with the
 * memory (g_fillmax = 1e8 x memory / 8 GB; L holds at least half the adjacency), times 2 */
long cusky_struct_adjcap(void) {      /* (the raised value; solver.c applies it only when a chain was found, or CUSKY_ADJCAP) */
    extern double brisk_mem_scale(void);
    const double c = 2.0 * 1e8 * brisk_mem_scale();
    return c > 2e8 ? (long)c : 200000000L;
}

static int cmp_int(const void *a, const void *b) { const int x = *(const int *)a, y = *(const int *)b; return (x > y) - (x < y); }
static int ctz(unsigned v) { int n = 0; if (!v) return 32; while (!(v & 1u)) { v >>= 1; n++; } return n; }

/* breadth-first levels of the hyperedges from src through non-border nodes; lev[] must be -1 on the component;
 * returns the last hyperedge reached (farthest); the visited ones are appended to q (q[*nq ..]) */
static int bfs(int src, const int *cptr, const int *cidx, const int *nptr, const int *ncl_of, const char *isb, int *lev, int *q, int *nq) {
    int h = *nq, t = *nq;
    lev[src] = 0; q[t++] = src; int last = src;
    while (h < t) {
        const int e = q[h++]; last = e;
        for (int r = cptr[e]; r < cptr[e + 1]; r++) {
            const int v = cidx[r];
            if (isb[v]) continue;
            for (int s = nptr[v]; s < nptr[v + 1]; s++) { const int e2 = ncl_of[s]; if (lev[e2] < 0) { lev[e2] = lev[e] + 1; q[t++] = e2; } }
        }
    }
    *nq = t;
    return last;
}

/* AMD order of the nodes list[0..n) on the pattern induced by the hyperedges (both ends in the list); appended to out */
static int amd_induced(const int *list, int n, const int *cptr, const int *cidx, const int *nptr, const int *ncl_of, int *loc, int *mark, int *out) {
    if (n <= 2) { for (int i = 0; i < n; i++) out[i] = list[i]; return 0; }
    for (int i = 0; i < n; i++) loc[list[i]] = i;
    long cap = 0;
    for (int i = 0; i < n; i++) { const int v = list[i]; for (int s = nptr[v]; s < nptr[v + 1]; s++) { const int e = ncl_of[s]; cap += cptr[e + 1] - cptr[e]; } }
    int *Ap = malloc(sizeof(int) * ((size_t)n + 1)), *Ai = malloc(sizeof(int) * ((size_t)cap + 1)), *P = malloc(sizeof(int) * ((size_t)n + 1));
    if (!Ap || !Ai || !P) { free(Ap); free(Ai); free(P); for (int i = 0; i < n; i++) { loc[list[i]] = -1; out[i] = list[i]; } return 1; }
    long nz = 0;
    for (int i = 0; i < n; i++) {
        const int v = list[i]; Ap[i] = (int)nz; mark[v] = v;
        for (int s = nptr[v]; s < nptr[v + 1]; s++) {
            const int e = ncl_of[s];
            for (int r = cptr[e]; r < cptr[e + 1]; r++) { const int u = cidx[r]; if (loc[u] >= 0 && mark[u] != v) { mark[u] = v; Ai[nz++] = loc[u]; } }
        }
    }
    Ap[n] = (int)nz;
    double Control[AMD_CONTROL], Info[AMD_INFO];
    amd_defaults(Control);
    const int st = (nz < 2147483647L) ? amd_order(n, Ap, Ai, P, Control, Info) : -1;
    if (st == AMD_OK || st == AMD_OK_BUT_JUMBLED) for (int i = 0; i < n; i++) out[i] = list[P[i]];
    else for (int i = 0; i < n; i++) out[i] = list[i];
    for (int i = 0; i < n; i++) { loc[list[i]] = -1; mark[list[i]] = -1; }
    free(Ap); free(Ai); free(P);
    return !(st == AMD_OK || st == AMD_OK_BUT_JUMBLED);
}

typedef struct { int key1, key2, node; } Key3;
static int cmp_key3(const void *a, const void *b) {
    const Key3 *x = a, *y = b;
    if (x->key1 != y->key1) return (x->key1 > y->key1) - (x->key1 < y->key1);
    if (x->key2 != y->key2) return (x->key2 > y->key2) - (x->key2 < y->key2);
    return (x->node > y->node) - (x->node < y->node);
}

int cusky_struct_detect(int m, int ncl, const int *cptr, const int *cidx, const int *nptr, const int *ncl_of, int verbose) {
    /* Equal dimensions and incidence counts can describe different graphs.
     * The reverse incidence is constructed deterministically from cptr/cidx. */
    static int *saved_ptr, *saved_idx, saved_order, saved_border_cap;
    static double saved_border_factor;
    const int want_order = cusky_struct_order_on();
    const int bcap = env_int("CUSKY_STRUCT_BORDER_CAP", 256);
    const double border_factor = env_dbl("CUSKY_STRUCT_BORDER_FACTOR", 8.0);
    const size_t ptr_bytes = ((size_t)ncl + 1) * sizeof(int);
    const size_t idx_bytes = ncl > 0 ? (size_t)cptr[ncl] * sizeof(int) : 0;
    if (m > 0 && ncl > 0 && saved_ptr && saved_idx && g_si.m == m && g_si.hyperedges == ncl &&
        saved_order == want_order && saved_border_cap == bcap && saved_border_factor == border_factor &&
        !memcmp(saved_ptr, cptr, ptr_bytes) && !memcmp(saved_idx, cidx, idx_bytes))
        return g_si.found;
    free(saved_ptr); free(saved_idx); saved_ptr = NULL; saved_idx = NULL;
    saved_order = want_order; saved_border_cap = bcap; saved_border_factor = border_factor;
    if (m > 0 && ncl > 0) {
        saved_ptr = malloc(ptr_bytes);
        saved_idx = malloc(idx_bytes ? idx_bytes : sizeof(int));
        if (saved_ptr && saved_idx) {
            memcpy(saved_ptr, cptr, ptr_bytes);
            if (idx_bytes) memcpy(saved_idx, cidx, idx_bytes);
        }
    }
    const double t0 = omp_get_wtime();
    memset(&g_si, 0, sizeof(g_si));
    free(g_perm); g_perm = NULL; g_perm_m = -1;
    g_si.m = m; g_si.hyperedges = ncl; g_si.ran = 1;
    if (m < 1 || ncl < 1) { snprintf(g_si.why, sizeof(g_si.why), "empty pattern"); return 0; }
    /* 1. border */
    int *deg = malloc(sizeof(int) * (size_t)m);
    char *isb = calloc((size_t)m + 1, 1);
    int npos = 0;
    for (int i = 0; i < m; i++) { deg[i] = nptr[i + 1] - nptr[i]; if (deg[i] > 0) npos++; }
    double thr = 16;
    if (npos > 0) {
        int *dd = malloc(sizeof(int) * (size_t)npos); int q = 0;
        for (int i = 0; i < m; i++) if (deg[i] > 0) dd[q++] = deg[i];
        qsort(dd, (size_t)npos, sizeof(int), cmp_int);
        const double p99 = dd[(int)floor(0.99 * (npos - 1))];
        thr = fmax(16.0, border_factor * p99);
        free(dd);
    }
    int nb = 0;
    for (int i = 0; i < m; i++) if (deg[i] > thr) { isb[i] = 1; nb++; }
    if (nb > bcap) { snprintf(g_si.why, sizeof(g_si.why), "border of %d constraints above the cap %d", nb, bcap); g_si.border = nb; free(deg); free(isb); g_si.seconds = omp_get_wtime() - t0; return 0; }
    g_si.border = nb; g_si.border_thr = thr;
    /* 2. levels per component */
    int *lev = malloc(sizeof(int) * (size_t)ncl), *comp = malloc(sizeof(int) * (size_t)ncl), *q = malloc(sizeof(int) * (size_t)ncl), *tmp = malloc(sizeof(int) * (size_t)ncl);
    for (int e = 0; e < ncl; e++) { lev[e] = -1; comp[e] = -1; }
    int ncomp = 0, maxlev = 0, nlevtot = 0;
    int *comp_nlev = malloc(sizeof(int) * ((size_t)ncl + 1));
    for (int s = 0; s < ncl; s++) {
        if (comp[s] >= 0) continue;
        int nq = 0;
        const int far = bfs(s, cptr, cidx, nptr, ncl_of, isb, lev, q, &nq);
        for (int i = 0; i < nq; i++) lev[q[i]] = -1;
        nq = 0;
        bfs(far, cptr, cidx, nptr, ncl_of, isb, lev, q, &nq);
        int L = 0;
        for (int i = 0; i < nq; i++) { comp[q[i]] = ncomp; if (lev[q[i]] + 1 > L) L = lev[q[i]] + 1; }
        comp_nlev[ncomp] = L; nlevtot += L; if (L > maxlev) maxlev = L;
        ncomp++;
    }
    (void)tmp;
    g_si.components = ncomp; g_si.levels_max = maxlev;
    /* 3. classes: cls[v] = -2 border, -1 isolated, else (comp, level, kind) packed: kind 0 interior, 1 interface */
    int *vc = malloc(sizeof(int) * (size_t)m), *vl = malloc(sizeof(int) * (size_t)m); char *vk = malloc((size_t)m);
    int nviol = 0, niso = 0;
    for (int v = 0; v < m; v++) {
        vc[v] = -1; vl[v] = -1; vk[v] = -1;
        if (isb[v]) { vk[v] = 3; continue; }
        if (deg[v] == 0) { vk[v] = 2; niso++; continue; }
        int c0 = -1, lo = 1 << 30, hi = -1, bad = 0;
        for (int s = nptr[v]; s < nptr[v + 1]; s++) {
            const int e = ncl_of[s];
            if (c0 < 0) c0 = comp[e]; else if (comp[e] != c0) bad = 1;
            if (lev[e] < lo) lo = lev[e];
            if (lev[e] > hi) hi = lev[e];
        }
        if (bad || hi - lo > 1) { vk[v] = 4; nviol++; continue; }
        vc[v] = c0; vl[v] = lo; vk[v] = hi == lo ? 0 : 1;
    }
    g_si.violations = nviol; g_si.isolated = niso;
    /* 4. the check on every hyperedge */
    long nbad = 0;
    for (int e = 0; e < ncl; e++) {
        for (int r = cptr[e]; r < cptr[e + 1]; r++) {
            const int u = cidx[r];
            if (vk[u] == 3) continue;
            if (vk[u] == 0 && vc[u] == comp[e] && vl[u] == lev[e]) continue;
            if (vk[u] == 1 && vc[u] == comp[e] && (vl[u] == lev[e] || vl[u] + 1 == lev[e])) continue;
            nbad++;
        }
    }
    g_si.check_failures = nbad;
    /* sizes */
    {
        /* interior (c, l) and interface (c, l) counts: index by a running offset per component */
        int *off = malloc(sizeof(int) * ((size_t)ncomp + 1)); off[0] = 0;
        for (int c = 0; c < ncomp; c++) off[c + 1] = off[c] + comp_nlev[c];
        int *ni = calloc((size_t)off[ncomp] + 1, sizeof(int)), *nf = calloc((size_t)off[ncomp] + 1, sizeof(int));
        for (int v = 0; v < m; v++) { if (vk[v] == 0) ni[off[vc[v]] + vl[v]]++; else if (vk[v] == 1) nf[off[vc[v]] + vl[v]]++; }
        long it = 0, ft = 0; int imax = 0, fmax_ = 0, icount = 0, fcount = 0, chains = 0;
        for (int c = 0; c < ncomp; c++) if (comp_nlev[c] >= 3) chains++;
        for (int t = 0; t < off[ncomp]; t++) {
            if (ni[t]) { icount++; it += ni[t]; if (ni[t] > imax) imax = ni[t]; }
            if (nf[t]) { fcount++; ft += nf[t]; if (nf[t] > fmax_) fmax_ = nf[t]; }
        }
        g_si.interiors = icount; g_si.interior_total = it; g_si.interior_max = imax;
        g_si.interfaces = fcount; g_si.interface_total = ft; g_si.interface_max = fmax_;
        g_si.chains = chains; g_si.reduced_dim = ft + nb;
        free(off); free(ni); free(nf);
    }
    int found = nviol == 0 && nbad == 0 && g_si.chains > 0 && g_si.interiors > 0;
    if (!found) {
        if (nviol || nbad) snprintf(g_si.why, sizeof(g_si.why), "%d constraints on non-adjacent levels (%ld check failures)", nviol, nbad);
        else if (!g_si.chains) snprintf(g_si.why, sizeof(g_si.why), "no chain of 3 or more levels (largest %d)", maxlev);
        else snprintf(g_si.why, sizeof(g_si.why), "no interior");
    } else snprintf(g_si.why, sizeof(g_si.why), "chain found");
    g_si.found = found;
    /* 5. the order */
    if (found && want_order) {
        int *perm = malloc(sizeof(int) * (size_t)m), np = 0;
        Key3 *keys = malloc(sizeof(Key3) * (size_t)m); int nk = 0;
        for (int v = 0; v < m; v++) if (vk[v] == 2) perm[np++] = v;                     /* isolated */
        /* interiors grouped by (comp, level); interfaces by (BCR rank, comp, level) */
        for (int v = 0; v < m; v++) if (vk[v] == 0) { keys[nk].key1 = vc[v]; keys[nk].key2 = vl[v]; keys[nk].node = v; nk++; }
        qsort(keys, (size_t)nk, sizeof(Key3), cmp_key3);
        int *loc = malloc(sizeof(int) * (size_t)m), *mark = malloc(sizeof(int) * (size_t)m), *grp = malloc(sizeof(int) * (size_t)m);
        for (int i = 0; i < m; i++) { loc[i] = -1; mark[i] = -1; }
        int amd_fail = 0;
        for (int a = 0; a < nk; ) {
            int b = a; while (b < nk && keys[b].key1 == keys[a].key1 && keys[b].key2 == keys[a].key2) b++;
            for (int i = a; i < b; i++) grp[i - a] = keys[i].node;
            amd_fail += amd_induced(grp, b - a, cptr, cidx, nptr, ncl_of, loc, mark, perm + np); np += b - a;
            a = b;
        }
        nk = 0;
        for (int v = 0; v < m; v++) if (vk[v] == 1) {
            const unsigned i = (unsigned)vl[v] + 1u;               /* interface i between levels i - 1 and i (1-based) */
            keys[nk].key1 = ctz(i); keys[nk].key2 = (int)i; keys[nk].node = v; nk++;   /* (the same index of several chains: one AMD group, independent parts) */
        }
        qsort(keys, (size_t)nk, sizeof(Key3), cmp_key3);
        for (int a = 0; a < nk; ) {
            int b = a; while (b < nk && keys[b].key1 == keys[a].key1 && keys[b].key2 == keys[a].key2) b++;
            for (int i = a; i < b; i++) grp[i - a] = keys[i].node;
            amd_fail += amd_induced(grp, b - a, cptr, cidx, nptr, ncl_of, loc, mark, perm + np); np += b - a;
            a = b;
        }
        for (int v = 0; v < m; v++) if (vk[v] == 3) perm[np++] = v;                     /* border */
        if (np == m) {
            /* a permutation? */
            char *seen = calloc((size_t)m, 1); int ok = 1;
            for (int i = 0; i < m && ok; i++) { if (perm[i] < 0 || perm[i] >= m || seen[perm[i]]) ok = 0; else seen[perm[i]] = 1; }
            free(seen);
            if (ok) { g_perm = perm; g_perm_m = m; perm = NULL; g_si.order_ready = 1; }
        }
        g_si.amd_failures = amd_fail;
        free(perm); free(keys); free(loc); free(mark); free(grp);
    }
    free(deg); free(isb); free(lev); free(comp); free(q); free(tmp); free(comp_nlev); free(vc); free(vl); free(vk);
    g_si.seconds = omp_get_wtime() - t0;
    if (verbose)
        printf("cuSKY structure: %s; m %d, %d hyperedges, %d components, %d chains (up to %d levels), border %d (threshold %.0f hyperedges), "
               "%d interiors (%ld constraints, largest %d), %d interfaces (%ld constraints, widest %d), reduced dimension %ld, isolated %d, "
               "violations %d, check failures %ld, order %s, %.2f s\n",
               g_si.why, m, ncl, g_si.components, g_si.chains, g_si.levels_max, g_si.border, g_si.border_thr, g_si.interiors, g_si.interior_total,
               g_si.interior_max, g_si.interfaces, g_si.interface_total, g_si.interface_max, g_si.reduced_dim, g_si.isolated, g_si.violations,
               g_si.check_failures, g_si.order_ready ? "ready" : "none", g_si.seconds);
    return found;
}
