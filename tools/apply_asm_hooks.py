#!/usr/bin/env python3
"""Stage 3 prototype (cuSKY): the in-place assembly probe. At chosen assemblies (CUSKY_ASM_PROBE=1,5,9 or all) the SDP
part of the dense Schur complement is assembled again on the GPU (gpu/cusky_asm.cu) from the same presolved data and
the same X, Z^-1, compared with BRISK's M and timed. BRISK's own assembly, factorization and timers are unchanged:
the probe runs between the assembly and the factorization and its time is taken out of the timers that follow.
Under #ifdef CUSKY_ASMPROBE. Covered: sparse SDP blocks, their dense constraints (BRISK's phase 2) and LP blocks. Not
covered (the probe says so and does not compare; the solve path steps aside): second-order cones and BRISK's special
routes (entry classes, Weyl, monomial, dictionary, low-rank blocks).
usage: python3 apply_asm_hooks.py <brisk dir>   (in place, after apply_gpu_hooks.py; idempotent)"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]) / "solver.c"
s = p.read_text()
if "CUSKY_ASMPROBE" in s:
    print("apply_asm_hooks: already applied"); sys.exit(0)
def one(s, old, new, what):
    if s.count(old) != 1: sys.exit(f"apply_asm_hooks: {what}: {s.count(old)} matches")
    return s.replace(old, new)
s = one(s, '#include "cusky_gpu.h"     /* cuSKY: the dense Schur complement on the GPU (gpu/cusky_dense.cu) */\n#endif\n',
        '#include "cusky_gpu.h"     /* cuSKY: the dense Schur complement on the GPU (gpu/cusky_dense.cu) */\n#endif\n'
        '#if defined(CUSKY_ASMPROBE) || defined(CUSKY_GPUASM)\n#include "cusky_asm.h"     /* cuSKY stage 3: GPU assembly (gpu/cusky_asm.cu) */\n#endif\n'
        '#ifdef CUSKY_GPUASM\nstatic int g_gasm_site = 0;   /* cuSKY: the assembly being started is one the GPU assembly may take (its host M need not be zeroed when stale) */\n#endif\n', "include")
probe = r'''#if defined(CUSKY_ASMPROBE) || defined(CUSKY_GPUASM)
/* cuSKY stage 3: the constraint data of every block, uploaded once (SDP: sparse constraints in slist order, full
 * entries, distinct rows, each entry's row position, then the dense constraints; LP: the pairs of each variable's
 * constraints grouped by entry of M); 0 = a block outside the GPU routes, -1 = failure */
static int cuasm_supported(const Problem *P, int verbose_tag) {
    for (int k = 0; k < P->nblk; k++) {
        const Block *B = &P->blk[k];
        const char *why = NULL;
        if (B->type == BLK_LP) { if (B->n > 0 && !B->lp_ptr) why = "an LP block without its lists by variable"; }
        else if (B->type != BLK_SDP) why = "a cone block";
        else if (B->cls || B->allweyl || B->allmono || B->dict || B->lowrank) why = "a special route";
        else if (B->nd && (!B->Ad || B->dfac || !B->dlist)) why = "dense constraints without their dense copies";
        else if (B->ns && !B->foff) why = "sparse constraints without their full entries";
        if (why) { if (verbose_tag) printf("   [cuSKY GPU assembly: block %d (n %d) has %s, not in the prototype]\n", k, B->n, why); return 0; }
    }
    return 1;
}
static int cuasm_upload(CuskyAsm *A, const Problem *P) {
    for (int k = 0; k < P->nblk; k++) {
        const Block *B = &P->blk[k];
        if (B->type == BLK_LP) {
            if (B->n == 0 || cusky_asm_has_lp(A, k)) continue;
            long long np = 0;
            const double t0 = wtime();
            const int r = cusky_asm_lp_data(A, k, B->n, B->lp_ptr, B->lp_con, B->lp_val, &np);
            if (r == 2) { printf("   [cuSKY GPU assembly: LP block %d (n %d): %lld pairs, above CUSKY_ASM_LPMAX]\n", k, B->n, np); return -1; }
            if (r) { printf("   [cuSKY GPU assembly: LP block %d: no device room for its %lld pairs]\n", k, np); return -1; }
            if (getenv("CUSKY_VERBOSE")) printf("   [cuSKY GPU assembly: LP block %d (n %d): %lld pairs, grouped in %.3f s]\n", k, B->n, np, wtime() - t0);
            continue;
        }
        if ((B->ns == 0 && B->nd == 0) || cusky_asm_has_block(A, k)) continue;
        static const int zero1[1] = { 0 };
        const int ns = B->ns, fe = ns ? B->foff[ns] : 0;
        int nr = 0; for (int a = 0; a < ns; a++) nr += B->A[B->slist[a]].nr;
        int *con = malloc(sizeof(int) * (ns + 1)), *roff = malloc(sizeof(int) * (ns + 1)), *eq = malloc(sizeof(int) * (fe + 1));
        int *rows = malloc(sizeof(int) * (nr + 1)), *pos = malloc(sizeof(int) * (B->n + 1));
        for (int i = 0; i < B->n; i++) pos[i] = -1;
        int bad = 0; nr = 0;
        for (int a = 0; a < ns; a++) {
            const SpSym *Aa = &B->A[B->slist[a]];
            con[a] = B->con[B->slist[a]]; roff[a] = nr;
            for (int q = 0; q < Aa->nr; q++) { rows[nr + q] = Aa->rows[q]; pos[Aa->rows[q]] = q; }
            for (int e = B->foff[a]; e < B->foff[a + 1]; e++) { eq[e] = pos[B->ffr[e]]; if (eq[e] < 0) bad = 1; }
            for (int q = 0; q < Aa->nr; q++) pos[Aa->rows[q]] = -1;
            nr += Aa->nr;
        }
        roff[ns] = nr;
        int fail = bad;
        if (bad) printf("   [cuSKY GPU assembly: block %d: an entry's row is not among its constraint's rows]\n", k);
        else { const int rc = cusky_asm_block_data(A, k, B->n, ns, con, ns ? B->foff : zero1, B->ffr, B->ffc, B->ffv, eq, roff, rows);
            if (rc == 3) { printf("   [cuSKY GPU assembly: block %d (n %d): many-row constraints in a large block: BRISK's CPU assembly]\n", k, B->n); fail = 1; }
            else if (rc) { printf("   [cuSKY GPU assembly: block %d: no device room for its data]\n", k); fail = 1; } }
        if (!fail && B->nd) {
            int *dcon = malloc(sizeof(int) * B->nd);
            for (int a = 0; a < B->nd; a++) dcon[a] = B->con[B->dlist[a]];
            if (cusky_asm_dense_data(A, k, B->nd, dcon, B->Ad, B->drk, (const double *const *)B->drW, (const double *const *)B->drS)) {
                printf("   [cuSKY GPU assembly: block %d: no device room for its %d dense constraints]\n", k, B->nd); fail = 1; }
            free(dcon);
        }
        free(con); free(roff); free(eq); free(rows); free(pos);
        if (fail) return -1;
    }
    return 1;
}
#endif
#ifdef CUSKY_GPUASM
/* cuSKY stage 3 (CUSKY_GPUASM=1, off by default): the dense Schur complement assembled on the GPU straight into the
 * dense backend's array, instead of BRISK's CPU loop over the blocks; its lower triangle is copied to the host M so
 * that every host consumer of M stays valid, and the factorization skips its upload. Only where every block is a
 * plain sparse SDP block, the Schur complement is dense and on the device, and no free-variable, bordered or
 * low-rank term joins M. */
static CuskyAsm *g_gasm = NULL;
static long g_gasm_id = 0;
static int g_gasm_on = -1;
static double g_gasm_t[3];
static void gpuasm_report(void) { printf("cuSKY GPU assembly: %.0f assemblies, uploads of X and Z^-1 %.3f s, kernels %.3f s\n", g_gasm_t[0], g_gasm_t[1], g_gasm_t[2]); }
static int g_gasm_nohost = -1;
static int gpuasm_try_(const Problem *P, BS *S, double **Zv, int ntflag, int m, double *Ma, Schur *Sc, const char *why, int need_host);
/* the GPU assembly of this assembly, or 0 (BRISK's CPU loop follows: a host M left stale by the device-only mode is
 * zeroed first, as schur_asm_begin would have done) */
static int gpuasm_try(const Problem *P, BS *S, double **Zv, int ntflag, int m, double *Ma, Schur *Sc, const char *why, int need_host) {
    const int r = gpuasm_try_(P, S, Zv, ntflag, m, Ma, Sc, why, need_host);
    if (!r && Sc->gpu_hstale) { pzero((size_t)Sc->m * Sc->m, Sc->M); Sc->gpu_hstale = 0; }
    return r;
}
static int gpuasm_try_(const Problem *P, BS *S, double **Zv, int ntflag, int m, double *Ma, Schur *Sc, const char *why, int need_host) {
    if (g_gasm_on < 0) { const char *e = getenv("CUSKY_GPUASM"); g_gasm_on = e ? atoi(e) : 0; if (g_gasm_on) atexit(gpuasm_report); }
    if (!g_gasm_on || !Sc->gpu || Sc->SC || Sc->E) return 0;
    if (!why) why = Sc->lr ? "a low-rank correction joins M" : Sc->bF ? "a bordered factorization" : Ma != Sc->M ? "a separate assembly buffer" : NULL;
    if (why) { static const char *said = NULL; if (said != why) { printf("   [cuSKY GPU assembly: not used here: %s]\n", why); said = why; } return 0; }
    const long id = cusky_dense_id((CuskyDense *)Sc->gpu);
    if (g_gasm && g_gasm_id != id) { cusky_asm_destroy(g_gasm); g_gasm = NULL; }
    if (!g_gasm) {
        static long declined = -1;
        if (declined == id) return 0;
        if (!cuasm_supported(P, 1)) { g_gasm_id = id; declined = id; return 0; }
        {   /* the cost rule (CUSKY_GPUASM=1): the GPU assembly only where BRISK's own estimate of the assembly's work per
             * iteration (its blocks' asm_cost, BLAS-3 flops) plus the LP pairs (two flops each) reaches
             * CUSKY_GPUASM_MINFLOPS (default 2e10): below, BRISK's CPU assembly is cheap and the GPU's rounding would only
             * move the path. CUSKY_GPUASM=2: always. A block of order >= CUSKY_GPUASM_LARGEN (default 4096) with an
             * estimate divides the threshold by CUSKY_GPUASM_LARGEDIV (default 5): BRISK's sparse routes run at 2-85 GF/s
             * there, against 115-820 GF/s on smaller blocks (the H200 campaign's CPU reference, schur time per iteration),
             * their n x n gather arrays out of every cache. */
            double est = 0; int nbig = 0;
            for (int k = 0; k < P->nblk; k++) {
                const Block *B = &P->blk[k];
                if (B->type == BLK_SDP) { est += B->asm_cost; if (B->asm_cost > 0 && B->n > nbig) nbig = B->n; }
                else if (B->type == BLK_LP && B->lp_ptr) for (int p = 0; p < B->n; p++) { const double d = B->lp_ptr[p + 1] - B->lp_ptr[p]; est += d * (d + 1); }
            }
            const char *em = getenv("CUSKY_GPUASM_MINFLOPS"); double minf = em ? atof(em) : 2e10;
            const char *el = getenv("CUSKY_GPUASM_LARGEN"); const int largen = el ? atoi(el) : 4096;
            const char *ed = getenv("CUSKY_GPUASM_LARGEDIV"); const double ldiv = ed ? atof(ed) : 5.0;
            const int large = largen > 0 && nbig >= largen && ldiv > 0;
            if (large) minf /= ldiv;
            const int force = g_gasm_on >= 2;
            printf("   [cuSKY GPU assembly: BRISK's estimate %.2e flops an assembly, threshold %.2e%s: %s]\n", est, minf,
                   large ? " (a block of order >= CUSKY_GPUASM_LARGEN)" : "", force ? "on (forced)" : est >= minf ? "on" : "BRISK's CPU assembly");
            if (!force && est < minf) { g_gasm_id = id; declined = id; return 0; }
        }
        g_gasm = cusky_asm_create_ext(m, P->nblk, cusky_dense_dev_M((CuskyDense *)Sc->gpu), cusky_dense_device((CuskyDense *)Sc->gpu));
        g_gasm_id = id;
        if (!g_gasm || cuasm_upload(g_gasm, P) < 0) { if (g_gasm) cusky_asm_destroy(g_gasm); g_gasm = NULL; g_gasm_on = 0; return 0; }
    }
    int afail = cusky_asm_zero(g_gasm);
    double tu = 0, tk = 0;
    for (int k = 0; k < P->nblk && !afail; k++) {
        const Block *Bk = &P->blk[k];
        if (Bk->type == BLK_LP) { afail = cusky_asm_lp(g_gasm, k, S[k].X, S[k].Zi, &tu, &tk); continue; }
        if (Bk->ns == 0 && Bk->nd == 0) continue;
        BS vtmp; BS *v = nt_view(&S[k], &vtmp, Zv ? Zv[k] != NULL : ntflag);
        afail = cusky_asm_block(g_gasm, k, v->X, v->Zi, &tu, &tk);
    }
    if (afail) {   /* (b33) a device failure: the device M is not valid; BRISK's CPU assembly now and from here on */
        printf("   [cuSKY GPU assembly: device failure: BRISK's CPU assembly from here on]\n");
        cusky_asm_destroy(g_gasm); g_gasm = NULL; g_gasm_on = 0;
        return 0;
    }
    /* CUSKY_GPUASM_NOHOST=1: M stays on the device only (no host copy, and the next assembly skips zeroing the host M),
     * unless a host reader of M is active: the free-variable modes (need_host) or products on the CPU (CUSKY_MV=cpu) */
    if (g_gasm_nohost < 0) { const char *e = getenv("CUSKY_GPUASM_NOHOST"); g_gasm_nohost = e && atoi(e) != 0; }
    const int nohost = g_gasm_nohost && !need_host && cusky_mv_on_gpu();
    cusky_dense_after_device_assembly((CuskyDense *)Sc->gpu, nohost ? NULL : Ma);
    Sc->gpu_hstale = nohost;
    Sc->gpu_asmd = 1;
    g_gasm_t[0] += 1; g_gasm_t[1] += tu; g_gasm_t[2] += tk;
    return 1;
}
#endif
#ifdef CUSKY_ASMPROBE
/* cuSKY stage 3 (prototype): the SDP part of the dense Schur complement assembled again on the GPU at chosen
 * assemblies, compared with BRISK's M and timed (tools/apply_asm_hooks.py, gpu/cusky_asm.cu) */
static CuskyAsm *g_cuasm = NULL;
static int g_cuasm_cnt = 0;
static double g_cuasm_setup = 0;
static void asm_probe(const Problem *P, BS *S, double **Zv, int ntflag, int m, const double *Ma, const Schur *Sc, double t_cpu, int it) {
    const char *c = getenv("CUSKY_ASM_PROBE");
    if (!c) return;
    g_cuasm_cnt++;
    if (strcmp(c, "all")) {
        char buf[512], key[32]; snprintf(buf, sizeof buf, ",%s,", c); snprintf(key, sizeof key, ",%d,", g_cuasm_cnt);
        if (!strstr(buf, key)) return;
    }
    if (Sc->SC || Sc->E || !Ma) { printf("   [cuSKY asm probe %d: not a dense Schur complement]\n", g_cuasm_cnt); return; }
    const int nb = P->nblk;
    if (!cuasm_supported(P, 1)) { printf("   [cuSKY asm probe %d: no comparison]\n", g_cuasm_cnt); return; }
    if (!g_cuasm) g_cuasm = cusky_asm_create(m, nb);
    if (!g_cuasm) return;
    const double ts0 = wtime();
    if (cuasm_upload(g_cuasm, P) < 0) return;
    g_cuasm_setup += wtime() - ts0;
    cusky_asm_zero(g_cuasm);
    double tu = 0, tk = 0;
    for (int k = 0; k < nb; k++) {
        const Block *Bk = &P->blk[k];
        if (Bk->type == BLK_LP) { cusky_asm_lp(g_cuasm, k, S[k].X, S[k].Zi, &tu, &tk); continue; }
        if (Bk->ns == 0 && Bk->nd == 0) continue;
        BS vtmp; BS *v = nt_view(&S[k], &vtmp, Zv ? Zv[k] != NULL : ntflag);
        cusky_asm_block(g_cuasm, k, v->X, v->Zi, &tu, &tk);
    }
    double ds = 0, da = 0, dr = 0; long nbad = 0;
    cusky_asm_compare(g_cuasm, Ma, &ds, &da, &dr, &nbad);
    printf("   [cuSKY asm probe %d, iteration %d: m %d, %d blocks; BRISK CPU assembly %.3f s; GPU %.3f s (X, Z^-1 uploads %.3f s, kernels %.3f s; constraint data once %.3f s); max |dM_ij|/sqrt(M_ii M_jj) %.2e (%ld entries above 1e-6), max |dM| %.2e, max |M| %.2e%s]\n",
           g_cuasm_cnt, it, m, nb, t_cpu, tu + tk, tu, tk, g_cuasm_setup, ds, nbad, da, dr, g_asmsp ? "; BRISK's row products in single precision" : "");
    fflush(stdout);
}
#endif
static void nt_prep(const Block *B, BS *s) {
'''
s = one(s, "static void nt_prep(const Block *B, BS *s) {\n", probe, "probe function")
# the infeasible-start loop: the first occurrence (the second one is BRISK's dual method)
a = "        double tc = wtime();\n        R->t_schur += tc - ts;\n        if (schur_factor(&Sc) != 0) { status = 4; R->t_chol += wtime() - tc; break; }\n"
i = s.index(a)
if not (s.rfind("static int brisk_solve_impl(Problem *P", 0, i) > s.rfind("\nstatic int hsd_run(", 0, i)):
    sys.exit("apply_asm_hooks: the first infeasible-start anchor is not in brisk_solve_impl")
s = s[:i] + ("        double tc = wtime();\n        R->t_schur += tc - ts;\n"
             "#ifdef CUSKY_ASMPROBE\n        { const double tp0 = wtime(); asm_probe(P, S, NULL, nt, m, Sc.Masm ? Sc.Masm : Sc.M, &Sc, tc - ts, it); tc += wtime() - tp0; }\n#endif\n"
             "        if (schur_factor(&Sc) != 0) { status = 4; R->t_chol += wtime() - tc; break; }\n") + s[i + len(a):]
# the self-dual embedding
s = one(s, "        R->t_schur += wtime() - tsch;\n        double tc = wtime();\n        t_fact_it = wtime() - tsch;\n",
        "        R->t_schur += wtime() - tsch;\n"
        "#ifdef CUSKY_ASMPROBE\n        { const double tp0 = wtime(); asm_probe(P, S, Zv, 0, m, Sc->Masm ? Sc->Masm : Sc->M, Sc, tp0 - tsch, it); tsch += wtime() - tp0; }\n#endif\n"
        "        double tc = wtime();\n        t_fact_it = wtime() - tsch;\n", "embedding site")
p.write_text(s)
s = one(s, "    int gpu_up;               /* cuSKY: the device holds the M now assembled on the host */\n",
        "    int gpu_up;               /* cuSKY: the device holds the M now assembled on the host */\n    int gpu_asmd;             /* cuSKY stage 3: M was assembled on the device for this factorization (no upload) */\n"
        "    int gpu_hstale;           /* cuSKY stage 3 (CUSKY_GPUASM_NOHOST): the host M is not M (it lives on the device only) */\n", "Schur flag")
s = one(s, "    S->gpu_up = 0;                  /* cuSKY */\n", "    S->gpu_up = 0;                  /* cuSKY */\n    S->gpu_asmd = 0;\n", "schur_zero")
s = one(s, "    else { pzero((size_t)S->m * S->m, S->M); S->mT_ok = 0; S->low_M = 1; }     /* 5.12: on the threads */\n",
        "#ifdef CUSKY_GPUASM\n    else if (g_gasm_site && S->gpu_hstale) { S->mT_ok = 0; S->low_M = 1; }   /* (cuSKY: the GPU assembly may take it; zeroed if it does not) */\n#endif\n"
        "    else { pzero((size_t)S->m * S->m, S->M); S->mT_ok = 0; S->low_M = 1; S->gpu_hstale = 0; }     /* 5.12: on the threads */\n", "schur_zero host M")
s = one(s, "    for (int i = 0; i < m; i++) S->Md[i] = S->M[i + (size_t)i * m];\n    for (int i = 0; i < m; i++) { const double d = S->Md[i]; S->D[i] = d > 0 ? 1.0 / sqrt(d) : 1.0; }\n",
        "    if (S->gpu_hstale) cusky_dense_get_diag(G, S->Md);      /* (cuSKY stage 3: M on the device only) */\n"
        "    else for (int i = 0; i < m; i++) S->Md[i] = S->M[i + (size_t)i * m];\n    for (int i = 0; i < m; i++) { const double d = S->Md[i]; S->D[i] = d > 0 ? 1.0 / sqrt(d) : 1.0; }\n", "factor diagonal")
s = one(s, "    cusky_dense_upload(G, S->M);\n    S->gpu_up = 1;\n", "    if (!S->gpu_asmd) cusky_dense_upload(G, S->M);     /* (stage 3: assembled on the device already) */\n    S->gpu_up = 1;\n", "factor upload")
# the production path at the two assembly sites
a = "            double *Ma = schur_asm_begin(&Sc);\n            for (int k = 0; k < nb; k++) {\n                if (lr_dense_mode(Ma) && lr_run_ok(&P->blk[k], &S[k])) {"
if s.count(a) < 1: sys.exit("apply_asm_hooks: no infeasible-start assembly loop")
i = s.index(a)
s = s[:i] + "#ifdef CUSKY_GPUASM\n            g_gasm_site = 1;\n#endif\n            double *Ma = schur_asm_begin(&Sc);\n#ifdef CUSKY_GPUASM\n            g_gasm_site = 0;\n#endif\n#ifdef CUSKY_GPUASM\n            if (!gpuasm_try(P, S, NULL, nt, m, Ma, &Sc, NULL, 0))\n#endif\n            for (int k = 0; k < nb; k++) {\n                if (lr_dense_mode(Ma) && lr_run_ok(&P->blk[k], &S[k])) {" + s[i + len(a):]
s = one(s, "        asm_again: ;\n            double *Ma = schur_asm_begin(Sc);\n",
        "        asm_again: ;\n#ifdef CUSKY_GPUASM\n            g_gasm_site = 1;\n#endif\n            double *Ma = schur_asm_begin(Sc);\n#ifdef CUSKY_GPUASM\n            g_gasm_site = 0;\n#endif\n", "HSD site marker")
s = one(s, "            g_asmdbg = asmdbg;\n            if (asmdbg && nthreads() <= 1)\n",
        "            g_asmdbg = asmdbg;\n#ifdef CUSKY_GPUASM\n            if (gpuasm_try(P, S, Zv, 0, m, Ma, Sc, bord_on ? \"a bordered factorization\" : (nf && fmode != 2 && fmode != 3) ? \"free variables with an augmented-Lagrangian or bordered term\" : NULL, nf != 0)) { }\n            else\n#endif\n            if (asmdbg && nthreads() <= 1)\n", "embedding assembly")
p.write_text(s)
print("apply_asm_hooks: solver.c patched")
