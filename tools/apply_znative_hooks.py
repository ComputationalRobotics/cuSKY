#!/usr/bin/env python3
"""cuSKY, the Direct-IPM experiment (2026-11-18): the native dual slack Z of the returned point, CUSKY_ZNATIVE=<file>
(off by default; the solve is the same with or without it: the hooks only copy and map).

What "native" means here. BRISK's -z writes C - A'y on the problem as read: a reconstruction. Its end steps (the
polishes) keep y and recompute Z = C - A'y of the solved problem as well. The native Z of the returned point is the Z
the interior-point method maintained for the point whose y is returned:
  * solver.c keeps copies (snapshots) of every point the end steps can return, each with its own y and its own Z: the
    final iterate (X/tau, y/tau, Z/tau after the embedding), the best iterate (when BRISK stored it), the restoration
    candidate, the double-double end phase's point and the augmented-system end phase's point, each taken before any
    polish touched it;
  * at the output, the returned y is compared bit for bit with the snapshots' y; the Z of the matching snapshot is the
    native Z (times the internal scale cs, symmetrized, as blk_out does for X with bs). When the returned X is a polish
    of that point (xsrc 2), the triple is (the point's X after the polish, its y, its Z): the metadata says so.
  * no match: the native Z is unavailable (the metadata says why); nothing is written in its place.
  * the embedding's native free-variable mode keeps z = 0 on both slots of a split pair; BRISK overwrites them with a
    synthetic mu/x at the end (solver.c, the re-split): the snapshots of the embedding's points restore the 0.
Mapping to the problem as read (main.c: run_finish / map_back, the returned point only), stage by stage:
  * the postsolve stage: the identity when the presolve changed no block. Facial reduction (v4/v5): X_o = T X~ T' with
    the cumulative basis T, the data T' M T; the reduced Z determines only T' Z T, and the export is the PSD-preserving
    lift Z_o = M Z~ M', M = T (T'T)^{-1} (factor form F F', F = T (T'T)^{-1} L, Z~ = L L'; LP: z_o = z~ / t; a removed
    block 0), with self-checks (T' Z_o T = Z~, BRISK's own X_o = T X~ T') and the basis in <file>.basis;
  * the moment form of the chordal conversion and the dual form solve the dual written as a primal: the original Z is
    the solved problem's PRIMAL X of the same point (cliques summed, small blocks, LP slacks; the dual form's blocks).
    BRISK's polishes act on that primal, so this needs the returned X to be the point's own X, bit for bit (the
    snapshots keep X); otherwise unavailable. v4: the dual form is mapped at the dual stage, after BRISK's maps of X
    (facial reduction's X = T X~ T' included);
  * the trace-bound row (v4): Z~ kept on the blocks (PSD), the slack's block dropped, the row's multiplier w recorded
    (it enters the dual residual as w I); the free elimination outside the dual form (v4): LP slots back to the file's
    layout, z = 0 on the eliminated pairs;
  * the symmetry reduction: sym_unmap's map of X on the reduced blocks divided by d_r * bscale_k (an invariant Z's
    reduced blocks are d_r bscale_k W' Z W), an LP orbit's slack divided by the orbit's size; the sign symmetry: the
    embedding (sign_unmap);
  * not mapped (unavailable, with the stage named): the overlap form of the chordal conversion, facial reduction
    together with a chordal conversion, the *-algebra reduction (never applied on PLATO), blkscale / the moment
    ellipsoid, second-order-cone blocks, the solve's second point (alt_judge).
  * v4: the embedding's probe candidate (hsd_run's fallback, returned with the probe's polished X) is snapshotted where
    it is stored (its iterate's y/tau, Z/tau, X/tau), so its y is matched too (diamond_patch at -tol 1e-6).
Output: CUSKY_ZNATIVE=<file> writes <file> (the -x format: "block i j value", the upper triangle's nonzeros) and
<file>.meta.json (availability, the reason, the source point, the maps, the file's line count; v5 format
cusky-native-z/3: the lift per block and its self-checks, the corrections, the limitations). Without a native Z the
matrix file is not written. v4: <file>.reduced (the native Z on the solved problem, Z_native_reduced) and
<file>.xcap.reduced (the captured point's X there); v5: <file>.basis (the facial-reduction basis).
usage: python3 apply_znative_hooks.py <brisk dir>   (in place; idempotent)"""
import sys, pathlib

d = pathlib.Path(sys.argv[1])
MARK = "cuSKY native Z"

HEADER = r'''/* cuSKY, the Direct-IPM experiment: the native dual slack Z (tools/apply_znative_hooks.py; generated, do not edit) */
#ifndef CUSKY_ZNATIVE_H
#define CUSKY_ZNATIVE_H
#include <stdarg.h>
typedef struct {
    int have, avail;           /* a capture was made; the native Z is available */
    int nb, it, xpol;          /* blocks of the solved problem P; the source point's iteration (-1: none); X polished */
    int x_native;              /* the returned X is bitwise the source point's X (checked when xsnap) */
    double **Z;                /* P's blocks: cs * sym(Z~) (SDP n*n, LP n), the solved problem's coordinates */
    double **Zo; int nZo;      /* mapped to the problem as read (the blocks of -x), or NULL */
    char why[600], src[200], xsrc[120], maps[1200];
    double **Zred, **Xcap;     /* v4: the native Z and the captured point's X on the solved problem P (unscaled, symmetric) */
    int nred, *redn, *redt;    /* ... P's blocks: order, type (0 SDP, 1 LP, 2 other) */
    double comp_cap, comp_ret; /* <Xcap, Zred> and <X returned, Zred> on P */
    double t_lift, tbw; int have_tbw;   /* the PSD lift's time (s); the trace row's multiplier when Z~ is kept */
    char lift[1500];           /* the facial-reduction lift, per block */
    /* v5: the lift's self-checks (timed apart from the lift): max over the lifted blocks of max|T' Z_o T - Z~| / max|Z~|
     * and of max|T X~ T' - X_o| / max|X_o| (X_o: BRISK's own postsolve of the returned X); the basis file */
    double lift_res, orient_res, t_lcheck; int have_lift_res, have_orient;
    int frj_trunc;             /* v5: frj could not hold every block (the JSON stays valid; the metadata says so) */
    int nfr_identity, nfr_factor, nfr_cong, nfr_sel, nfr_removed;
    long basis_lines; int basis_ok;
    char frj[16000];           /* v5: the lift per block, JSON objects */
} CuskyZnCap;
typedef struct {
    int want;                  /* CUSKY_ZNATIVE given */
    int xsnap;                 /* the solved problem is a dual or moment form: snapshots also keep X (main.c sets it) */
    CuskyZnCap cap;            /* the last brisk_solve's returned point (solver.c) */
    CuskyZnCap cap_alt;        /* v6: the solve's second point (main.c's alt_judge may return it), when its y is a stored point's */
    int nfp; int *fpk, *fpi;   /* this solve's split free pairs in the embedding's native mode: block, slot (z = 0) */
} CuskyZn;
extern CuskyZn g_zn;
void zn_cap_free(CuskyZnCap *c);
void zn_cap_unavail(CuskyZnCap *c, const char *why);
void zn_note_map(CuskyZnCap *c, const char *what);
#endif
'''
(d / "cusky_znative.h").write_text(HEADER)


def add_include(s):
    if '#include "cusky_znative.h"' in s: return s
    i = s.index("#include")
    j = s.index("\n", i) + 1
    return s[:j] + '#include "cusky_znative.h"\n' + s[j:]


def once(s, fname, anchor, new, where="after"):
    if s.count(anchor) != 1: sys.exit(f"apply_znative_hooks: {fname}: anchor {anchor[:80]!r} found {s.count(anchor)} times")
    return s.replace(anchor, anchor + new if where == "after" else new + anchor)


ALTFN = r'''/* cuSKY native Z v6: the solve's second point (g_alt; main.c's alt_judge returns it when it is the better one on the
 * problem as read): the snapshot whose y, scaled as slot_store scales y (cs d_i y_i), is the slot's y bit for bit; its
 * own Z and X; the slot's X (blk_out, as slot_store wrote it) is the X returned with it */
static void zn_capture_alt(const Problem *P) {
    CuskyZnCap *c = &g_zn.cap_alt;
    zn_cap_free(c);
    if (!g_alt.have || !g_alt.y || !g_alt.X || g_alt.nb != P->nblk) return;
    const char *w = g_alt.what ? g_alt.what : "?";
    c->have = 1; c->nb = P->nblk; c->it = -1;
    snprintf(c->xsrc, sizeof c->xsrc, "X of the solve's second point (%s)", w);
    for (int k = 0; k < P->nblk; k++)
        if (P->blk[k].type == BLK_SOC) { snprintf(c->why, sizeof c->why, "block %d of the solved problem is a second-order cone (its native Z is not mapped)", k + 1); return; }
    int hit = -1;
    for (int q = g_nzns - 1; q >= 0 && hit < 0; q--) {
        if (!g_zns[q].y) continue;
        int eq = 1;
        for (int i = 0; i < P->m && eq; i++) { const double v = P->cs * P->d[i] * g_zns[q].y[i]; if (memcmp(&v, &g_alt.y[i], sizeof v)) eq = 0; }
        if (eq) hit = q;
    }
    if (hit < 0) { snprintf(c->why, sizeof c->why, "the returned point is the solve's second point (%s), whose y is the y of none of the %d stored points; its Z is not known", w, g_nzns); return; }
    const ZnSnap *q = &g_zns[hit];
    c->Z = calloc(P->nblk + 1, sizeof(double *)); c->nred = P->nblk;
    c->redn = calloc(P->nblk + 1, sizeof(int)); c->redt = calloc(P->nblk + 1, sizeof(int));
    c->Zred = calloc(P->nblk + 1, sizeof(double *)); c->Xcap = calloc(P->nblk + 1, sizeof(double *));
    if (!c->Z || !c->redn || !c->redt || !c->Zred || !c->Xcap) { snprintf(c->why, sizeof c->why, "out of memory for the native Z"); return; }
    double cc = 0, cr = 0; int xn = q->X != NULL;
    for (int k = 0; k < P->nblk; k++) {
        const size_t len = bsz(&P->blk[k]); const int n = P->blk[k].n, sdp = P->blk[k].type == BLK_SDP;
        c->Z[k] = malloc(sizeof(double) * (len + 1)); c->Zred[k] = malloc(sizeof(double) * (len + 1)); c->Xcap[k] = malloc(sizeof(double) * (len + 1));
        if (!c->Z[k] || !c->Zred[k] || !c->Xcap[k] || !q->Z[k] || !g_alt.X[k]) { snprintf(c->why, sizeof c->why, "out of memory for the native Z"); return; }
        const double *Zk = q->Z[k];
        if (!sdp) { for (size_t i = 0; i < len; i++) c->Z[k][i] = Zk[i] * P->cs; }
        else for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) c->Z[k][i + (size_t)j * n] = 0.5 * (Zk[i + (size_t)j * n] + Zk[j + (size_t)i * n]) * P->cs;
        memcpy(c->Zred[k], c->Z[k], sizeof(double) * len);
        if (q->X) blk_out(P, k, q->X[k], c->Xcap[k]); else memset(c->Xcap[k], 0, sizeof(double) * len);
        if (xn && memcmp(c->Xcap[k], g_alt.X[k], sizeof(double) * len)) xn = 0;
        c->redn[k] = n; c->redt[k] = sdp ? 0 : P->blk[k].type == BLK_LP ? 1 : 2;
        for (size_t i = 0; i < len; i++) { cc += c->Xcap[k][i] * c->Zred[k][i]; cr += g_alt.X[k][i] * c->Zred[k][i]; }
    }
    c->avail = 1; c->it = q->it; c->x_native = xn; c->xpol = !xn;
    snprintf(c->src, sizeof c->src, "the solve's second point (%s), which is %s", w, q->label);
    c->comp_cap = cc; c->comp_ret = cr;
}
'''

# ------------------------------------------------------------------------------------------------------------ solver.c
p = d / "solver.c"
s = p.read_text()
if MARK not in s:
    s = add_include(s)
    helpers = r'''/* ---- cuSKY native Z (tools/apply_znative_hooks.py): snapshots of the returnable points, the capture at the output */
static void blk_out(const Problem *P, int k, const double *Xk, double *dst);
CuskyZn g_zn;
typedef struct { const char *label; int it, nb; double *y; double **Z; double **X; } ZnSnap;
static ZnSnap g_zns[8]; static int g_nzns = 0;
static ZnSnap g_znfb;   /* v4: the iterate of the embedding's probe candidate (its y/tau, Z/tau, X/tau) */
void zn_cap_free(CuskyZnCap *c) {
    if (c->Z) { for (int k = 0; k < c->nb; k++) free(c->Z[k]); free(c->Z); }
    if (c->Zo) { for (int k = 0; k < c->nZo; k++) free(c->Zo[k]); free(c->Zo); }
    if (c->Zred) { for (int k = 0; k < c->nred; k++) free(c->Zred[k]); free(c->Zred); }
    if (c->Xcap) { for (int k = 0; k < c->nred; k++) free(c->Xcap[k]); free(c->Xcap); }
    free(c->redn); free(c->redt);
    memset(c, 0, sizeof(*c));
}
void zn_cap_unavail(CuskyZnCap *c, const char *why) {
    if (!c->have || !c->avail) return;                 /* (the first reason stays) */
    if (c->Zo) { for (int k = 0; k < c->nZo; k++) free(c->Zo[k]); free(c->Zo); c->Zo = NULL; c->nZo = 0; }
    c->avail = 0; snprintf(c->why, sizeof c->why, "%s", why);
}
void zn_note_map(CuskyZnCap *c, const char *what) {
    const size_t l = strlen(c->maps);
    snprintf(c->maps + l, sizeof c->maps - l, "%s%s", l ? "; " : "", what);
}
static void zn_snaps_free(void) {
    for (int q = 0; q < g_nzns; q++) {
        free(g_zns[q].y);
        if (g_zns[q].Z) { for (int k = 0; k < g_zns[q].nb; k++) free(g_zns[q].Z[k]); free(g_zns[q].Z); }
        if (g_zns[q].X) { for (int k = 0; k < g_zns[q].nb; k++) free(g_zns[q].X[k]); free(g_zns[q].X); }
    }
    memset(g_zns, 0, sizeof(g_zns)); g_nzns = 0;
    free(g_znfb.y);
    if (g_znfb.Z) { for (int k = 0; k < g_znfb.nb; k++) free(g_znfb.Z[k]); free(g_znfb.Z); }
    if (g_znfb.X) { for (int k = 0; k < g_znfb.nb; k++) free(g_znfb.X[k]); free(g_znfb.X); }
    memset(&g_znfb, 0, sizeof(g_znfb));
}
/* a copy of a point's y and Z (Z given per block); zero_pairs: the embedding's native free pairs back to z = 0 */
static void zn_snap(const Problem *P, double *const *Z, const double *y, const char *label, int it, int zero_pairs, double *const *X) {
    if (g_nzns >= 8 || !Z || !y) return;
    ZnSnap *q = &g_zns[g_nzns];
    q->label = label; q->it = it; q->nb = P->nblk;
    q->y = malloc(sizeof(double) * (P->m + 1)); q->Z = calloc(P->nblk + 1, sizeof(double *));
    if (!q->y || !q->Z) { free(q->y); free(q->Z); memset(q, 0, sizeof(*q)); return; }
    memcpy(q->y, y, sizeof(double) * P->m);
    for (int k = 0; k < P->nblk; k++) {
        const size_t len = bsz(&P->blk[k]);
        if (!Z[k] || !(q->Z[k] = malloc(sizeof(double) * (len + 1)))) {
            for (int j = 0; j < k; j++) free(q->Z[j]);
            free(q->y); free(q->Z); memset(q, 0, sizeof(*q)); return;
        }
        memcpy(q->Z[k], Z[k], sizeof(double) * len);
    }
    if (zero_pairs) for (int f = 0; f < g_zn.nfp; f++) q->Z[g_zn.fpk[f]][g_zn.fpi[f]] = 0.0;
    if (X && (q->X = calloc(P->nblk + 1, sizeof(double *)))) {   /* (v4: always: the captured X; for a dual or moment form its X is the original Z) */
        for (int k = 0; k < P->nblk; k++) {
            const size_t len = bsz(&P->blk[k]);
            if (!X[k] || !(q->X[k] = malloc(sizeof(double) * (len + 1)))) { for (int j = 0; j < k; j++) free(q->X[j]); free(q->X); q->X = NULL; break; }
            memcpy(q->X[k], X[k], sizeof(double) * len);
        }
    }
    g_nzns++;
}
/* which: 0 S.Z (the point in hand), 1 S.Zb (the best iterate), 2 S.Zr (the restoration candidate) */
static void zn_snap_S(const Problem *P, const BS *S, int which, const double *y, const char *label, int it, int zero_pairs) {
    double **Z = malloc(sizeof(double *) * (P->nblk + 1)), **X = malloc(sizeof(double *) * (P->nblk + 1));
    if (!Z || !X) { free(Z); free(X); return; }
    for (int k = 0; k < P->nblk; k++) { Z[k] = which == 2 ? S[k].Zr : which == 1 ? S[k].Zb : S[k].Z; X[k] = which == 2 ? S[k].Xr : which == 1 ? S[k].Xb : S[k].X; }
    zn_snap(P, Z, y, label, it, zero_pairs, X);
    free(Z); free(X);
}
/* v4: the embedding's probe candidate (hsd_run keeps fby = y/tau with the probe's POLISHED X, Z): its iterate's own
 * y/tau, Z/tau, X/tau, taken where the candidate is stored, replaced with it */
static void zn_snap_fb(const Problem *P, const BS *S, double tau, const double *yt, int it) {
    ZnSnap keep[8]; const int nk = g_nzns; memcpy(keep, g_zns, sizeof(keep));
    free(g_znfb.y);
    if (g_znfb.Z) { for (int k = 0; k < g_znfb.nb; k++) free(g_znfb.Z[k]); free(g_znfb.Z); }
    if (g_znfb.X) { for (int k = 0; k < g_znfb.nb; k++) free(g_znfb.X[k]); free(g_znfb.X); }
    memset(&g_znfb, 0, sizeof(g_znfb));
    double **Z = calloc(P->nblk + 1, sizeof(double *)), **X = calloc(P->nblk + 1, sizeof(double *)); int ok = Z && X;
    const double it_ = tau > 0 ? 1.0 / tau : 1.0;
    for (int k = 0; ok && k < P->nblk; k++) {
        const size_t len = bsz(&P->blk[k]);
        if (!(Z[k] = malloc(sizeof(double) * (len + 1))) || !(X[k] = malloc(sizeof(double) * (len + 1)))) { ok = 0; break; }
        for (size_t i = 0; i < len; i++) { Z[k][i] = S[k].Z[i] / (tau > 0 ? tau : 1.0); X[k][i] = S[k].X[i] / (tau > 0 ? tau : 1.0); }
    }
    (void)it_;
    if (ok) { g_nzns = 0; zn_snap(P, Z, yt, "the iterate of the embedding's probe candidate", it, 0, X); if (g_nzns == 1) g_znfb = g_zns[0]; }
    memcpy(g_zns, keep, sizeof(keep)); g_nzns = nk;
    if (Z) { for (int k = 0; k < P->nblk; k++) free(Z[k]); free(Z); }
    if (X) { for (int k = 0; k < P->nblk; k++) free(X[k]); free(X); }
}
/* the output: the snapshot whose y is the returned y, bit for bit; its Z as the output scales X (cs instead of bs) */
static void zn_capture_alt(const Problem *P);   /* v6 (after the slots' definitions) */
static void zn_capture(const Problem *P, const BS *S, const double *y, int xsrc) {
    CuskyZnCap *c = &g_zn.cap;
    zn_capture_alt(P);   /* v6: the second point too, while the snapshots exist */
    zn_cap_free(c);
    c->have = 1; c->nb = P->nblk; c->it = -1; c->xpol = xsrc == 2;
    snprintf(c->xsrc, sizeof c->xsrc, "%s", xsrc == 2 ? "X of that point after BRISK's polish (y unchanged)" : xsrc == 1 ? "X of the best iterate" : "X of the point in hand");
    for (int k = 0; k < P->nblk; k++)
        if (P->blk[k].type == BLK_SOC) {
            snprintf(c->why, sizeof c->why, "block %d of the solved problem is a second-order cone (its native Z is not mapped)", k + 1);
            zn_snaps_free(); return;
        }
    int hit = -1;
    for (int q = g_nzns - 1; q >= 0 && hit < 0; q--)
        if (g_zns[q].y && !memcmp(g_zns[q].y, y, sizeof(double) * P->m)) hit = q;
    if (hit < 0 && g_znfb.y && g_nzns < 8 && !memcmp(g_znfb.y, y, sizeof(double) * P->m)) {   /* v4: the probe candidate's iterate */
        g_zns[g_nzns] = g_znfb; memset(&g_znfb, 0, sizeof(g_znfb)); hit = g_nzns++;
    }
    if (hit < 0) {
        snprintf(c->why, sizeof c->why, "the returned y is the y of none of the stored points (%d stored); its Z is not known", g_nzns);
        zn_snaps_free(); return;
    }
    c->Z = calloc(P->nblk + 1, sizeof(double *));
    if (!c->Z) { snprintf(c->why, sizeof c->why, "out of memory for the native Z"); zn_snaps_free(); return; }
    for (int k = 0; k < P->nblk; k++) {
        const size_t len = bsz(&P->blk[k]);
        const double *Zk = g_zns[hit].Z[k];
        c->Z[k] = malloc(sizeof(double) * (len + 1));
        if (!c->Z[k]) { snprintf(c->why, sizeof c->why, "out of memory for the native Z"); zn_snaps_free(); return; }
        if (P->blk[k].type != BLK_SDP) { for (size_t i = 0; i < len; i++) c->Z[k][i] = Zk[i] * P->cs; continue; }
        const int n = P->blk[k].n;
        for (int j = 0; j < n; j++)
            for (int i = 0; i < n; i++)
                c->Z[k][i + (size_t)j * n] = 0.5 * (Zk[i + (size_t)j * n] + Zk[j + (size_t)i * n]) * P->cs;
    }
    c->avail = 1; c->it = g_zns[hit].it;
    if (g_zns[hit].X) {   /* the returned X is the point's own X, bit for bit? */
        c->x_native = 1;
        for (int k = 0; k < P->nblk && c->x_native; k++) {
            const double *Xr = xsrc == 2 ? S[k].G : xsrc == 1 ? S[k].Xb : S[k].X;
            if (memcmp(Xr, g_zns[hit].X[k], sizeof(double) * bsz(&P->blk[k]))) c->x_native = 0;
        }
    }
    snprintf(c->src, sizeof c->src, "%s", g_zns[hit].label);
    /* v4: the native Z and the point's X on P (as the output scales them), the complementarities of both X */
    c->nred = P->nblk; c->redn = calloc(P->nblk + 1, sizeof(int)); c->redt = calloc(P->nblk + 1, sizeof(int));
    c->Zred = calloc(P->nblk + 1, sizeof(double *)); c->Xcap = calloc(P->nblk + 1, sizeof(double *));
    double cc = 0, cr = 0;
    for (int k = 0; c->Zred && c->Xcap && c->redn && c->redt && k < P->nblk; k++) {
        const size_t len = bsz(&P->blk[k]); const int n = P->blk[k].n, sdp = P->blk[k].type == BLK_SDP;
        c->redn[k] = n; c->redt[k] = sdp ? 0 : P->blk[k].type == BLK_LP ? 1 : 2;
        c->Zred[k] = malloc(sizeof(double) * (len + 1)); c->Xcap[k] = malloc(sizeof(double) * (len + 1));
        double *Xr = malloc(sizeof(double) * (len + 1));
        if (!c->Zred[k] || !c->Xcap[k] || !Xr) { free(Xr); break; }
        memcpy(c->Zred[k], c->Z[k], sizeof(double) * len);
        if (g_zns[hit].X) blk_out(P, k, g_zns[hit].X[k], c->Xcap[k]); else memset(c->Xcap[k], 0, sizeof(double) * len);
        blk_out(P, k, xsrc == 2 ? S[k].G : xsrc == 1 ? S[k].Xb : S[k].X, Xr);
        for (size_t i = 0; i < len; i++) { cc += c->Xcap[k][i] * c->Zred[k][i]; cr += Xr[i] * c->Zred[k][i]; }
        free(Xr); (void)n;
    }
    c->comp_cap = cc; c->comp_ret = cr;
    zn_snaps_free();
}
'''
    s = once(s, "solver.c", "static void blk_out(const Problem *P, int k, const double *Xk, double *dst) {\n", helpers, "before")
    s = once(s, "solver.c", "static void alt_store(const Problem *P, double *const *Xk, const double *y, const Result *R, const char *what) { slot_store(&g_alt, P, Xk, y, R, what); }\n", ALTFN)
    s = once(s, "solver.c", "static int brisk_solve_body(Problem *P, const Params *par_user, Result *R, double *yout, double **Xout) {\n",
             "    { const char *e_ = getenv(\"CUSKY_ZNATIVE\"); g_zn.want = e_ && *e_; g_zn.nfp = 0; zn_snaps_free(); }   /* " + MARK + " */\n")
    split = ("        for (int f = 0; f < nf; f++) {\n            for (int w = 0; w < 3; w++) {\n"
             "                if ((w == 1 && !keep_best) || (w == 2 && !(rc && rc->have))) continue;\n")
    s = once(s, "solver.c", split, r'''        if (g_zn.want) {   /* cuSKY native Z: the slots of the split pairs, whose native z is 0 in this mode */
            int *nk_ = realloc(g_zn.fpk, sizeof(int) * (2 * (size_t)nf + 1)); if (nk_) g_zn.fpk = nk_;
            int *ni_ = realloc(g_zn.fpi, sizeof(int) * (2 * (size_t)nf + 1)); if (ni_) g_zn.fpi = ni_;
            g_zn.nfp = 0;
            if (nk_ && ni_) for (int f = 0; f < nf; f++) {
                g_zn.fpk[g_zn.nfp] = FV.kb[f]; g_zn.fpi[g_zn.nfp++] = FV.ip[f];
                g_zn.fpk[g_zn.nfp] = FV.kb[f]; g_zn.fpi[g_zn.nfp++] = FV.im[f];
            }
        }
''', "before")
    s = once(s, "solver.c", "    for (int k = 0; k < nb; k++) S[k].zon = 0;     /* polishing and endgame: the dense Zi and factors */\n", r'''    if (g_zn.want) {   /* cuSKY native Z: the points the end steps can return, each with its own y and Z */
        zn_snap_S(P, S, 0, y, "the final iterate", it, g_zn.nfp > 0);
        if (keep_best && !g_epol_fb) zn_snap_S(P, S, 1, ybest, "the best iterate", it_best, g_zn.nfp > 0);
        if (rc.y && rc.have) zn_snap_S(P, S, 2, rc.y, "the restoration candidate", rc.it, g_zn.nfp > 0);
    }
''', "before")
    s = once(s, "solver.c", "static int hsd_run(Problem *P, const Params *par, Result *R, BS *S, Schur *Sc, double *y,\n",
             "static void zn_snap_fb(const Problem *P, const BS *S, double tau, const double *yt, int it);   /* " + MARK + " v4 */\n", "before")
    s = once(s, "solver.c", "                memcpy(fby, a0, sizeof(double) * m);\n",
             "                if (g_zn.want) zn_snap_fb(P, S, tau, a0, it);   /* " + MARK + " v4: the probe candidate's iterate */\n")
    s = once(s, "solver.c", "                else dd_ok = dd_endgame(P, Xs, Zs, yc, par, dd_maxit, par->tol, par->verbose, dd_meas_cb, &mctx, ddbar);\n",
             "                if (g_zn.want && dd_ok > 0) zn_snap(P, Zs, yc, \"the double-double end phase's point\", -1, 0, Xs);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "                if (aug_endgame(P, S, &Sc, augX, augZ, augy, par, Ntot, augend > 1 ? augend : 15, wbud, work_it, par->verbose, &augR)) {\n",
             "                    if (g_zn.want) zn_snap(P, augZ, augy, \"the augmented-system end phase's point\", -1, 0, augX);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "    if (Xout) for (int k = 0; k < nb; k++) blk_out(P, k, xsrc == 2 ? S[k].G : xsrc == 1 ? S[k].Xb : S[k].X, Xout[k]);\n",
             "    if (g_zn.want) zn_capture(P, S, y, xsrc);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "        int st2 = brisk_solve(P, &p2, &R2, y2, X2);\n",
             "        CuskyZnCap zn_first_ = g_zn.cap; memset(&g_zn.cap, 0, sizeof(g_zn.cap));   /* " + MARK + ": the first solve's, while the retry runs */\n"
             "        CuskyZnCap zn_alt_first_ = g_zn.cap_alt; memset(&g_zn.cap_alt, 0, sizeof(g_zn.cap_alt));   /* " + MARK + " v6: its second point's */\n", "before")
    s = once(s, "solver.c", "            alt_free(&alt1);                                 /* the retry's own earlier point, if any, goes with its result */\n",
             "            zn_cap_free(&zn_first_); zn_cap_free(&zn_alt_first_);   /* " + MARK + ": the retry's point is returned */\n")
    s = once(s, "solver.c", "            alt_free(&g_alt); g_alt = alt1;\n",
             "            zn_cap_free(&g_zn.cap); g_zn.cap = zn_first_; zn_cap_free(&g_zn.cap_alt); g_zn.cap_alt = zn_alt_first_;   /* " + MARK + ": the first solve's point is returned */\n")
    p.write_text(s)
    print("apply_znative_hooks: solver.c: snapshots, the capture at the output, the retry")

# -------------------------------------------------------------------------------------------------------------- main.c
p = d / "main.c"
s = p.read_text()
if MARK not in s:
    s = add_include(s)
    s = once(s, "main.c", "} Run;\n", "    CuskyZnCap zn;          /* cuSKY native Z of the returned point (tools/apply_znative_hooks.py) */\n"
             "    CuskyZnCap zn_alt;      /* v6: of the solve's second point (alt_judge) */\n", "before")
    s = once(s, "main.c", "    brisk_solve(P, par, R, u->y, u->X);\n",
             "    zn_cap_free(&u->zn); u->zn = g_zn.cap; memset(&g_zn.cap, 0, sizeof(g_zn.cap));   /* " + MARK + " */\n"
             "    zn_cap_free(&u->zn_alt); u->zn_alt = g_zn.cap_alt; memset(&g_zn.cap_alt, 0, sizeof(g_zn.cap_alt));   /* " + MARK + " v6 */\n")
    s = once(s, "main.c", "    brisk_solve(P, par, R, u->y, u->X);\n",
             "    g_zn.xsnap = u->dual != NULL || (P->ps && P->ps->mom);   /* " + MARK + ": a dual or moment form keeps the original Z in X */\n", "before")
    s = once(s, "main.c", "static void run_free(Run *u) {\n", "    zn_cap_free(&u->zn); zn_cap_free(&u->zn_alt);   /* " + MARK + " */\n")
    s = once(s, "main.c", "            u->Xo = Xo2; u->nXo = nXo2; Xo2 = NULL;\n", r'''            if (u->zn.have) {   /* cuSKY native Z v6: the second point's own capture replaces the returned point's */
                zn_cap_free(&u->zn); u->zn = u->zn_alt; memset(&u->zn_alt, 0, sizeof(u->zn_alt));
                if (!u->zn.have) { u->zn.have = 1; snprintf(u->zn.why, sizeof u->zn.why, "the returned point is the solve's second point (alt_judge), whose Z was not captured"); }
            }
''', "before")
    s = once(s, "main.c", "            free(u->y); u->y = ya; ya = NULL;\n", r'''            if (u->zn.have && u->zn.avail) {   /* cuSKY native Z v6: mapped along the stages (no orientation check: Xo is already mapped back) */
                const int nx_ = u->nXo; u->nXo = -1; zn_map_chain(u); u->nXo = nx_;
            }
''')
    # the map to the problem as read, along map_back's stages (the returned point only)
    a = "    double **Xo = *pXo, *yo = *pyo;\n"
    s = once(s, "main.c", a, r'''    double **zn_Z = NULL; int zn_nb = 0;   /* cuSKY native Z, carried along the stages (main_res only) */
    if (main_res && u->zn.have && u->zn.avail) zn_Z = zn_p2o(u, &zn_nb);
''')
    s = once(s, "main.c", "    if (u->Otb) {\n", r'''    if (zn_Z && u->Otb && !u->dual) {   /* cuSKY native Z v4: the trace-bound row: Z~ kept (PSD); its multiplier w enters the residual */
        u->zn.tbw = yo[O->m - 1]; u->zn.have_tbw = 1;
        free(zn_Z[O->nblk - 1]); zn_Z[O->nblk - 1] = NULL; zn_nb = O->nblk - 1;
        zn_note_map(&u->zn, "trace-bound row: Z~ kept on the blocks (PSD; the row's multiplier w enters the dual residual as w I on the semidefinite blocks), the slack's block dropped");
    }
''', "before")
    s = once(s, "main.c", "    if (u->fe) {\n", r'''    if (zn_Z && u->fe && !u->dual) {   /* cuSKY native Z v4: the free elimination: LP slots back to the file's layout */
        char why_[300]; why_[0] = 0;
        double **zf_ = zn_fe(u->fe, zn_Z, O, u->Ofile, why_, sizeof why_);
        zn_free_blocks(zn_Z, zn_nb); zn_Z = zf_; zn_nb = u->Ofile->nblk;
        if (zn_Z) zn_note_map(&u->zn, "free elimination: the SDP blocks unchanged, LP slots back to the file's layout, z = 0 on the eliminated pairs");
        else zn_cap_unavail(&u->zn, why_);
    }
''', "before")
    stages = [
              ("    if (u->alg) {\n", "u->alg", "the *-algebra block diagonalisation"),
              ("    if (u->aff || u->maff) {\n", "u->aff || u->maff", "the scaled coordinates (blkscale / moment ellipsoid)")]
    for anchor, cond, what in stages:
        s = once(s, "main.c", anchor, f'''    if (zn_Z && ({cond})) {{ zn_free_blocks(zn_Z, zn_nb); zn_Z = NULL; zn_cap_unavail(&u->zn, "{what}: its map of the native Z is not implemented"); }}   /* {MARK} */\n''', "before")
    # the stages with a map (v2: the symmetry and sign-symmetry reductions; v3: the dual form)
    s = once(s, "main.c", "    if (u->dual) {\n", r'''    if (u->dual && main_res && u->zn.have && u->zn.avail) {   /* cuSKY native Z: the dual form: Z from the primal X' */
        zn_free_blocks(zn_Z, zn_nb); zn_Z = NULL; char why_[300]; why_[0] = 0;
        int zn_fromcap = 0;
        if (!u->zn.x_native) {   /* v5: the returned X' is polished: the captured point's own X', mapped as BRISK maps X */
            const PSOrig *Oc_ = NULL; double **Xc_ = zn_xcap_to_dual_stage(u, &Oc_, why_, sizeof why_);
            if (Xc_) { zn_Z = zn_dual(u->dual, Xc_, Oc_, why_, sizeof why_); zn_free_blocks(Xc_, Oc_->nblk); zn_fromcap = 1; }
        }
        else zn_Z = zn_dual(u->dual, Xo, O, why_, sizeof why_);
        if (zn_Z) { zn_nb = u->dual->nblk; zn_note_map(&u->zn, zn_fromcap ? "dual form: the original Z = the solved problem's primal X' of the CAPTURED point (the returned X' is a polish of it): Xcap mapped as BRISK maps X (the postsolve's T X~ T', the trace-bound slack dropped, the free elimination's LP layout), then Z_k = X'_sdpmap(k), LP slots from the nonnegative block, free pairs 0" : "dual form: the original Z = the solved problem's primal X' of the same point (Z_k = X'_sdpmap(k), LP slots from the nonnegative block, free pairs 0)"); }
        else zn_cap_unavail(&u->zn, why_);
    }
''', "before")
    s = once(s, "main.c", "    if (u->sym) {\n", r'''    if (zn_Z && u->sym) {   /* cuSKY native Z: the symmetry reduction */
        double **zs_ = zn_sym(u->sym, zn_Z, O, u->Osym);
        zn_free_blocks(zn_Z, zn_nb); zn_Z = zs_; zn_nb = u->Osym->nblk;
        if (zn_Z) zn_note_map(&u->zn, "symmetry reduction: Z_k = sum_r sum_i W_ri (Z_r / (d_r bscale_k)) W_ri' (the adapted basis and the exchanged blocks; sym_unmap's map of X on the rescaled blocks), an LP orbit z / |orbit|, the group average");
        else zn_cap_unavail(&u->zn, "the symmetry reduction: out of memory for the native Z");
    }
''', "before")
    s = once(s, "main.c", "    if (u->sign) {\n", r'''    if (zn_Z && u->sign) {   /* cuSKY native Z: the sign-symmetry reduction */
        double **zs_ = zn_sign(u->sign, zn_Z, u->Osign);
        zn_free_blocks(zn_Z, zn_nb); zn_Z = zs_; zn_nb = u->Osign->nblk;
        if (zn_Z) zn_note_map(&u->zn, "sign-symmetry reduction: the class blocks embedded, zero between classes (sign_unmap's map of X)");
        else zn_cap_unavail(&u->zn, "the sign-symmetry reduction: out of memory for the native Z");
    }
''', "before")
    a = "    *pXo = Xo; *pyo = yo;\n    return O;\n}\n"
    s = once(s, "main.c", a, f'''    if (zn_Z) {{ u->zn.Zo = zn_Z; u->zn.nZo = zn_nb; }}   /* {MARK}: on the problem the point maps to (O) */\n''', "before")
    # the helpers: before map_back
    helpers = r'''/* ---- cuSKY native Z (tools/apply_znative_hooks.py): from the solved problem P to O (postsolve's stage) and the output */
static void zn_free_blocks(double **Z, int nb) { if (Z) { for (int k = 0; k < nb; k++) free(Z[k]); free(Z); } }
/* a copy of blocks (sizes from O) and zero blocks of another problem */
static double **zn_copy_blocks(double **Z, const PSOrig *O) {
    double **C = calloc(O->nblk + 1, sizeof(double *)); if (!C) return NULL;
    for (int k = 0; k < O->nblk; k++) {
        const size_t len = O->bs[k] < 0 ? (size_t)-O->bs[k] : (size_t)O->bs[k] * O->bs[k];
        if (!(C[k] = malloc(sizeof(double) * (len + 1)))) { zn_free_blocks(C, k); return NULL; }
        memcpy(C[k], Z[k], sizeof(double) * len);
    }
    return C;
}
static double **zn_zero_blocks(const PSOrig *O) {
    double **C = calloc(O->nblk + 1, sizeof(double *)); if (!C) return NULL;
    for (int k = 0; k < O->nblk; k++) {
        const size_t len = O->bs[k] < 0 ? (size_t)-O->bs[k] : (size_t)O->bs[k] * O->bs[k];
        if (!(C[k] = calloc(len + 1, sizeof(double)))) { zn_free_blocks(C, k); return NULL; }
    }
    return C;
}
/* the moment form of the chordal conversion (chordal.c): the solved problem's primal X~ is the original dual slack:
 * one row per moment, Z_ab = sum over the cliques t containing (a, b) of X~_t,ab (coefficient 1/2 on each off-diagonal
 * pair), the small SDP blocks Z = X~, the LP slacks z = X~ of the LP block [slacks | y+ | y-]; a multiplier eliminated
 * through its slack row has z_s = |a| ysc_i x~_s (PSMoment). Blocks: cliques in order, then the small SDP blocks. */
static double **zn_moment(Run *u, char *why, size_t wn) {
    const Problem *P = &u->P; const PSMoment *M = P->ps->mom; const PSOrig *O = u->O;
    if (!u->X) { snprintf(why, wn, "the moment form: no primal of the solved problem"); return NULL; }
    if (M->nblk0 != O->nblk) { snprintf(why, wn, "the moment form: %d blocks before the conversion, %d in the postsolve's problem", M->nblk0, O->nblk); return NULL; }
    double **Z = zn_zero_blocks(O);
    if (!Z) { snprintf(why, wn, "the moment form: out of memory for the native Z"); return NULL; }
    int t0 = 0;
    for (int d = 0; d < M->nd; d++) {
        const PSChordal *r = &M->dch[d]; const int k = M->dpos[d], n = abs(O->bs[k]);
        for (int t = 0; t < r->ncl; t++) {
            const int c = r->cptr[t + 1] - r->cptr[t], *idx = r->cv + r->cptr[t];
            if (t0 + t >= P->nblk || P->blk[t0 + t].n != c || P->blk[t0 + t].type != BLK_SDP) { snprintf(why, wn, "the moment form: clique block %d does not match", t0 + t + 1); zn_free_blocks(Z, O->nblk); return NULL; }
            const double *Xc = u->X[t0 + t];
            for (int b = 0; b < c; b++) for (int a = 0; a < c; a++) Z[k][idx[a] + (size_t)idx[b] * n] += Xc[a + (size_t)b * c];
        }
        t0 += r->ncl;
    }
    int s = t0, slack0 = 0;
    for (int k = 0; k < O->nblk; k++) {
        int dec = 0; for (int d = 0; d < M->nd; d++) if (M->dpos[d] == k) dec = 1;
        if (dec) continue;
        const int n = abs(O->bs[k]);
        if (O->bs[k] > 0) {
            if (s >= P->nblk || P->blk[s].n != n || P->blk[s].type != BLK_SDP) { snprintf(why, wn, "the moment form: small block %d does not match", s + 1); zn_free_blocks(Z, O->nblk); return NULL; }
            memcpy(Z[k], u->X[s], sizeof(double) * (size_t)n * n); s++;
        } else {
            if (M->tlp >= P->nblk || P->blk[M->tlp].type != BLK_LP) { snprintf(why, wn, "the moment form: no LP block"); zn_free_blocks(Z, O->nblk); return NULL; }
            for (int j = 0; j < n; j++) Z[k][j] = u->X[M->tlp][slack0 + j];
            slack0 += n;
        }
    }
    if (s != M->tlp) { snprintf(why, wn, "the moment form: %d blocks before the LP block, expected %d", s, M->tlp); zn_free_blocks(Z, O->nblk); return NULL; }
    if (M->ne > 0) {   /* slacks of eliminated multipliers: z_s = |a| ysc_i x~_s, in the global slack numbering */
        int *lpk = malloc(sizeof(int) * (slack0 + 1)), *lpj = malloc(sizeof(int) * (slack0 + 1)); int q0 = 0;
        if (!lpk || !lpj) { free(lpk); free(lpj); snprintf(why, wn, "the moment form: out of memory"); zn_free_blocks(Z, O->nblk); return NULL; }
        for (int k = 0; k < O->nblk; k++) if (O->bs[k] < 0) for (int j = 0; j < -O->bs[k]; j++) { lpk[q0] = k; lpj[q0] = j; q0++; }
        for (int e = 0; e < M->ne; e++) {
            const int i = M->e_i[e], sl = M->e_s[e];
            if (sl < 0 || sl >= slack0 || !M->ysc) { snprintf(why, wn, "the moment form: eliminated multiplier %d without its slack", e); free(lpk); free(lpj); zn_free_blocks(Z, O->nblk); return NULL; }
            Z[lpk[sl]][lpj[sl]] = fabs(M->e_a[e]) * M->ysc[i] * u->X[M->tlp][sl];
        }
        free(lpk); free(lpj);
    }
    return Z;
}
/* the dual form (dualize.c): the solved problem's primal X' (as map_back has it at the dual stage, after the trace bound
 * and the free elimination are undone) is the original dual slack: Z_k = X'_{sdpmap[k]} (each row an entry, coefficient
 * 1/2 on each off-diagonal pair), an LP slot's z = X'_{zblk}[row - (mp - nz - np)], a free pair's slots z = 0 */
static double **zn_dual(const PSDual *D, double **Xp, const PSOrig *Op, char *why, size_t wn) {
    double **Z = calloc(D->nblk + 1, sizeof(double *));
    if (!Z || !Xp) { free(Z); snprintf(why, wn, "the dual form: no primal"); return NULL; }
    for (int k = 0; k < D->nblk; k++) {
        const int n = abs(D->bs[k]);
        if (D->bs[k] > 0) {
            const int kp = D->sdpmap[k];
            if (kp < 0 || kp >= Op->nblk || Op->bs[kp] != n || !(Z[k] = malloc(sizeof(double) * ((size_t)n * n + 1)))) { snprintf(why, wn, "the dual form: block %d does not match", k + 1); zn_free_blocks(Z, k); return NULL; }
            memcpy(Z[k], Xp[kp], sizeof(double) * (size_t)n * n);
        } else {
            if (!(Z[k] = calloc(n + 1, sizeof(double)))) { snprintf(why, wn, "the dual form: out of memory"); zn_free_blocks(Z, k); return NULL; }
            for (int l = 0; l < n; l++) {
                const int r = D->lpslot[D->lpbase[k] + l];
                if (r < 0) continue;
                const int z = r - (D->mp - D->nz - D->np);
                if (D->zblk < 0 || D->zblk >= Op->nblk || z < 0 || z >= -Op->bs[D->zblk]) { snprintf(why, wn, "the dual form: LP slot %d of block %d does not match", l + 1, k + 1); zn_free_blocks(Z, k + 1); return NULL; }
                Z[k][l] = Xp[D->zblk][z];
            }
        }
    }
    return Z;
}
/* v5: append to a fixed buffer, clamped (the lift's text and its JSON) */
static int zn_app(char *b, size_t cap, const char *fmt, ...) {   /* 0: did not fit (the text is rolled back) */
    const size_t l = strlen(b);
    if (l + 1 >= cap) return 0;
    va_list ap; va_start(ap, fmt); const int w = vsnprintf(b + l, cap - l, fmt, ap); va_end(ap);
    if (w < 0 || (size_t)w >= cap - l) { b[l] = 0; return 0; }
    return 1;
}
#define ZN_APPJ(...) do { if (!zn_app(fj, sizeof cz->frj, __VA_ARGS__)) cz->frj_trunc = 1; } while (0)
/* v4/v5: facial reduction (postsolve.c): X_o = T X~ T', T the cumulative basis of block o (n_o x n_c, full column rank,
 * not orthonormal in general: deletions select, rank-one faces add w_r T_p to T_r, faces combine columns by N; the
 * presolve maps every data matrix to T' M T, presolve.c block_rank1_reduce / block_face_reduce / block_delete_indices).
 * The reduced slack carries Z~ = T' Z T only: Z off the face is not determined by the reduced problem. The
 * PSD-preserving lift Z_o = M Z~ M', M = T (T'T)^{-1}, has T' Z_o T = Z~, Z_o >= 0 whenever Z~ >= 0, Z_o v = 0 for v
 * orthogonal to range(T), and <X_o, Z_o> = <X~, Z~> for the same point (T' M = I). It is computed as Z_o = F F',
 * F = T (G^{-1} L), G = T'T = U'U and Z~ = L L' (Cholesky factors; F is the PSD certificate); when Z~ has no Cholesky
 * factor, Z_o = T W T', W = G^{-1} Z~ G^{-1} (no clipping). An LP block's basis is a selection with scaling:
 * z_o[i] = z~_c / t_ic (z_o >= 0 for z~ >= 0, t > 0). A block the reduction removed entirely has Z_o = 0 (X_o = 0 there).
 * v5: self-checks per lifted block (timed apart): max|T' Z_o T - Z~| / max|Z~|, and the orientation of T against BRISK's
 * own postsolve of the returned X, max|T X~ T' - X_o| / max|X_o|; the basis is written to <CUSKY_ZNATIVE>.basis
 * ("block_o row_orig col_cur value", 1-based, non-identity blocks) for the independent checker. */
static double **zn_fr_lift(Run *u, char *why, size_t wn) {
    const Problem *P = &u->P; const PSOrig *O = u->O; const Postsolve *ps = P->ps;
    const int nbo = O->nblk, nbl = P->nblk;
    CuskyZnCap *cz = &u->zn;
    double **Zc = cz->Z;
    int *cur = malloc(sizeof(int) * (nbo + 1)); double **Z = zn_zero_blocks(O);
    if (!cur || !Z || !Zc) { snprintf(why, wn, "the facial-reduction lift: out of memory"); free(cur); if (Z) zn_free_blocks(Z, nbo); return NULL; }
    for (int o = 0; o < nbo; o++) cur[o] = -1;
    for (int k = 0; k < nbl; k++) { const int o = ps->cur2orig[k]; if (o < 0 || o >= nbo) { snprintf(why, wn, "the facial-reduction lift: block %d maps to no block", k + 1); free(cur); zn_free_blocks(Z, nbo); return NULL; } cur[o] = k; }
    char *lb = cz->lift, *fj = cz->frj;
    const char *zfile = getenv("CUSKY_ZNATIVE");
    char bpath[4096]; FILE *bf = NULL;
    if (zfile && *zfile) { snprintf(bpath, sizeof bpath, "%s.basis", zfile); bf = fopen(bpath, "w"); }
    cz->basis_lines = 0; cz->basis_ok = bf != NULL;
    cz->lift_res = 0; cz->orient_res = 0; cz->have_lift_res = cz->have_orient = 0;
    cz->nfr_identity = cz->nfr_factor = cz->nfr_cong = cz->nfr_sel = cz->nfr_removed = 0;
    cz->frj_trunc = 0; fj[0] = 0;
    const int xok = u->X && u->Xo && u->nXo == nbo;
    const double t0 = wtime(); double tchk = 0; int fail = 0;
    for (int o = 0; o < nbo && !fail; o++) {
        const int bs = O->bs[o], no = abs(bs), k = cur[o];
        const PSBasis *T = &ps->basis[o];
        if (k < 0) {
            zn_app(lb, sizeof cz->lift, "%sblock %d: removed by the reduction (Z = 0)", *lb ? "; " : "", o + 1);
            ZN_APPJ("%s{\"block\": %d, \"type\": \"%s\", \"n_orig\": %d, \"n_cur\": 0, \"cur_block\": 0, \"method\": \"removed (Z_o = 0; X_o = 0)\"}", *fj ? ", " : "", o + 1, bs < 0 ? "lp" : "sdp", no);
            cz->nfr_removed++; continue;
        }
        const int nc = P->blk[k].n;
        if ((bs < 0) != (P->blk[k].type == BLK_LP)) { snprintf(why, wn, "the facial-reduction lift: block %d changed type", o + 1); fail = 1; break; }
        if (T->identity) {
            if (nc != no) { snprintf(why, wn, "the facial-reduction lift: block %d has order %d, its basis is the identity of %d", o + 1, nc, no); fail = 1; break; }
            memcpy(Z[o], Zc[k], sizeof(double) * (bs < 0 ? (size_t)no : (size_t)no * no)); cz->nfr_identity++; continue;
        }
        if (T->n_orig != no || T->n_cur != nc) { snprintf(why, wn, "the facial-reduction lift: block %d: basis %d x %d against orders %d, %d", o + 1, T->n_orig, T->n_cur, no, nc); fail = 1; break; }
        if (bf) for (int c = 0; c < nc; c++) for (int e = 0; e < T->nz[c]; e++) { if (fprintf(bf, "%d %d %d %.17g\n", o + 1, T->idx[c][e] + 1, c + 1, T->val[c][e]) < 0) cz->basis_ok = 0; cz->basis_lines++; }
        if (bs < 0) {
            char *used = calloc(no + 1, 1);
            for (int c = 0; c < nc && !fail; c++) {
                if (!used || T->nz[c] != 1 || !(T->val[c][0] > 0) || used[T->idx[c][0]]) { snprintf(why, wn, "the facial-reduction lift: LP block %d's basis is not a positive selection (not mapped)", o + 1); fail = 1; break; }
                used[T->idx[c][0]] = 1; Z[o][T->idx[c][0]] = Zc[k][c] / T->val[c][0];
            }
            free(used);
            if (!fail) {
                zn_app(lb, sizeof cz->lift, "%sblock %d (LP): %d -> %d, selection", *lb ? "; " : "", o + 1, nc, no);
                ZN_APPJ("%s{\"block\": %d, \"type\": \"lp\", \"n_orig\": %d, \"n_cur\": %d, \"cur_block\": %d, \"method\": \"selection (z_o[i] = z~_c / t_ic, 0 elsewhere)\"}", *fj ? ", " : "", o + 1, no, nc, k + 1);
                cz->nfr_sel++;
            }
            continue;
        }
        double *Td = calloc((size_t)no * nc + 1, sizeof(double)), *G = malloc(sizeof(double) * ((size_t)nc * nc + 1)), *L = malloc(sizeof(double) * ((size_t)nc * nc + 1));
        double *F = malloc(sizeof(double) * ((size_t)no * nc + 1));
        if (!Td || !G || !L || !F) { free(Td); free(G); free(L); free(F); snprintf(why, wn, "the facial-reduction lift: out of memory (block %d, %d x %d)", o + 1, no, nc); fail = 1; break; }
        for (int c = 0; c < nc; c++) for (int e = 0; e < T->nz[c]; e++) Td[T->idx[c][e] + (size_t)c * no] = T->val[c][e];
        const double one = 1.0, zero = 0.0; int info = 0;
        BL(dsyrk_)("U", "T", &nc, &no, &one, Td, &no, &zero, G, &nc);              /* G = T'T (upper) */
        double dev = 0; for (int j = 0; j < nc; j++) for (int i = 0; i <= j; i++) { const double v = fabs(G[i + (size_t)j * nc] - (i == j ? 1.0 : 0.0)); if (v > dev) dev = v; }
        BL(dpotrf_)("U", &nc, G, &nc, &info);
        if (info) { snprintf(why, wn, "the facial-reduction lift: block %d's basis is not of full column rank (Cholesky of T'T failed at %d)", o + 1, info); free(Td); free(G); free(L); free(F); fail = 1; break; }
        memcpy(L, Zc[k], sizeof(double) * (size_t)nc * nc);
        int infz = 0; BL(dpotrf_)("L", &nc, L, &nc, &infz);
        const char *how, *hj;
        if (!infz) {
            for (int j = 1; j < nc; j++) for (int i = 0; i < j; i++) L[i + (size_t)j * nc] = 0.0;      /* (the strict upper triangle) */
            BL(dpotrs_)("U", &nc, &nc, G, &nc, L, &nc, &info);                     /* L <- G^{-1} L */
            BL(dgemm_)("N", "N", &no, &nc, &nc, &one, Td, &no, L, &nc, &zero, F, &no);   /* F = T G^{-1} L */
            BL(dsyrk_)("L", "N", &no, &nc, &one, F, &no, &zero, Z[o], &no);          /* Z_o = F F' (lower) */
            for (int j = 0; j < no; j++) for (int i = 0; i < j; i++) Z[o][i + (size_t)j * no] = Z[o][j + (size_t)i * no];
            how = "factor (Z~ = L L', Z_o = F F', F = T (T'T)^{-1} L)"; hj = "factor"; cz->nfr_factor++;
        } else {
            memcpy(L, Zc[k], sizeof(double) * (size_t)nc * nc);
            BL(dpotrs_)("U", &nc, &nc, G, &nc, L, &nc, &info);                     /* L <- G^{-1} Z~ */
            for (int j = 0; j < nc; j++) for (int i = 0; i < j; i++) { const double t = L[i + (size_t)j * nc]; L[i + (size_t)j * nc] = L[j + (size_t)i * nc]; L[j + (size_t)i * nc] = t; }
            BL(dpotrs_)("U", &nc, &nc, G, &nc, L, &nc, &info);                     /* L <- G^{-1} Z~ G^{-1} */
            BL(dgemm_)("N", "N", &no, &nc, &nc, &one, Td, &no, L, &nc, &zero, F, &no);   /* F = T W */
            BL(dgemm_)("N", "T", &no, &no, &nc, &one, F, &no, Td, &no, &zero, Z[o], &no);   /* Z_o = T W T' */
            for (int j = 0; j < no; j++) for (int i = 0; i < j; i++) { const double v = 0.5 * (Z[o][i + (size_t)j * no] + Z[o][j + (size_t)i * no]); Z[o][i + (size_t)j * no] = Z[o][j + (size_t)i * no] = v; }
            how = "congruence (Z~ has no Cholesky factor: Z_o = T (T'T)^{-1} Z~ (T'T)^{-1} T', no clipping)"; hj = "congruence"; cz->nfr_cong++;
        }
        /* v5 self-checks: T' Z_o T against Z~ (F = Z_o T, L = T' F); BRISK's postsolve of the returned X against T X~ T' */
        const double tc0 = wtime();
        BL(dgemm_)("N", "N", &no, &nc, &no, &one, Z[o], &no, Td, &no, &zero, F, &no);
        BL(dgemm_)("T", "N", &nc, &nc, &no, &one, Td, &no, F, &no, &zero, L, &nc);
        double rmax = 0, zmax = 0;
        for (size_t q = 0; q < (size_t)nc * nc; q++) { const double d = fabs(L[q] - Zc[k][q]); if (d > rmax) rmax = d; if (fabs(Zc[k][q]) > zmax) zmax = fabs(Zc[k][q]); }
        const double ires = zmax > 0 ? rmax / zmax : rmax;
        if (ires > cz->lift_res) cz->lift_res = ires;
        cz->have_lift_res = 1;
        double ores = -1;
        if (xok && u->Xo[o] && u->X[k]) {
            double *Xm = malloc(sizeof(double) * ((size_t)no * no + 1));
            if (Xm) {
                BL(dgemm_)("N", "N", &no, &nc, &nc, &one, Td, &no, u->X[k], &nc, &zero, F, &no);   /* F = T X~ */
                BL(dgemm_)("N", "T", &no, &no, &nc, &one, F, &no, Td, &no, &zero, Xm, &no);       /* T X~ T' */
                double dm = 0, xm = 0;
                for (size_t q = 0; q < (size_t)no * no; q++) { const double d = fabs(Xm[q] - u->Xo[o][q]); if (d > dm) dm = d; if (fabs(u->Xo[o][q]) > xm) xm = fabs(u->Xo[o][q]); }
                ores = xm > 0 ? dm / xm : dm;
                if (ores > cz->orient_res) cz->orient_res = ores;
                cz->have_orient = 1;
                free(Xm);
            }
        }
        tchk += wtime() - tc0;
        zn_app(lb, sizeof cz->lift, "%sblock %d: %d -> %d, %s, max|T'T - I| %.1e", *lb ? "; " : "", o + 1, nc, no, how, dev);
        char ob[48]; if (ores >= 0) snprintf(ob, sizeof ob, "%.3e", ores); else snprintf(ob, sizeof ob, "null");
        ZN_APPJ("%s{\"block\": %d, \"type\": \"sdp\", \"n_orig\": %d, \"n_cur\": %d, \"cur_block\": %d, \"method\": \"%s\", \"max_abs_TtT_minus_I\": %.3e, \"lift_identity_residual\": %.3e, \"orientation_residual\": %s}",
               *fj ? ", " : "", o + 1, no, nc, k + 1, hj, dev, ires, ob);
        free(Td); free(G); free(L); free(F);
    }
    if (bf && fclose(bf) != 0) cz->basis_ok = 0;
    free(cur);
    cz->t_lcheck = tchk;
    cz->t_lift = wtime() - t0 - tchk;
    if (fail) { zn_free_blocks(Z, nbo); return NULL; }
    return Z;
}
/* v4: the free-variable elimination outside the dual form (freeelim.c, free_elim_post): the SDP blocks are the file's, the
 * LP blocks are compacted (file slot lpoff[k] + l -> reduced slot lpmap or -1): z back to the file's layout, z = 0 on the
 * dropped slots (an eliminated free variable has no slack: its dual equation is in the residual) */
static double **zn_fe(const PSFreeElim *F, double **Zr, const PSOrig *Or, const PSOrig *Of, char *why, size_t wn) {
    if (Or->nblk != Of->nblk || F->nblk != Of->nblk) { snprintf(why, wn, "the free elimination: %d blocks reduced, %d in the file", Or->nblk, Of->nblk); return NULL; }
    double **Z = zn_zero_blocks(Of);
    if (!Z) { snprintf(why, wn, "the free elimination: out of memory"); return NULL; }
    for (int k = 0; k < Of->nblk; k++) {
        const int n = abs(Of->bs[k]), nr = abs(Or->bs[k]);
        if (Of->bs[k] > 0) {
            if (Or->bs[k] != Of->bs[k]) { snprintf(why, wn, "the free elimination: SDP block %d changed order", k + 1); zn_free_blocks(Z, Of->nblk); return NULL; }
            memcpy(Z[k], Zr[k], sizeof(double) * (size_t)n * n); continue;
        }
        if (F->lpmap && F->lpoff[k + 1] - F->lpoff[k] == n) {
            for (int l = 0; l < n; l++) { const int c = F->lpmap[F->lpoff[k] + l]; if (c >= 0 && c < nr) Z[k][l] = Zr[k][c]; }
        } else {
            if (nr != n) { snprintf(why, wn, "the free elimination: LP block %d has %d slots, the file %d", k + 1, nr, n); zn_free_blocks(Z, Of->nblk); return NULL; }
            memcpy(Z[k], Zr[k], sizeof(double) * n);
        }
    }
    return Z;
}
/* v5: the dual form when the returned X' is a polish of the captured point: the original Z is the solved primal of the
 * captured point itself (Xcap, the interior-point method's own X'), mapped as BRISK maps X up to the dual stage: the
 * postsolve (X_o = T X~ T' on a reduced block, the LP selections, 0 on a removed block; the identity otherwise), the
 * trace-bound slack's block dropped, the free elimination's LP layout (the SDP blocks unchanged; the dual form's
 * eliminated free pairs are not read by zn_dual). Returns the blocks on *Oout (the problem at the dual stage). */
static double **zn_xcap_to_dual_stage(Run *u, const PSOrig **Oout, char *why, size_t wn) {
    const Problem *P = &u->P; const PSOrig *O = u->O; const Postsolve *ps = P->ps; CuskyZnCap *cz = &u->zn;
    if (!cz->Xcap || cz->nred != P->nblk) { snprintf(why, wn, "the dual form: the captured point's X' was not kept (the returned X' is polished)"); return NULL; }
    if (ps && (ps->mom || (ps->chordal && ps->nch > 0))) { snprintf(why, wn, "the dual form with a chordal conversion: not mapped"); return NULL; }
    const int nbo = O->nblk;
    double **X = zn_zero_blocks(O); int *cur = malloc(sizeof(int) * (nbo + 1));
    if (!X || !cur) { snprintf(why, wn, "the dual form: out of memory"); free(cur); if (X) zn_free_blocks(X, nbo); return NULL; }
    for (int o = 0; o < nbo; o++) cur[o] = -1;
    for (int k = 0; k < P->nblk; k++) {
        const int o = ps && ps->cur2orig ? ps->cur2orig[k] : k;
        if (o < 0 || o >= nbo) { snprintf(why, wn, "the dual form: block %d maps to no block", k + 1); free(cur); zn_free_blocks(X, nbo); return NULL; }
        cur[o] = k;
    }
    int fail = 0;
    for (int o = 0; o < nbo && !fail; o++) {
        const int bs = O->bs[o], no = abs(bs), k = cur[o];
        if (k < 0) continue;                                     /* (removed: X = 0) */
        const PSBasis *T = ps && ps->basis ? &ps->basis[o] : NULL;
        const int nc = P->blk[k].n; const double *Xk = cz->Xcap[k];
        if ((bs < 0) != (P->blk[k].type == BLK_LP) || !Xk) { snprintf(why, wn, "the dual form: block %d changed type", o + 1); fail = 1; break; }
        if (!T || T->identity) {
            if (nc != no) { snprintf(why, wn, "the dual form: block %d has order %d, the problem before the postsolve %d", o + 1, nc, no); fail = 1; break; }
            memcpy(X[o], Xk, sizeof(double) * (bs < 0 ? (size_t)no : (size_t)no * no)); continue;
        }
        if (T->n_orig != no || T->n_cur != nc) { snprintf(why, wn, "the dual form: block %d: basis %d x %d against orders %d, %d", o + 1, T->n_orig, T->n_cur, no, nc); fail = 1; break; }
        if (bs < 0) { for (int c = 0; c < nc; c++) for (int e = 0; e < T->nz[c]; e++) X[o][T->idx[c][e]] += T->val[c][e] * Xk[c]; continue; }
        double *Td = calloc((size_t)no * nc + 1, sizeof(double)), *F = malloc(sizeof(double) * ((size_t)no * nc + 1));
        if (!Td || !F) { free(Td); free(F); snprintf(why, wn, "the dual form: out of memory (block %d)", o + 1); fail = 1; break; }
        for (int c = 0; c < nc; c++) for (int e = 0; e < T->nz[c]; e++) Td[T->idx[c][e] + (size_t)c * no] = T->val[c][e];
        const double one = 1.0, zero = 0.0;
        BL(dgemm_)("N", "N", &no, &nc, &nc, &one, Td, &no, Xk, &nc, &zero, F, &no);      /* F = T X~ */
        BL(dgemm_)("N", "T", &no, &no, &nc, &one, F, &no, Td, &no, &zero, X[o], &no);    /* X_o = T X~ T' */
        for (int j = 0; j < no; j++) for (int i = 0; i < j; i++) { const double v = 0.5 * (X[o][i + (size_t)j * no] + X[o][j + (size_t)i * no]); X[o][i + (size_t)j * no] = X[o][j + (size_t)i * no] = v; }
        free(Td); free(F);
    }
    free(cur);
    if (fail) { zn_free_blocks(X, nbo); return NULL; }
    int nb = nbo; const PSOrig *Oc = O;
    if (u->Otb) { free(X[nbo - 1]); X[nbo - 1] = NULL; nb = nbo - 1; Oc = u->Otb; }
    if (u->fe) {
        double **Xf = zn_fe(u->fe, X, Oc, u->Ofile, why, wn);
        zn_free_blocks(X, nb);
        if (!Xf) return NULL;
        X = Xf; Oc = u->Ofile;
    }
    *Oout = Oc;
    return X;
}
/* P -> O: the identity when the presolve recorded no change of blocks (no facial reduction, no chordal conversion, the
 * same blocks); facial reduction leaves Z off the face undetermined; the chordal forms are not mapped in this version */
static double **zn_p2o(Run *u, int *nbo) {
    const Problem *P = &u->P; const PSOrig *O = u->O; const Postsolve *ps = P->ps;
    char why[300]; why[0] = 0;
    if (u->dual) {   /* v4: the dual form: the original Z is the solved primal X', taken at the dual stage after BRISK's own
                      * maps of X (which include facial reduction's X = T X~ T'): nothing of the capture is used here */
        zn_note_map(&u->zn, "postsolve stage: not used (dual form: the original Z is built from the solved primal at the dual stage, after BRISK's maps of X, facial reduction's X = T X~ T' included)");
        return NULL;
    }
    int fr = 0;
    if (ps) for (int k = 0; k < ps->nblk_orig; k++) if (ps->basis && !ps->basis[k].identity) fr = 1;
    if (ps && ps->cur2orig && !(ps->mom || (ps->chordal && ps->nch > 0))) for (int k = 0; k < P->nblk; k++) if (ps->cur2orig[k] != k) fr = 1;
    if (!fr && ps && !(ps->mom || (ps->chordal && ps->nch > 0)) && P->nblk != O->nblk) fr = 1;
    if (fr && ps && (ps->mom || (ps->chordal && ps->nch > 0))) snprintf(why, sizeof why, "facial reduction together with a chordal conversion: not mapped");
    else if (fr) {   /* v4: the PSD-preserving lift of the reduced native slack */
        double **Z = zn_fr_lift(u, why, sizeof why);
        if (Z) { *nbo = O->nblk; zn_free_blocks(u->zn.Z, u->zn.nb); u->zn.Z = NULL; u->zn.nb = 0;
                 zn_note_map(&u->zn, "facial reduction: PSD-preserving lift Z_o = M Z~ M', M = T (T'T)^{-1} (T the cumulative basis, X_o = T X~ T'; T' Z_o T = Z~, <X_o, Z_o> = <X~, Z~>), LP z_o = T (T'T)^{-1} z~, a removed block 0");
                 return Z; }
    }
    if (!why[0] && ps && ps->mom) {
        /* the moment form: the solved problem's primal holds the original Z (and y); BRISK's polishes act on it */
        if (!u->zn.x_native) snprintf(why, sizeof why, "the moment-form chordal conversion: the original Z is the solved problem's primal, which BRISK returned polished (not the iterate's)");
        else {
            double **Z = zn_moment(u, why, sizeof why);
            if (Z) { *nbo = O->nblk; zn_free_blocks(u->zn.Z, u->zn.nb); u->zn.Z = NULL; u->zn.nb = 0;
                     zn_note_map(&u->zn, "moment-form chordal conversion: the original Z from the solved problem's primal X of the same point (the decomposed blocks sum_t P_t' X_t P_t, the small blocks X, the LP slacks; eliminated multipliers |a| ysc x_s)"); return Z; }
        }
    }
    else if (!why[0] && ps && ps->chordal && ps->nch > 0) snprintf(why, sizeof why, "the chordal conversion (overlap form): its map of the native Z is not implemented");
    else if (!why[0] && ps && ps->cur2orig) for (int k = 0; k < P->nblk && !why[0]; k++) if (ps->cur2orig[k] != k) snprintf(why, sizeof why, "facial reduction or the presolve moved or removed blocks (block %d is block %d of the problem before it)", k + 1, ps->cur2orig[k] + 1);
    if (!why[0] && P->nblk != O->nblk) snprintf(why, sizeof why, "the solved problem has %d blocks, the problem before the postsolve %d", P->nblk, O->nblk);
    for (int k = 0; k < P->nblk && !why[0]; k++) {
        const int lp = O->bs[k] < 0, n = abs(O->bs[k]);
        if (n != P->blk[k].n || lp != (P->blk[k].type == BLK_LP)) snprintf(why, sizeof why, "block %d differs between the solved problem and the problem before the postsolve", k + 1);
    }
    if (why[0]) { zn_cap_unavail(&u->zn, why); return NULL; }
    double **Z = u->zn.Z; u->zn.Z = NULL; *nbo = u->zn.nb; u->zn.nb = 0;     /* (ownership moves along the stages) */
    zn_note_map(&u->zn, "postsolve stage: identity (no facial reduction, no chordal conversion)");
    return Z;
}
/* the symmetry reduction (symred.c): BRISK's reduced data are bscale_k sum_i W_ri' A_k W_ri (one representative of each
 * set of bscale_k exchanged blocks; W_ri the d_r copies of irreducible r), so an invariant Z has the reduced blocks
 * Z_r = d_r bscale_k W_ri' Z_k W_ri and Z_k = sum_r sum_i W_ri (Z_r / (d_r bscale_k)) W_ri': sym_unmap's map of X on the
 * rescaled blocks. An LP orbit's reduced cost is the sum over its members, so its reduced slack is |orbit| z_i. Without
 * the adapted basis the blocks are the file's and Z is unchanged (then the group average, as for X). */
static double **zn_sym(const PSSym *S, double **Zr, const PSOrig *Or, const PSOrig *Os) {
    double **Zs = zn_copy_blocks(Zr, Or), **Zo = zn_zero_blocks(Os);
    double *yz = calloc((size_t)S->m + S->mr + Or->m + 3, sizeof(double)), *yd = calloc((size_t)S->m + S->mr + Or->m + 3, sizeof(double));
    int ok = Zs && Zo && yz && yd;
    if (ok && S->bd) {
        int *bsc = calloc(S->nblk + 1, sizeof(int));
        if (!bsc) ok = 0;
        else {
            for (int b = 0; b < S->nblk; b++) bsc[S->brep ? S->brep[b] : b]++;
            for (int r = 0; r < S->nsb; r++) {
                const SymBlk *B = &S->sb[r];
                if (B->t < 0) continue;
                const double w = 1.0 / ((double)B->d * (bsc[B->k] > 0 ? bsc[B->k] : 1));
                if (B->lp) Zs[S->lpblk][B->p] *= w;
                else { const size_t len = (size_t)B->n * B->n; for (size_t i = 0; i < len; i++) Zs[B->rblk][i] *= w; }
            }
            free(bsc);
        }
        if (ok && S->lpos) {
            double **cnt = calloc(Or->nblk + 1, sizeof(double *));
            if (!cnt) ok = 0;
            for (int r = 0; ok && r < S->nsb; r++) {
                const SymBlk *B = &S->sb[r];
                if (B->t >= 0) continue;
                const int k = B->k, nk = abs(Os->bs[k]), rb = B->rblk;
                if (!cnt[rb] && !(cnt[rb] = calloc(abs(Or->bs[rb]) + 1, sizeof(double)))) { ok = 0; break; }
                for (int i = 0; i < nk; i++) cnt[rb][S->lpos[S->off[k] + i]] += 1.0;
            }
            if (cnt) for (int rb = 0; rb < Or->nblk; rb++) if (cnt[rb]) {
                if (ok) for (int i = 0; i < abs(Or->bs[rb]); i++) if (cnt[rb][i] > 0) Zs[rb][i] /= cnt[rb][i];
                free(cnt[rb]);
            }
            free(cnt);
        }
    }
    if (ok) sym_unmap(S, Zs, yz, Zo, yd, Os->bs);
    if (Zs) zn_free_blocks(Zs, Or->nblk);
    free(yz); free(yd);
    if (!ok) { if (Zo) zn_free_blocks(Zo, Os->nblk); return NULL; }
    return Zo;
}
/* the sign-symmetry reduction: the class blocks are principal submatrices of the file's blocks (data unweighted), and an
 * invariant Z is zero between classes: Z = the embedding of the class blocks, sign_unmap's map of X */
static double **zn_sign(const PSSign *S, double **Zr, const PSOrig *Os) {
    double **Zo = zn_zero_blocks(Os);
    double *yz = calloc((size_t)S->m + S->mk + 3, sizeof(double)), *yd = calloc((size_t)S->m + S->mk + 3, sizeof(double));
    if (!Zo || !yz || !yd) { if (Zo) zn_free_blocks(Zo, Os->nblk); free(yz); free(yd); return NULL; }
    sign_unmap(S, Zr, yz, Zo, yd);
    free(yz); free(yd);
    return Zo;
}
/* v6: the stage maps of map_back applied to the native Z alone, for a point whose X and y BRISK mapped already (the
 * solve's second point, alt_judge): the postsolve stage (facial reduction's lift), the trace-bound row (w = u->tbw), the
 * free elimination, the dual form (from the captured X'), the symmetry and sign-symmetry reductions; the *-algebra and
 * the scaled coordinates are not mapped (unavailable), as in map_back */
static void zn_map_chain(Run *u) {
    int nb = 0; char why[300]; why[0] = 0;
    double **Z = zn_p2o(u, &nb);
    if (!u->zn.avail) { zn_free_blocks(Z, nb); return; }
    const PSOrig *O = u->O;
    if (Z && u->Otb && !u->dual) {
        u->zn.tbw = u->tbw; u->zn.have_tbw = 1;
        free(Z[O->nblk - 1]); Z[O->nblk - 1] = NULL; nb = O->nblk - 1;
        zn_note_map(&u->zn, "trace-bound row: Z~ kept on the blocks (PSD; the row's multiplier w enters the dual residual as w I on the semidefinite blocks), the slack's block dropped");
    }
    if (u->Otb) O = u->Otb;
    if (Z && u->fe && !u->dual) {
        double **zf = zn_fe(u->fe, Z, O, u->Ofile, why, sizeof why);
        zn_free_blocks(Z, nb); Z = zf; nb = u->Ofile->nblk;
        if (!Z) { zn_cap_unavail(&u->zn, why); return; }
        zn_note_map(&u->zn, "free elimination: the SDP blocks unchanged, LP slots back to the file's layout, z = 0 on the eliminated pairs");
    }
    if (u->fe) O = u->Ofile;
    if (u->dual) {
        zn_free_blocks(Z, nb); Z = NULL;
        const PSOrig *Oc = NULL; double **Xc = zn_xcap_to_dual_stage(u, &Oc, why, sizeof why);
        if (Xc) { Z = zn_dual(u->dual, Xc, Oc, why, sizeof why); zn_free_blocks(Xc, Oc->nblk); }
        if (!Z) { zn_cap_unavail(&u->zn, why); return; }
        nb = u->dual->nblk; O = u->Odual;
        zn_note_map(&u->zn, "dual form: the original Z = the solved problem's primal X' of the captured point, mapped as BRISK maps X (the postsolve's T X~ T', the trace-bound slack dropped, the free elimination's LP layout), then Z_k = X'_sdpmap(k), LP slots from the nonnegative block, free pairs 0");
    }
    if (u->alg) { zn_free_blocks(Z, nb); zn_cap_unavail(&u->zn, "the *-algebra block diagonalisation: its map of the native Z is not implemented"); return; }
    if (u->sym) {
        double **zs = zn_sym(u->sym, Z, O, u->Osym);
        zn_free_blocks(Z, nb); Z = zs; nb = u->Osym->nblk; O = u->Osym;
        if (!Z) { zn_cap_unavail(&u->zn, "the symmetry reduction: out of memory for the native Z"); return; }
        zn_note_map(&u->zn, "symmetry reduction: Z_k = sum_r sum_i W_ri (Z_r / (d_r bscale_k)) W_ri' (the adapted basis and the exchanged blocks; sym_unmap's map of X on the rescaled blocks), an LP orbit z / |orbit|, the group average");
    }
    if (u->sign) {
        double **zs = zn_sign(u->sign, Z, u->Osign);
        zn_free_blocks(Z, nb); Z = zs; nb = u->Osign->nblk; O = u->Osign;
        if (!Z) { zn_cap_unavail(&u->zn, "the sign-symmetry reduction: out of memory for the native Z"); return; }
        zn_note_map(&u->zn, "sign-symmetry reduction: the class blocks embedded, zero between classes (sign_unmap's map of X)");
    }
    if (u->aff || u->maff) { zn_free_blocks(Z, nb); zn_cap_unavail(&u->zn, "the scaled coordinates (blkscale / moment ellipsoid): its map of the native Z is not implemented"); return; }
    if (!Z) { zn_cap_unavail(&u->zn, "the native Z could not be mapped (no stage produced it)"); return; }
    zn_note_map(&u->zn, "(the solve's second point, returned by alt_judge: its own capture, mapped by zn_map_chain)");
    if (u->zn.Zo) zn_free_blocks(u->zn.Zo, u->zn.nZo);
    u->zn.Zo = Z; u->zn.nZo = nb;
}
static void zn_json_str(FILE *f, const char *s) {
    fputc('"', f);
    for (; s && *s; s++) { const unsigned char ch = (unsigned char)*s; if (ch == '"' || ch == '\\') fprintf(f, "\\%c", ch); else if (ch < 32) fprintf(f, "\\u%04x", ch); else fputc(ch, f); }
    fputc('"', f);
}
/* CUSKY_ZNATIVE=<file>: the native Z on the problem as read (the -x format, nonzeros of the upper triangle) and
 * <file>.meta.json; without a native Z only the metadata is written */
/* v4: matrices on the solved problem P (block sizes and types from the capture), the -x format; the line count */
static int zn_write_red(const char *path, const CuskyZnCap *c, double **M, long *lines) {
    FILE *f = fopen(path, "w"); *lines = 0;
    if (!f) return 0;
    for (int k = 0; k < c->nred; k++) {
        const int n = c->redn[k]; const double *A = M[k];
        if (!A) continue;
        if (c->redt[k] != 0) { for (int i = 0; i < n; i++) if (A[i] != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, i + 1, A[i]); (*lines)++; } }
        else for (int j = 0; j < n; j++) for (int i = 0; i <= j; i++) { const double v = A[i + (size_t)j * n]; if (v != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, j + 1, v); (*lines)++; } }
    }
    const int bad = ferror(f);
    return fclose(f) == 0 && !bad;
}
static void zn_output(const char *zf, const PSOrig *O, Run *u, const char *status_text) {
    CuskyZnCap *c = &u->zn;
    char why[700]; why[0] = 0;
    if (!c->have) snprintf(why, sizeof why, "no capture: the returned point did not come from the interior-point method's output");
    else if (!c->avail) snprintf(why, sizeof why, "%s", c->why);
    else if (!c->Zo || c->nZo != O->nblk) snprintf(why, sizeof why, "the native Z could not be mapped to the problem as read (%d blocks against %d)", c->nZo, O->nblk);
    long lines = 0;
    if (!why[0]) {
        FILE *f = fopen(zf, "w");
        if (!f) snprintf(why, sizeof why, "the file %s could not be opened", zf);
        else {
            for (int k = 0; k < O->nblk; k++) {
                const int n = abs(O->bs[k]); const double *M = c->Zo[k];
                if (O->bs[k] < 0) { for (int i = 0; i < n; i++) if (M[i] != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, i + 1, M[i]); lines++; } }
                else for (int j = 0; j < n; j++) for (int i = 0; i <= j; i++) { const double v = M[i + (size_t)j * n]; if (v != 0) { fprintf(f, "%d %d %d %.17g\n", k + 1, i + 1, j + 1, v); lines++; } }
            }
            const int bad = ferror(f); if (fclose(f) != 0 || bad) snprintf(why, sizeof why, "writing %s failed (disk full?)", zf);
        }
    }
    /* v4: the native Z on the solved problem and the captured point's X there (Z_native_reduced, X_captured_reduced) */
    char rz[4096], rx[4096]; long rzl = 0, rxl = 0; int rok = 0;
    snprintf(rz, sizeof rz, "%s.reduced", zf); snprintf(rx, sizeof rx, "%s.xcap.reduced", zf);
    if (c->have && c->Zred && c->Xcap && c->redn) rok = zn_write_red(rz, c, c->Zred, &rzl) && zn_write_red(rx, c, c->Xcap, &rxl);
    const int lifted = strstr(c->maps, "PSD-preserving lift") != NULL;
    char mf[4096]; snprintf(mf, sizeof mf, "%s.meta.json", zf);
    FILE *m = fopen(mf, "w");
    if (!m) { fprintf(stderr, "cuSKY native Z: cannot write %s\n", mf); return; }
    fprintf(m, "{\n \"format\": \"cusky-native-z/3\",\n \"native_z_available\": %s,\n", why[0] ? "false" : "true");
    fprintf(m, " \"z_kind\": \"%s\",\n", why[0] ? "none" : lifted ? "psd_lifted (derived from the IPM's reduced Z; not uniquely determined off the face)" : "native (the IPM's Z, mapped by exact maps)");
    fprintf(m, " \"reason\": "); zn_json_str(m, why[0] ? why : ""); fprintf(m, ",\n");
    fprintf(m, " \"file\": "); zn_json_str(m, zf); fprintf(m, ",\n \"file_lines\": %ld,\n", why[0] ? 0L : lines);
    fprintf(m, " \"source\": {\"point\": "); zn_json_str(m, c->src); fprintf(m, ", \"iteration\": %d, \"x\": ", c->it); zn_json_str(m, c->xsrc);
    fprintf(m, ", \"y\": \"the point's own y (bitwise the stored point's)\", \"z\": \"the point's own Z, times the internal scale cs, symmetrized, mapped as listed\"},\n");
    fprintf(m, " \"maps\": "); zn_json_str(m, c->maps); fprintf(m, ",\n \"status\": "); zn_json_str(m, status_text ? status_text : "");
    fprintf(m, ",\n \"x_native\": %s, \"x_polished\": %s, \"x_z_same_iterate\": %s", c->x_native ? "true" : "false", c->xpol ? "true" : "false", c->xpol ? "false" : "true");
    fprintf(m, ",\n \"complementarity\": {\"captured_point_reduced\": %.17g, \"returned_x_reduced\": %.17g, \"note\": \"<X, Z> on the solved problem P: the captured point's own X, and the returned X; the lift and the exact maps keep <X, Z>\"}", c->comp_cap, c->comp_ret);
    fprintf(m, ",\n \"lift\": "); zn_json_str(m, c->lift); fprintf(m, ", \"t_lift_s\": %.6f", c->t_lift);
    /* v5: the lift's self-checks, per block, the basis file, the corrections and the limitations */
    if (lifted) {
        fprintf(m, ",\n \"t_lift_check_s\": %.6f", c->t_lcheck);
        if (c->have_lift_res) fprintf(m, ", \"lift_identity_residual\": %.3e", c->lift_res); else fprintf(m, ", \"lift_identity_residual\": null");
        if (c->have_orient) fprintf(m, ", \"orientation_residual\": %.3e", c->orient_res); else fprintf(m, ", \"orientation_residual\": null");
        fprintf(m, ",\n \"lift_counts\": {\"identity\": %d, \"factor\": %d, \"congruence\": %d, \"lp_selection\": %d, \"removed\": %d}", c->nfr_identity, c->nfr_factor, c->nfr_cong, c->nfr_sel, c->nfr_removed);
        fprintf(m, ",\n \"lift_blocks\": [%s], \"lift_blocks_truncated\": %s", c->frj, c->frj_trunc ? "true" : "false");
        char bp[4096]; snprintf(bp, sizeof bp, "%s.basis", zf);
        fprintf(m, ",\n \"basis\": {\"written\": %s, \"file\": ", c->basis_ok ? "true" : "false"); zn_json_str(m, bp);
        fprintf(m, ", \"lines\": %ld, \"format\": \"block_o row_orig col_cur value (1-based; the non-identity blocks of the postsolve's problem; X_o = T X~ T')\"}", c->basis_lines);
    }
    fprintf(m, ",\n \"postsolve_problem_is_file\": %s", (u->Otb || u->fe || u->dual || u->alg || u->sym || u->sign || u->aff || u->maff) ? "false" : "true");
    fprintf(m, ",\n \"corrections\": \"none: no eigenvalue clipping, no regularization, no shift (Z~ symmetrized as (Z~ + Z~')/2 and scaled by cs, as BRISK writes X)\"");
    if (lifted) fprintf(m, ",\n \"limitations\": \"facial reduction: the reduced problem determines Z only through T' Z T; the lift is the canonical PSD extension (zero on the orthogonal complement of range(T)); C - A*(y) - Z need not vanish off the face (the duals of the removed constraints are BRISK's rebuilt ones)\"");
    if (c->have_tbw) fprintf(m, ",\n \"trace_bound_multiplier\": %.17g", c->tbw);
    fprintf(m, ",\n \"reduced\": {\"available\": %s, \"z_file\": ", rok ? "true" : "false"); zn_json_str(m, rz);
    fprintf(m, ", \"z_lines\": %ld, \"x_file\": ", rzl); zn_json_str(m, rx); fprintf(m, ", \"x_lines\": %ld, \"blocks\": [", rxl);
    for (int k = 0; k < c->nred && c->redn; k++) fprintf(m, "%s{\"block\": %d, \"n\": %d, \"type\": \"%s\"}", k ? ", " : "", k + 1, c->redn[k], c->redt[k] == 0 ? "sdp" : c->redt[k] == 1 ? "lp" : "other");
    fprintf(m, "]}");
    fprintf(m, ",\n \"blocks\": [");
    for (int k = 0; k < O->nblk; k++) fprintf(m, "%s{\"block\": %d, \"n\": %d, \"type\": \"%s\", \"native\": %s}", k ? ", " : "", k + 1, abs(O->bs[k]), O->bs[k] < 0 ? "lp" : "sdp", why[0] ? "false" : "true");
    fprintf(m, "]\n}\n");
    if (fclose(m) != 0) fprintf(stderr, "cuSKY native Z: writing %s failed\n", mf);
    printf("cuSKY native Z: %s%s%s\n", why[0] ? "unavailable: " : "written to ", why[0] ? why : zf, why[0] ? "" : (c->xpol ? " (X polished from that point)" : ""));
}
'''
    s = once(s, "main.c", "static PSOrig *map_back(Run *u, const Params *par, double ***pXo, double **pyo, int *pnXo, int main_res, const int *xc) {\n", helpers, "before")
    # run_finish returns before map_back when no stage applies: the postsolve stage of the native Z then here
    s = once(s, "main.c", "    if (!u->Otb && !u->fe && !u->dual && !u->alg && !u->sym && !u->sign && !u->aff && !u->maff) return;\n", r'''    if (!u->Otb && !u->fe && !u->dual && !u->alg && !u->sym && !u->sign && !u->aff && !u->maff && u->zn.have && u->zn.avail) {
        int zn_nb_ = 0; double **zn_Z_ = zn_p2o(u, &zn_nb_);   /* cuSKY native Z: no map_back stage, only the postsolve's */
        if (zn_Z_) { u->zn.Zo = zn_Z_; u->zn.nZo = zn_nb_; }
    }
''', "before")
    # the output, after -x
    a = "    if (Xo && xfile) {\n"
    s = once(s, "main.c", a, r'''    { const char *zf_ = getenv("CUSKY_ZNATIVE"); if (zf_ && *zf_) zn_output(zf_, O, u, status_str[status]); }   /* cuSKY native Z */
''', "before")
    p.write_text(s)
    print("apply_znative_hooks: main.c: the capture into the run, the map (identity stage; others: unavailable), the output")
