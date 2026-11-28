#!/usr/bin/env python3
"""cuSKY stage 5: policy options (each off by default; the unchanged-policy baseline stays BRISK's).

1. CUSKY_MFTRY_GPU=1: BRISK's rule for the matrix-free first attempt (main.c) with its m^3/3 term (the dense Schur
   factorization, priced at BRISK's reference 6e9 flop/s) priced at the device's rate instead (CUSKY_MFTRY_RATE,
   default 1e13 flop/s), when the dense Schur complement would be factored on the device (cusky_gpu_fits). The block
   algebra term (20 n^3 per block) and the attempt's own estimate keep BRISK's units. On PLATO the attempt runs on
   theta12, theta102, theta123 and neosfbr30e8 and fails on all four (the interior-point result is returned); the
   priced rule declines it on all four for any rate above about 1.3e12 flop/s.
usage: python3 apply_policy_hooks.py <brisk dir>   (in place; idempotent)"""
import sys, pathlib
d = pathlib.Path(sys.argv[1])
p = d / "main.c"
s = p.read_text()
if "cusky_mftry_gpu" not in s:
    anchor = "static const char *status_str[] = {\n"
    if s.count(anchor) != 1: sys.exit("apply_policy_hooks: main.c anchor (after the includes)")
    j = s.index(anchor)
    helper = r'''#ifdef CUSKY_GPU
#include "cusky_gpu.h"
/* cuSKY stage 5 (CUSKY_MFTRY_GPU=1): 1 when the matrix-free first attempt is declined because the dense Schur complement
 * is factored on the device: BRISK's rule (ipm_s >= sm and mf_s rm <= ipm_s) with ipm_s's m^3/3 term at the device's
 * rate (CUSKY_MFTRY_RATE, default 1e13 flop/s) instead of BRISK's reference 6e9 */
extern int cusky_schur_dispatch(const Problem *P, int m);
static double cusky_direct_seconds(int m, double s3) {
    const char *setting = getenv("CUSKY_MFTRY_RATE");
    double rate = setting ? atof(setting) : 1e13;
    if (!isfinite(rate) || rate <= 0) rate = 1e13;
    return ((double)m * m * m / 3.0) / rate + 20.0 * s3 / 6e9;
}
static int cusky_mftry_gpu(int m, double s3, double mf_s, double rm, double sm, int verbose) {
    const char *e = getenv("CUSKY_MFTRY_GPU");
    if (!(e && atoi(e) != 0) || !cusky_gpu_fits(m)) return 0;
    const double ipm_g = cusky_direct_seconds(m, s3);
    const int no = !(ipm_g >= sm && mf_s * rm <= ipm_g);
    if (no && verbose >= 0)
        printf("cuSKY: no matrix-free first attempt (CUSKY_MFTRY_GPU): the dense Schur complement (m = %d) is factored on the GPU; BRISK's rule with the factorization at the GPU rate: %.3g against the attempt's %.3g and the floor %.3g\n",
               m, ipm_g, mf_s * rm, sm);
    return no;
}
#endif
'''
    s = s[:j] + helper + s[j:]
    old1 = "        mf_want = nsdp >= 1 && nsdp <= 4 && maxn >= 100 && ipm_s >= sm && mf_s * rm <= ipm_s;\n"
    if s.count(old1) != 1: sys.exit("apply_policy_hooks: first rule anchor")
    s = s.replace(old1, old1 + "#ifdef CUSKY_GPU\n        if (mf_want && cusky_mftry_gpu(P->m, mf_s3, mf_s, rm, sm, par->verbose)) mf_want = 0;\n#endif\n")
    old2 = "        mf_want = ipm_s >= mf_sm && mf_s * mf_rm <= ipm_s;\n"
    if s.count(old2) != 1: sys.exit("apply_policy_hooks: second rule anchor")
    s = s.replace(old2, old2 + "#ifdef CUSKY_GPU\n        if (mf_want && cusky_mftry_gpu(P->m, s3, mf_s, mf_rm, mf_sm, -1)) mf_want = 0;\n#endif\n")
    old = "            const int short_left = par.timelimit > 0 && par.timelimit - (wtime() - par.t_start) < par.mf_try_budget;"
    if s.count(old) != 1: sys.exit("apply_policy_hooks: retry budget anchor")
    s = s.replace(old, r"""            const double remaining = par.timelimit - (wtime() - par.t_start);
            int short_left = par.timelimit > 0 && remaining < par.mf_try_budget;
#ifdef CUSKY_GPU
            if (short_left && remaining > 0 && rc == 0 && u->measured && u->status == ST_REDUCED && pr.mf_try_fits &&
                cusky_schur_dispatch(&u->P, u->P.m) && cusky_gpu_fits(u->P.m)) {
                double s3 = 0;
                for (int k = 0; k < u->P.nblk; ++k) {
                    const Block *block = &u->P.blk[k];
                    if (block->type == BLK_SDP) s3 += (double)block->n * block->n * block->n;
                }
                short_left = remaining < 4.0 * cusky_direct_seconds(u->P.m, s3);
            }
#endif""")
    p.write_text(s)
    print("apply_policy_hooks: main.c: the matrix-free attempt's rule priced with the device (CUSKY_MFTRY_GPU)")
# 2. CUSKY_GPU_SOFTM=k (stage 5 dispatch; unset or 0: as before): the dense Schur complement goes to the device from order k,
#    or below k only when the GPU assembly will take it (the cost rule of gpuasm_try_, which needs M on the device). The
#    H200 campaign (round 1): stage 2 alone lost 0.4-1 s on nearly every instance of order below 3,000 (the device's start
#    and the per-iteration transfers against a CPU factorization of a few milliseconds); the gains there came from the
#    dense block kernels, which do not need M on the device, or the GPU assembly (NH3, H3O+).
p = d / "solver.c"
s = p.read_text()
if "cusky_schur_dispatch" not in s:
    anchor = "static int gpuasm_try(const Problem *P, BS *S, double **Zv, int ntflag, int m, double *Ma, Schur *Sc, const char *why, int need_host) {\n"
    if s.count(anchor) != 1: sys.exit("apply_policy_hooks: gpuasm_try anchor")
    helper = r'''/* cuSKY stage 5 (CUSKY_GPU_SOFTM): see tools/apply_policy_hooks.py */
int cusky_schur_dispatch(const Problem *P, int m) {
    if (!cusky_gpu_wanted(m)) return 0;
    const char *e = getenv("CUSKY_GPU_SOFTM"); const int soft = e ? atoi(e) : 0;
    if (soft <= 0 || m >= soft) return 1;
    const char *g = getenv("CUSKY_GPUASM"); const int gon = g ? atoi(g) : 0;
    int take = 0;
    if (gon > 0 && cuasm_supported(P, 0)) {
        if (gon >= 2) take = 1;
        else {   /* the cost rule of gpuasm_try_ */
            double est = 0; int nbig = 0;
            for (int k = 0; k < P->nblk; k++) {
                const Block *B = &P->blk[k];
                if (B->type == BLK_SDP) { est += B->asm_cost; if (B->asm_cost > 0 && B->n > nbig) nbig = B->n; }
                else if (B->type == BLK_LP && B->lp_ptr) for (int q = 0; q < B->n; q++) { const double dq = B->lp_ptr[q + 1] - B->lp_ptr[q]; est += dq * (dq + 1); }
            }
            const char *em = getenv("CUSKY_GPUASM_MINFLOPS"); double minf = em ? atof(em) : 2e10;
            const char *el = getenv("CUSKY_GPUASM_LARGEN"); const int largen = el ? atoi(el) : 4096;
            const char *ed = getenv("CUSKY_GPUASM_LARGEDIV"); const double ldiv = ed ? atof(ed) : 5.0;
            if (largen > 0 && nbig >= largen && ldiv > 0) minf /= ldiv;
            take = est >= minf;
        }
    }
    printf("   [cuSKY: the dense Schur complement (m = %d, below CUSKY_GPU_SOFTM = %d) %s]\n", m, soft,
           take ? "on the GPU: the GPU assembly takes it" : "on the CPU (BRISK's factorization)");
    return take;
}
'''
    s = s.replace(anchor, helper + anchor)
    old = "        { const char *dt = getenv(\"BRISK_DTINY\"); if (cusky_gpu_wanted(m) && !(dt && atoi(dt))) Sc.gpu = cusky_dense_create(m); }\n"
    if s.count(old) != 2: sys.exit(f"apply_policy_hooks: backend creation anchors ({s.count(old)})")
    s = s.replace(old, "        { const char *dt = getenv(\"BRISK_DTINY\"); if (cusky_schur_dispatch(P, m) && !(dt && atoi(dt))) Sc.gpu = cusky_dense_create(m); }\n")
    p.write_text(s)
    print("apply_policy_hooks: solver.c: the Schur complement's dispatch (CUSKY_GPU_SOFTM)")
