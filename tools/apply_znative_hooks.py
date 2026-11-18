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
  * the postsolve stage: the identity when the presolve changed no block; facial reduction determines Z only on the
    face (Z off the face depends on the rebuilt duals): unavailable by construction;
  * the moment form of the chordal conversion and the dual form solve the dual written as a primal: the original Z is
    the solved problem's PRIMAL X of the same point (cliques summed, small blocks, LP slacks; the dual form's blocks).
    BRISK's polishes act on that primal, so this needs the returned X to be the point's own X, bit for bit (the
    snapshots keep X for these forms); otherwise unavailable;
  * the symmetry reduction: sym_unmap's map of X on the reduced blocks divided by d_r * bscale_k (an invariant Z's
    reduced blocks are d_r bscale_k W' Z W), an LP orbit's slack divided by the orbit's size; the sign symmetry: the
    embedding (sign_unmap);
  * not mapped (unavailable, with the stage named): the overlap form of the chordal conversion, the trace-bound row and
    the free elimination outside the dual form, the *-algebra reduction (never applied on PLATO), blkscale / the
    moment ellipsoid, second-order-cone blocks, the solve's second point (alt_judge).
Output: CUSKY_ZNATIVE=<file> writes <file> (the -x format: "block i j value", the upper triangle's nonzeros) and
<file>.meta.json (availability, the reason, the source point, the maps, the file's line count). Without a native Z the
matrix file is not written.
usage: python3 apply_znative_hooks.py <brisk dir>   (in place; idempotent)"""
import sys, pathlib

d = pathlib.Path(sys.argv[1])
MARK = "cuSKY native Z"

HEADER = r'''/* cuSKY, the Direct-IPM experiment: the native dual slack Z (tools/apply_znative_hooks.py; generated, do not edit) */
#ifndef CUSKY_ZNATIVE_H
#define CUSKY_ZNATIVE_H
typedef struct {
    int have, avail;           /* a capture was made; the native Z is available */
    int nb, it, xpol;          /* blocks of the solved problem P; the source point's iteration (-1: none); X polished */
    int x_native;              /* the returned X is bitwise the source point's X (checked when xsnap) */
    double **Z;                /* P's blocks: cs * sym(Z~) (SDP n*n, LP n), the solved problem's coordinates */
    double **Zo; int nZo;      /* mapped to the problem as read (the blocks of -x), or NULL */
    char why[600], src[200], xsrc[120], maps[1200];
} CuskyZnCap;
typedef struct {
    int want;                  /* CUSKY_ZNATIVE given */
    int xsnap;                 /* the solved problem is a dual or moment form: snapshots also keep X (main.c sets it) */
    CuskyZnCap cap;            /* the last brisk_solve's returned point (solver.c) */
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


# ------------------------------------------------------------------------------------------------------------ solver.c
p = d / "solver.c"
s = p.read_text()
if MARK not in s:
    s = add_include(s)
    helpers = r'''/* ---- cuSKY native Z (tools/apply_znative_hooks.py): snapshots of the returnable points, the capture at the output */
CuskyZn g_zn;
typedef struct { const char *label; int it, nb; double *y; double **Z; double **X; } ZnSnap;
static ZnSnap g_zns[8]; static int g_nzns = 0;
void zn_cap_free(CuskyZnCap *c) {
    if (c->Z) { for (int k = 0; k < c->nb; k++) free(c->Z[k]); free(c->Z); }
    if (c->Zo) { for (int k = 0; k < c->nZo; k++) free(c->Zo[k]); free(c->Zo); }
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
    if (g_zn.xsnap && X && (q->X = calloc(P->nblk + 1, sizeof(double *)))) {   /* (a dual or moment form: its X is the original Z) */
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
/* the output: the snapshot whose y is the returned y, bit for bit; its Z as the output scales X (cs instead of bs) */
static void zn_capture(const Problem *P, const BS *S, const double *y, int xsrc) {
    CuskyZnCap *c = &g_zn.cap;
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
    zn_snaps_free();
}
'''
    s = once(s, "solver.c", "static void blk_out(const Problem *P, int k, const double *Xk, double *dst) {\n", helpers, "before")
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
    s = once(s, "solver.c", "                else dd_ok = dd_endgame(P, Xs, Zs, yc, par, dd_maxit, par->tol, par->verbose, dd_meas_cb, &mctx, ddbar);\n",
             "                if (g_zn.want && dd_ok > 0) zn_snap(P, Zs, yc, \"the double-double end phase's point\", -1, 0, Xs);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "                if (aug_endgame(P, S, &Sc, augX, augZ, augy, par, Ntot, augend > 1 ? augend : 15, wbud, work_it, par->verbose, &augR)) {\n",
             "                    if (g_zn.want) zn_snap(P, augZ, augy, \"the augmented-system end phase's point\", -1, 0, augX);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "    if (Xout) for (int k = 0; k < nb; k++) blk_out(P, k, xsrc == 2 ? S[k].G : xsrc == 1 ? S[k].Xb : S[k].X, Xout[k]);\n",
             "    if (g_zn.want) zn_capture(P, S, y, xsrc);   /* " + MARK + " */\n")
    s = once(s, "solver.c", "        int st2 = brisk_solve(P, &p2, &R2, y2, X2);\n",
             "        CuskyZnCap zn_first_ = g_zn.cap; memset(&g_zn.cap, 0, sizeof(g_zn.cap));   /* " + MARK + ": the first solve's, while the retry runs */\n", "before")
    s = once(s, "solver.c", "            alt_free(&alt1);                                 /* the retry's own earlier point, if any, goes with its result */\n",
             "            zn_cap_free(&zn_first_);   /* " + MARK + ": the retry's point is returned */\n")
    s = once(s, "solver.c", "            alt_free(&g_alt); g_alt = alt1;\n",
             "            zn_cap_free(&g_zn.cap); g_zn.cap = zn_first_;   /* " + MARK + ": the first solve's point is returned */\n")
    p.write_text(s)
    print("apply_znative_hooks: solver.c: snapshots, the capture at the output, the retry")

# -------------------------------------------------------------------------------------------------------------- main.c
p = d / "main.c"
s = p.read_text()
if MARK not in s:
    s = add_include(s)
    s = once(s, "main.c", "} Run;\n", "    CuskyZnCap zn;          /* cuSKY native Z of the returned point (tools/apply_znative_hooks.py) */\n", "before")
    s = once(s, "main.c", "    brisk_solve(P, par, R, u->y, u->X);\n",
             "    zn_cap_free(&u->zn); u->zn = g_zn.cap; memset(&g_zn.cap, 0, sizeof(g_zn.cap));   /* " + MARK + " */\n")
    s = once(s, "main.c", "    brisk_solve(P, par, R, u->y, u->X);\n",
             "    g_zn.xsnap = u->dual != NULL || (P->ps && P->ps->mom);   /* " + MARK + ": a dual or moment form keeps the original Z in X */\n", "before")
    s = once(s, "main.c", "static void run_free(Run *u) {\n", "    zn_cap_free(&u->zn);   /* " + MARK + " */\n")
    s = once(s, "main.c", "            u->Xo = Xo2; u->nXo = nXo2; Xo2 = NULL;\n",
             "            zn_cap_unavail(&u->zn, \"the returned point is the solve's second point (alt_judge), whose Z is not stored\");   /* " + MARK + " */\n", "before")
    # the map to the problem as read, along map_back's stages (the returned point only)
    a = "    double **Xo = *pXo, *yo = *pyo;\n"
    s = once(s, "main.c", a, r'''    double **zn_Z = NULL; int zn_nb = 0;   /* cuSKY native Z, carried along the stages (main_res only) */
    if (main_res && u->zn.have && u->zn.avail) zn_Z = zn_p2o(u, &zn_nb);
''')
    stages = [("    if (u->Otb) {\n", "u->Otb && !u->dual", "the trace-bound row"),
              ("    if (u->fe) {\n", "u->fe && !u->dual", "the free-variable elimination"),
              ("    if (u->alg) {\n", "u->alg", "the *-algebra block diagonalisation"),
              ("    if (u->aff || u->maff) {\n", "u->aff || u->maff", "the scaled coordinates (blkscale / moment ellipsoid)")]
    for anchor, cond, what in stages:
        s = once(s, "main.c", anchor, f'''    if (zn_Z && ({cond})) {{ zn_free_blocks(zn_Z, zn_nb); zn_Z = NULL; zn_cap_unavail(&u->zn, "{what}: its map of the native Z is not implemented"); }}   /* {MARK} */\n''', "before")
    # the stages with a map (v2: the symmetry and sign-symmetry reductions; v3: the dual form)
    s = once(s, "main.c", "    if (u->dual) {\n", r'''    if (u->dual && main_res && u->zn.have && u->zn.avail) {   /* cuSKY native Z: the dual form: Z from the primal X' */
        zn_free_blocks(zn_Z, zn_nb); zn_Z = NULL; char why_[300]; why_[0] = 0;
        if (!u->zn.x_native) snprintf(why_, sizeof why_, "the dual form: the original Z is the solved problem's primal, which BRISK returned polished (not the iterate's)");
        else zn_Z = zn_dual(u->dual, Xo, O, why_, sizeof why_);
        if (zn_Z) { zn_nb = u->dual->nblk; zn_note_map(&u->zn, "dual form: the original Z = the solved problem's primal X' of the same point (Z_k = X'_sdpmap(k), LP slots from the nonnegative block, free pairs 0)"); }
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
/* P -> O: the identity when the presolve recorded no change of blocks (no facial reduction, no chordal conversion, the
 * same blocks); facial reduction leaves Z off the face undetermined; the chordal forms are not mapped in this version */
static double **zn_p2o(Run *u, int *nbo) {
    const Problem *P = &u->P; const PSOrig *O = u->O; const Postsolve *ps = P->ps;
    char why[300]; why[0] = 0;
    if (ps) for (int k = 0; k < ps->nblk_orig && !why[0]; k++)
        if (ps->basis && !ps->basis[k].identity) snprintf(why, sizeof why, "facial reduction changed block %d: the native Z is determined only on the face (off the face it depends on the rebuilt duals)", k + 1);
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
static void zn_json_str(FILE *f, const char *s) {
    fputc('"', f);
    for (; s && *s; s++) { const unsigned char ch = (unsigned char)*s; if (ch == '"' || ch == '\\') fprintf(f, "\\%c", ch); else if (ch < 32) fprintf(f, "\\u%04x", ch); else fputc(ch, f); }
    fputc('"', f);
}
/* CUSKY_ZNATIVE=<file>: the native Z on the problem as read (the -x format, nonzeros of the upper triangle) and
 * <file>.meta.json; without a native Z only the metadata is written */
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
    char mf[4096]; snprintf(mf, sizeof mf, "%s.meta.json", zf);
    FILE *m = fopen(mf, "w");
    if (!m) { fprintf(stderr, "cuSKY native Z: cannot write %s\n", mf); return; }
    fprintf(m, "{\n \"format\": \"cusky-native-z/1\",\n \"native_z_available\": %s,\n", why[0] ? "false" : "true");
    fprintf(m, " \"reason\": "); zn_json_str(m, why[0] ? why : ""); fprintf(m, ",\n");
    fprintf(m, " \"file\": "); zn_json_str(m, zf); fprintf(m, ",\n \"file_lines\": %ld,\n", why[0] ? 0L : lines);
    fprintf(m, " \"source\": {\"point\": "); zn_json_str(m, c->src); fprintf(m, ", \"iteration\": %d, \"x\": ", c->it); zn_json_str(m, c->xsrc);
    fprintf(m, ", \"y\": \"the point's own y (bitwise the stored point's)\", \"z\": \"the point's own Z, times the internal scale cs, symmetrized, mapped as listed\"},\n");
    fprintf(m, " \"maps\": "); zn_json_str(m, c->maps); fprintf(m, ",\n \"status\": "); zn_json_str(m, status_text ? status_text : "");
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
