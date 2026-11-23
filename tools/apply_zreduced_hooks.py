#!/usr/bin/env python3
"""cuSKY, 2026-11-20: the reduced problem and the interior-point method's own point on it, CUSKY_ZREDUCED=<prefix>
(off by default; the solve is the same with or without it: the hook copies data and writes files, nothing else).

Why. With facial reduction, the native Z of the returned point lives on the reduced problem: lifted to the problem as
read (tools/apply_znative_hooks.py v5/v6), it is exact on the face and undetermined off it, and C - A*(y) - Z there is the
residual of BRISK's rebuilt duals, not of the solve. This export gives the triple on the problem the method solved, so
that the DIMACS errors can be measured there, with the method's own Z:
  * the problem: problem_prepare (problem.c) is given the problem after BRISK's whole presolve (facial reduction is its
    last stage: symmetry, sign symmetry, free elimination, trace-bound row and dual form come before it) and scales it in
    place (A~_i = d_i A_i, b~_i = d_i b_i / bs, C~ = C / cs). The hook copies the data at its entry, unscaled, keyed by
    the problem's block array, and at the output finds the copy of the solved problem; a self-check then recomputes the
    scaled data from the copy, entry by entry, as problem_prepare does (the same operations), and compares bit for bit;
  * X~ and y~: the returned point as the solve returned it on that problem (brisk_solve's Xout and yout: the scaling
    undone, X~ = bs X, y~_i = cs d_i y_i; before the postsolve; after alt_judge, the point it returned);
  * Z~: the native Z of the point whose y is returned (tools/apply_znative_hooks.py's capture on the solved problem,
    Z~ = cs Z, symmetrized; CUSKY_ZNATIVE must be set too), and that point's own X (Xcap; it differs from X~ when the
    returned X is a polish of the point).
Files: <prefix>.dat-s (SDPA sparse, read as BRISK and tools/dimacs_check.py read SDPA: min <C,X>, C = -F0, A_i = F_i,
b = the c vector; LP blocks with negative sizes), <prefix>.X and <prefix>.y (BRISK's -x and -y formats), <prefix>.Zn
with <prefix>.Zn.meta.json (the format tools/dimacs_check.py --native-z reads; it fails closed without it), <prefix>.Xcap,
<prefix>.meta.json (the problem's description, the presolve stages, the self-check, the solver's own errors of the
returned point on that problem, BRISK's norms of it). A line on stderr (the log on stdout is unchanged).
usage: python3 apply_zreduced_hooks.py <brisk dir>   (in place; idempotent; after apply_znative_hooks.py)"""
import sys, pathlib

d = pathlib.Path(sys.argv[1])
MARK = "cuSKY reduced problem"


def once(s, fname, anchor, new, where="after"):
    if s.count(anchor) != 1: sys.exit(f"apply_zreduced_hooks: {fname}: anchor {anchor[:80]!r} found {s.count(anchor)} times")
    return s.replace(anchor, anchor + new if where == "after" else new + anchor)


# ----------------------------------------------------------------------------------------------------------- problem.c
PROBLEM_C = r'''/* ---- cuSKY reduced problem (tools/apply_zreduced_hooks.py; CUSKY_ZREDUCED=<prefix>): the data problem_prepare is
 * given, copied before its scaling (the unscaled problem the interior-point method solves, BRISK's presolve done) */
typedef struct { int blk, mat, i, j; double v; } CuskyZrEnt;   /* mat 0: C; mat c > 0: constraint c (1-based); blk, i, j 0-based */
typedef struct { const void *key; int m, nblk, seq; int *type, *n; long nent; CuskyZrEnt *e; double *b; } CuskyZrSnap;
static CuskyZrSnap g_zr[8]; static int g_nzr = 0, g_zr_seq = 0;
static void zr_snap_free(CuskyZrSnap *s) { free(s->type); free(s->n); free(s->e); free(s->b); memset(s, 0, sizeof(*s)); }
static void zr_snapshot(const Problem *P) {
    const char *ev = getenv("CUSKY_ZREDUCED");
    if (!ev || !*ev) return;
    g_zr_seq++;
    int slot = -1;
    for (int q = 0; q < g_nzr; q++) if (g_zr[q].key == (const void *)P->blk) slot = q;
    if (slot < 0) {
        if (g_nzr == 8) { zr_snap_free(&g_zr[0]); memmove(&g_zr[0], &g_zr[1], sizeof(CuskyZrSnap) * 7); memset(&g_zr[7], 0, sizeof(CuskyZrSnap)); g_nzr = 7; }
        slot = g_nzr++;
    } else zr_snap_free(&g_zr[slot]);
    CuskyZrSnap *s = &g_zr[slot];
    long ne = 0;
    for (int k = 0; k < P->nblk; k++) { const Block *B = &P->blk[k]; ne += B->C.nnz; for (int t = 0; t < B->ncon; t++) ne += B->A[t].nnz; }
    s->type = malloc(sizeof(int) * ((size_t)P->nblk + 1)); s->n = malloc(sizeof(int) * ((size_t)P->nblk + 1));
    s->e = malloc(sizeof(CuskyZrEnt) * ((size_t)ne + 1)); s->b = malloc(sizeof(double) * ((size_t)P->m + 1));
    if (!s->type || !s->n || !s->e || !s->b) { zr_snap_free(s); return; }   /* (key NULL: never found; the output says so) */
    long q = 0;
    for (int k = 0; k < P->nblk; k++) {
        const Block *B = &P->blk[k];
        s->type[k] = B->type; s->n[k] = B->n;
        for (int r = 0; r < B->C.nnz; r++) { CuskyZrEnt *x = &s->e[q++]; x->blk = k; x->mat = 0; x->i = B->C.row[r]; x->j = B->C.col[r]; x->v = B->C.val[r]; }
        for (int t = 0; t < B->ncon; t++) {
            const SpSym *S = &B->A[t];
            for (int r = 0; r < S->nnz; r++) { CuskyZrEnt *x = &s->e[q++]; x->blk = k; x->mat = B->con[t] + 1; x->i = S->row[r]; x->j = S->col[r]; x->v = S->val[r]; }
        }
    }
    s->nent = q; memcpy(s->b, P->b, sizeof(double) * (size_t)P->m);
    s->m = P->m; s->nblk = P->nblk; s->seq = g_zr_seq; s->key = (const void *)P->blk;
}
/* main.c: the copy of the solved problem P, written as SDPA sparse (min <C,X>, C = -F0), after the self-check: P's data is
 * the copy times the scaling problem_prepare applied, bit for bit (nmis: entries that are not; bmis: right-hand sides).
 * Returns 1 when the file was written; why says why not */
int cusky_zr_write_problem(const char *path, const Problem *P, char *why, size_t wn, long *lines, long *nmis, double *maxdev, long *bmis, int *seq, double *b0dev) {
    *lines = 0; *nmis = 0; *maxdev = 0; *bmis = 0; *seq = 0; *b0dev = 0; why[0] = 0;
    const CuskyZrSnap *s = NULL;
    for (int q = g_nzr - 1; q >= 0 && !s; q--) if (g_zr[q].key && g_zr[q].key == (const void *)P->blk) s = &g_zr[q];
    if (!s) { snprintf(why, wn, "no copy of the solved problem's data (%d copies kept: problem_prepare did not see it)", g_nzr); return 0; }
    *seq = s->seq;
    if (s->m != P->m || s->nblk != P->nblk) { snprintf(why, wn, "the copy has m %d and %d blocks, the solved problem m %d and %d blocks", s->m, s->nblk, P->m, P->nblk); return 0; }
    for (int k = 0; k < P->nblk; k++) {
        if (s->type[k] != P->blk[k].type || s->n[k] != P->blk[k].n) { snprintf(why, wn, "block %d: the copy has type %d and order %d, the solved problem type %d and order %d", k + 1, s->type[k], s->n[k], P->blk[k].type, P->blk[k].n); return 0; }
        if (P->blk[k].type != BLK_SDP && P->blk[k].type != BLK_LP) { snprintf(why, wn, "block %d is neither semidefinite nor LP (not written)", k + 1); return 0; }
    }
    if (!P->scaled || !P->d) { snprintf(why, wn, "the solved problem is not scaled (no self-check possible)"); return 0; }
    long q = 0;
    const double ics = 1.0 / P->cs;
    for (int k = 0; k < P->nblk; k++) {
        const Block *B = &P->blk[k];
        for (int r = 0; r < B->C.nnz; r++, q++) {
            if (q >= s->nent) { snprintf(why, wn, "the solved problem has more entries than the copy (block %d, C)", k + 1); return 0; }
            const CuskyZrEnt *x = &s->e[q];
            if (x->blk != k || x->mat != 0 || x->i != B->C.row[r] || x->j != B->C.col[r]) { snprintf(why, wn, "block %d: C's entry %d is not the copy's", k + 1, r + 1); return 0; }
            const double w = x->v * ics;
            if (w != B->C.val[r]) { (*nmis)++; const double dv = fabs(w - B->C.val[r]) / fmax(fabs(B->C.val[r]), 1e-300); if (dv > *maxdev) *maxdev = dv; }
        }
        for (int t = 0; t < B->ncon; t++) {
            const SpSym *S = &B->A[t]; const double dd = P->d[B->con[t]];
            for (int r = 0; r < S->nnz; r++, q++) {
                if (q >= s->nent) { snprintf(why, wn, "the solved problem has more entries than the copy (block %d, constraint %d)", k + 1, B->con[t] + 1); return 0; }
                const CuskyZrEnt *x = &s->e[q];
                if (x->blk != k || x->mat != B->con[t] + 1 || x->i != S->row[r] || x->j != S->col[r]) { snprintf(why, wn, "block %d: constraint %d's entry %d is not the copy's", k + 1, B->con[t] + 1, r + 1); return 0; }
                const double w = x->v * dd;
                if (w != S->val[r]) { (*nmis)++; const double dv = fabs(w - S->val[r]) / fmax(fabs(S->val[r]), 1e-300); if (dv > *maxdev) *maxdev = dv; }
            }
        }
    }
    if (q != s->nent) { snprintf(why, wn, "the copy has %ld entries, the solved problem %ld", s->nent, q); return 0; }
    for (int i = 0; i < P->m; i++) {
        const double w = (s->b[i] * P->d[i]) / P->bs;
        if (w != P->b[i]) (*bmis)++;
        if (P->b0) { const double dv = fabs(s->b[i] - P->b0[i]) / fmax(fabs(P->b0[i]), 1e-300); if (s->b[i] != P->b0[i] && dv > *b0dev) *b0dev = dv; }
    }
    FILE *f = fopen(path, "w");
    if (!f) { snprintf(why, wn, "%s could not be opened", path); return 0; }
    fprintf(f, "\"cuSKY reduced problem (CUSKY_ZREDUCED): the problem BRISK's interior-point method solved, unscaled (problem_prepare's input, call %d)\n", s->seq);
    fprintf(f, "%d = mDIM\n%d = nBLOCK\n", P->m, P->nblk);
    for (int k = 0; k < P->nblk; k++) fprintf(f, "%d%s", P->blk[k].type == BLK_LP ? -P->blk[k].n : P->blk[k].n, k + 1 < P->nblk ? " " : "\n");
    for (int i = 0; i < P->m; i++) fprintf(f, "%.17g%s", s->b[i], i + 1 < P->m ? " " : "\n");
    *lines = 5;
    for (long r = 0; r < s->nent; r++) {
        const CuskyZrEnt *x = &s->e[r];
        if (x->v == 0) continue;
        fprintf(f, "%d %d %d %d %.17g\n", x->mat, x->blk + 1, x->i + 1, x->j + 1, x->mat == 0 ? -x->v : x->v);
        (*lines)++;
    }
    const int bad = ferror(f);
    if (fclose(f) != 0 || bad) { snprintf(why, wn, "writing %s failed (disk full?)", path); return 0; }
    return 1;
}
'''

# -------------------------------------------------------------------------------------------------------------- main.c
MAIN_C = r'''/* ---- cuSKY reduced problem (tools/apply_zreduced_hooks.py; CUSKY_ZREDUCED=<prefix>): the problem the interior-point
 * method solved (after BRISK's presolve, facial reduction included; unscaled) and the returned point on it: X~ and y~ as
 * the solve returned them (Xout, yout: the scaling undone, before the postsolve), the native Z~ of the point whose y is
 * returned (the capture of tools/apply_znative_hooks.py: CUSKY_ZNATIVE must be set) and that point's own X */
int cusky_zr_write_problem(const char *path, const Problem *P, char *why, size_t wn, long *lines, long *nmis, double *maxdev, long *bmis, int *seq, double *b0dev);
static int zr_write_blocks(const char *path, const Problem *P, double *const *M, long *lines) {
    FILE *f = fopen(path, "w"); *lines = 0;
    if (!f) return 0;
    for (int k = 0; k < P->nblk; k++) {
        const int n = P->blk[k].n; const double *A = M[k];
        if (!A) continue;
        if (P->blk[k].type != BLK_SDP) { for (int i = 0; i < n; i++) if (A[i] != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, i + 1, A[i]); (*lines)++; } }
        else for (int j = 0; j < n; j++) for (int i = 0; i <= j; i++) { const double v = A[i + (size_t)j * n]; if (v != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, j + 1, v); (*lines)++; } }
    }
    const int bad = ferror(f);
    return fclose(f) == 0 && !bad;
}
static void zr_output(const char *pfx, Run *u, const char *status_text) {
    const Problem *P = &u->P;
    char pwhy[700], xwhy[300], zwhy[700], path[4096];
    xwhy[0] = 0; zwhy[0] = 0;
    long pl = 0, nmis = 0, bmis = 0, xl = 0, yl = 0, zl = 0, cl = 0; double maxdev = 0, b0dev = 0; int seq = 0;
    snprintf(path, sizeof path, "%s.dat-s", pfx);
    const int pok = cusky_zr_write_problem(path, P, pwhy, sizeof pwhy, &pl, &nmis, &maxdev, &bmis, &seq, &b0dev);
    /* X~ and y~: the solve's output on the solved problem */
    int xok = 0, yok = 0, zok = 0, cok = 0;
    if (!u->X || !u->y) snprintf(xwhy, sizeof xwhy, "no returned point on the solved problem");
    else if (u->xc_p) { for (int k = 0; k < P->nblk; k++) if (u->xc_p[k] >= 0) { snprintf(xwhy, sizeof xwhy, "block %d of X is held as a cone vector", k + 1); break; } }
    if (!xwhy[0]) {
        snprintf(path, sizeof path, "%s.X", pfx); xok = zr_write_blocks(path, P, u->X, &xl);
        snprintf(path, sizeof path, "%s.y", pfx);
        FILE *f = fopen(path, "w");
        if (f) { for (int i = 0; i < P->m; i++) { fprintf(f, "%.17g\n", u->y[i]); yl++; } const int bad = ferror(f); yok = fclose(f) == 0 && !bad; }
        if (!xok || !yok) snprintf(xwhy, sizeof xwhy, "writing X or y failed");
    }
    /* Z~: the native slack of the returned point on the solved problem, and that point's own X */
    const CuskyZnCap *c = &u->zn;
    if (!c->have) snprintf(zwhy, sizeof zwhy, "no capture (CUSKY_ZNATIVE not set, or the returned point did not come from the interior-point method's output)");
    else if (!c->avail) snprintf(zwhy, sizeof zwhy, "%s", c->why);
    else if (!c->Zred || c->nred != P->nblk || !c->redn) snprintf(zwhy, sizeof zwhy, "the capture has no native Z on the solved problem (%d blocks against %d)", c->nred, P->nblk);
    else for (int k = 0; k < P->nblk; k++) if (c->redn[k] != P->blk[k].n || !c->Zred[k]) { snprintf(zwhy, sizeof zwhy, "block %d: the captured Z has order %d, the solved problem %d", k + 1, c->redn[k], P->blk[k].n); break; }
    if (!zwhy[0]) {
        snprintf(path, sizeof path, "%s.Zn", pfx); zok = zr_write_blocks(path, P, c->Zred, &zl);
        if (!zok) snprintf(zwhy, sizeof zwhy, "writing %s failed", path);
        if (c->Xcap) { snprintf(path, sizeof path, "%s.Xcap", pfx); cok = zr_write_blocks(path, P, c->Xcap, &cl); }
    }
    /* the native Z's metadata (what tools/dimacs_check.py --native-z reads) */
    snprintf(path, sizeof path, "%s.Zn.meta.json", pfx);
    FILE *m = fopen(path, "w");
    if (m) {
        char zp[4096]; snprintf(zp, sizeof zp, "%s.Zn", pfx);
        fprintf(m, "{\n \"format\": \"cusky-reduced-native-z/1\",\n \"native_z_available\": %s,\n", zok ? "true" : "false");
        fprintf(m, " \"z_kind\": \"native on the solved (reduced) problem: the interior-point method's own Z of the returned point, times cs, symmetrized; no lift, no map\",\n");
        fprintf(m, " \"reason\": "); zn_json_str(m, zwhy);
        fprintf(m, ",\n \"file\": "); zn_json_str(m, zp); fprintf(m, ",\n \"file_lines\": %ld,\n", zok ? zl : 0L);
        fprintf(m, " \"source\": {\"point\": "); zn_json_str(m, c->src); fprintf(m, ", \"iteration\": %d, \"x\": ", c->it); zn_json_str(m, c->xsrc); fprintf(m, "},\n");
        fprintf(m, " \"x_native\": %s, \"x_polished\": %s,\n", c->x_native ? "true" : "false", c->xpol ? "true" : "false");
        fprintf(m, " \"complementarity\": {\"captured_point_reduced\": %.17g, \"returned_x_reduced\": %.17g},\n", c->comp_cap, c->comp_ret);
        fprintf(m, " \"blocks\": [");
        for (int k = 0; k < P->nblk; k++) fprintf(m, "%s{\"block\": %d, \"n\": %d, \"type\": \"%s\", \"native\": %s}", k ? ", " : "", k + 1, P->blk[k].n, P->blk[k].type == BLK_LP ? "lp" : "sdp", zok ? "true" : "false");
        fprintf(m, "]\n}\n");
        if (fclose(m) != 0) fprintf(stderr, "cuSKY reduced problem: writing %s failed\n", path);
    }
    /* the description */
    int fr = 0, nfr = 0;
    const Postsolve *ps = P->ps;
    if (ps && ps->basis) for (int k = 0; k < ps->nblk_orig; k++) if (!ps->basis[k].identity) { fr = 1; nfr++; }
    snprintf(path, sizeof path, "%s.meta.json", pfx);
    m = fopen(path, "w");
    if (m) {
        fprintf(m, "{\n \"format\": \"cusky-reduced-problem/1\",\n \"status\": "); zn_json_str(m, status_text ? status_text : "");
        fprintf(m, ",\n \"problem\": {\"written\": %s, \"reason\": ", pok ? "true" : "false"); zn_json_str(m, pwhy);
        char pp[4096]; snprintf(pp, sizeof pp, "%s.dat-s", pfx);
        fprintf(m, ", \"file\": "); zn_json_str(m, pp);
        fprintf(m, ", \"lines\": %ld, \"m\": %d, \"nblk\": %d, \"prepare_call\": %d,\n  \"blocks\": [", pl, P->m, P->nblk, seq);
        for (int k = 0; k < P->nblk; k++) fprintf(m, "%s{\"block\": %d, \"n\": %d, \"type\": \"%s\"}", k ? ", " : "", k + 1, P->blk[k].n, P->blk[k].type == BLK_LP ? "lp" : P->blk[k].type == BLK_SDP ? "sdp" : "other");
        fprintf(m, "],\n  \"self_check\": {\"entries_not_bitwise\": %ld, \"entries_max_rel_dev\": %.3e, \"rhs_not_bitwise\": %ld, \"rhs_vs_b0_max_rel_dev\": %.3e, "
                   "\"note\": \"the solved problem's scaled data recomputed from the copy as problem_prepare computes it (A~ = d_i A, C~ = C (1/cs), b~ = (d_i b) / bs), compared bit for bit\"},\n", nmis, maxdev, bmis, b0dev);
        fprintf(m, "  \"scaling\": {\"cs\": %.17g, \"bs\": %.17g}, \"brisk_norms\": {\"normb1\": %.17g, \"normC1\": %.17g, \"normb2\": %.17g, \"normC2\": %.17g},\n", P->cs, P->bs, P->normb1, P->normC1, P->normb2, P->normC2);
        fprintf(m, "  \"morig\": %d, \"fr_removed\": %d, \"trace_bound_rhs\": %.17g, \"obj_off\": %.17g},\n", P->morig, P->fr_removed, P->tbR, P->obj_off);
        fprintf(m, " \"stages\": {\"facial_reduction\": %s, \"facial_reduction_blocks\": %d, \"symmetry\": %s, \"sign_symmetry\": %s, \"free_elimination\": %s, \"trace_bound_row\": %s, \"dual_form\": %s, \"star_algebra\": %s, \"blkscale\": %s, \"moment_ellipsoid\": %s, "
                   "\"note\": \"forward order: symmetry, sign symmetry, free elimination, trace-bound row, dual form, then facial reduction (the last stage before the solve)\"},\n",
                fr ? "true" : "false", nfr, u->sym ? "true" : "false", u->sign ? "true" : "false", u->fe ? "true" : "false", u->Otb ? "true" : "false", u->dual ? "true" : "false", u->alg ? "true" : "false", u->aff ? "true" : "false", u->maff ? "true" : "false");
        char xp[4096], yp[4096], zp[4096], cp[4096];
        snprintf(xp, sizeof xp, "%s.X", pfx); snprintf(yp, sizeof yp, "%s.y", pfx); snprintf(zp, sizeof zp, "%s.Zn", pfx); snprintf(cp, sizeof cp, "%s.Xcap", pfx);
        fprintf(m, " \"x\": {\"written\": %s, \"reason\": ", xok ? "true" : "false"); zn_json_str(m, xwhy); fprintf(m, ", \"file\": "); zn_json_str(m, xp);
        fprintf(m, ", \"lines\": %ld, \"what\": \"the returned X on the solved problem (brisk_solve's Xout: bs X, symmetrized; after alt_judge)\"},\n", xl);
        fprintf(m, " \"y\": {\"written\": %s, \"file\": ", yok ? "true" : "false"); zn_json_str(m, yp); fprintf(m, ", \"lines\": %ld, \"what\": \"the returned y on the solved problem (brisk_solve's yout: cs d_i y_i)\"},\n", yl);
        fprintf(m, " \"z\": {\"written\": %s, \"reason\": ", zok ? "true" : "false"); zn_json_str(m, zwhy); fprintf(m, ", \"file\": "); zn_json_str(m, zp);
        fprintf(m, ", \"lines\": %ld, \"what\": \"the native Z of the point whose y is returned (cs Z, symmetrized)\"},\n", zl);
        fprintf(m, " \"xcap\": {\"written\": %s, \"file\": ", cok ? "true" : "false"); zn_json_str(m, cp); fprintf(m, ", \"lines\": %ld, \"what\": \"that point's own X (bs X); the returned X differs when it is a polish of the point\"},\n", cl);
        fprintf(m, " \"source\": {\"point\": "); zn_json_str(m, c->src); fprintf(m, ", \"iteration\": %d, \"x\": ", c->it); zn_json_str(m, c->xsrc);
        fprintf(m, ", \"x_native\": %s, \"x_polished\": %s},\n", c->x_native ? "true" : "false", c->xpol ? "true" : "false");
        const Result *R = &u->R;
        fprintf(m, " \"solver_on_reduced\": {\"pobj\": %.17g, \"dobj\": %.17g, \"pinf\": %.17g, \"dinf\": %.17g, \"relgap\": %.17g, \"relcomp\": %.17g, \"err\": [%.17g, %.17g, %.17g, %.17g, %.17g, %.17g], "
                   "\"note\": \"the solve's own measures of the returned point on the solved problem (BRISK's normalization: 1 + normb1, 1 + normC1)\"},\n",
                R->pobj, R->dobj, R->pinf, R->dinf, R->relgap, R->relcomp, R->err[1], R->err[2], R->err[3], R->err[4], R->err[5], R->err[6]);
        fprintf(m, " \"acc_problem_as_read\": %.17g\n}\n", u->acc);
        if (fclose(m) != 0) fprintf(stderr, "cuSKY reduced problem: writing %s failed\n", path);
    }
    fprintf(stderr, "cuSKY reduced problem: %s%s (m %d, %d blocks, prepare call %d, self-check %ld/%ld not bitwise); X~ y~ %s; native Z~ %s%s\n",
            pok ? "written to " : "problem not written: ", pok ? pfx : pwhy, P->m, P->nblk, seq, nmis, bmis,
            xok && yok ? "written" : xwhy, zok ? "written" : "unavailable: ", zok ? "" : zwhy);
}
'''


p = d / "problem.c"
s = p.read_text()
if MARK not in s:
    s = once(s, "problem.c", "/* Scaling, cost-model routing and pattern analysis. */\nvoid problem_prepare(Problem *P, const Params *par) {\n", PROBLEM_C, "before")
    s = once(s, "problem.c", "void problem_prepare(Problem *P, const Params *par) {\n    int m = P->m;\n",
             "    zr_snapshot(P);   /* " + MARK + " (tools/apply_zreduced_hooks.py): the data before the scaling */\n", "after")
    p.write_text(s)
    print("apply_zreduced_hooks: problem.c: the copy at problem_prepare's entry, the writer with its self-check")
else:
    print("apply_zreduced_hooks: problem.c: already applied")

p = d / "main.c"
s = p.read_text()
if MARK not in s:
    if "static void zn_output(const char *zf, const PSOrig *O, Run *u, const char *status_text) {" not in s:
        sys.exit("apply_zreduced_hooks: main.c: tools/apply_znative_hooks.py must be applied first")
    s = once(s, "main.c", "static PSOrig *map_back(Run *u, const Params *par, double ***pXo, double **pyo, int *pnXo, int main_res, const int *xc) {\n", MAIN_C, "before")
    a = '''    { const char *zf_ = getenv("CUSKY_ZNATIVE"); if (zf_ && *zf_) zn_output(zf_, O, u, status_str[status]); }   /* cuSKY native Z */\n'''
    s = once(s, "main.c", a, '''    { const char *zr_ = getenv("CUSKY_ZREDUCED"); if (zr_ && *zr_) zr_output(zr_, u, status_str[status]); }   /* ''' + MARK + ''' */\n''', "after")
    p.write_text(s)
    print("apply_zreduced_hooks: main.c: the output of the reduced problem and the point on it")
else:
    print("apply_zreduced_hooks: main.c: already applied")
