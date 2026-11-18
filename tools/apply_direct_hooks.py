#!/usr/bin/env python3
"""cuSKY, the Direct-IPM experiment (2026-11-18): the direct-only mode, CUSKY_DIRECT_ONLY=1 (off by default: without it
the solver is unchanged).

In this mode the only optimization engine is BRISK's primal-dual interior-point method with a factored Schur
complement (infeasible start or self-dual embedding, HKM or NT direction, with its own regularization, best-iterate
retention, polishes and end phases; cuSKY's GPU Schur assembly and factorization, and BRISK's CPU factorization when M
does not fit on the device). BRISK's presolve is unchanged (facial reduction, chordal conversion, symmetry and *-algebra
reductions, dependent rows, free elimination, the dual form, the trace bound), and so are its automatic decisions.

1. Options (brisk_main_run, after parsing; also for the inner run of a SeDuMi .mat input, which parses the same words):
   -mftry 0 -mfipm 0 -bm 0 -fom 0 -fomrace 0 -fombound 0 -lralm 0 -crossover 0 -conesolver 0 and no dual scaling are
   forced; a run that asks for another engine explicitly (-mftry 1, -fom 1, -bm 1, -dual, -prec, -fomstart-x, ...)
   stops before reading. A banner line says that the mode is on.
2. The "does not fit" restarts (main.c: return 4, which every handler turns into the first-order engine, even with
   -fom 0): the run stops with the reason instead (exit 17), or, inside a re-solve after an IPM result exists, the
   re-solve is declined (return 5: BRISK's own code for that) and the first result is kept.
3. Tripwires: the first statement of every other engine stops the run (exit 17) with its name: fom_solve, mfipm_solve
   (and its snap/hand wrappers), dsdp_solve, dual_solve, bm_run_x, bmip_run, lralm_run, brisk_hp_run, sdp_crossover,
   socp_solve, lpipm_solve. With the options of 1 none of them is reachable; the tripwires make sure.
A stop prints "cuSKY direct-only: STOP: <reason>" and "status: DIRECT-ONLY FAILURE (<reason>)" and exits with code 17,
which BRISK does not use.
usage: python3 apply_direct_hooks.py <brisk dir>   (in place; idempotent)"""
import sys, pathlib

d = pathlib.Path(sys.argv[1])
MARK = "cuSKY direct-only"

HEADER = r'''/* cuSKY, the Direct-IPM experiment: the direct-only mode (tools/apply_direct_hooks.py; generated, do not edit) */
#ifndef CUSKY_DIRECT_H
#define CUSKY_DIRECT_H
#include <stdio.h>
#include <stdlib.h>
/* 1 when CUSKY_DIRECT_ONLY is set to a nonzero number (read once per translation unit) */
static int cusky_direct_only(void) __attribute__((unused));
static int cusky_direct_only(void) {
    static int v = -1;
    if (v < 0) { const char *e = getenv("CUSKY_DIRECT_ONLY"); v = (e && atoi(e) != 0); }
    return v;
}
/* the run is a direct-only failure: say why (stdout, the log; stderr) and exit with code 17 */
static void cusky_direct_stop(const char *why) __attribute__((unused, noreturn));
static void cusky_direct_stop(const char *why) {
    fflush(stdout);
    printf("cuSKY direct-only: STOP: %s. No other optimization engine may run (CUSKY_DIRECT_ONLY=1): a direct-only failure.\n", why);
    printf("status: DIRECT-ONLY FAILURE (%s)\n", why);
    fflush(stdout);
    fprintf(stderr, "cuSKY direct-only: STOP: %s\n", why);
    exit(17);
}
/* main.c: 1 once a solve has reached the postsolve (an interior-point result exists in this process) */
static int g_cusky_direct_have __attribute__((unused)) = 0;
#endif
'''
(d / "cusky_direct.h").write_text(HEADER)


def add_include(s):
    if '#include "cusky_direct.h"' in s: return s
    i = s.index("#include")
    j = s.index("\n", i) + 1
    return s[:j] + '#include "cusky_direct.h"\n' + s[j:]


def tripwire(s, fname, start, what):
    """insert the tripwire as the first statement of the function whose definition begins with `start`"""
    if s.count(start) != 1: sys.exit(f"apply_direct_hooks: {fname}: definition {start!r} found {s.count(start)} times")
    i = s.index(start)
    j = s.index("{\n", i) + 2
    return s[:j] + f'    if (cusky_direct_only()) cusky_direct_stop("{what} entered");   /* {MARK} tripwire */\n' + s[j:]


TRIP = {
    "fom.c": [("int fom_solve(Problem *P, const Params *par, Result *R, double *yout, double **Xout) {", "the first-order engine (fom_solve)")],
    "mfipm.c": [("int mfipm_solve_snap(Problem *P,", "the matrix-free interior-point method (mfipm_solve_snap)"),
                ("int mfipm_solve_hand(Problem *P,", "the matrix-free interior-point method (mfipm_solve_hand)"),
                ("int mfipm_solve(Problem *P, const Params *par, Result *R, double *yout, double **Xout) {", "the matrix-free interior-point method (mfipm_solve)")],
    "solver.c": [("int dsdp_solve(Problem *P, const Params *par, Result *R, double *yout, double **Xout) {", "the dual-scaling method (dsdp_solve)")],
    "dualscale.c": [("int dual_solve(Problem *P, const Params *par, Result *R, double *yout, double **Xout) {", "the dual-scaling method (dual_solve)")],
    "bm.c": [("int bm_run_x(const char *fname, Params *par,", "the Burer-Monteiro method (bm_run_x)")],
    "bmip.c": [("int bmip_run(const char *fname, Params *par,", "the Burer-Monteiro interior-point method (bmip_run)")],
    "lralm.c": [("int lralm_run(const char *fname, Params *par,", "the low-rank augmented Lagrangian method (lralm_run)")],
    "hpsolve.c": [("int brisk_hp_run(const char *fname, const BriskData *data, BriskResult *res, const BriskResult *warm, const Params *par, int kind, int digits, double tol, const char *yfile, const char *xfile, const char *zfile) {",
                   "the high-precision method (brisk_hp_run)")],
    "crossover.c": [("int sdp_crossover(const PSOrig *O,", "the SDP crossover (sdp_crossover)")],
    "socp.c": [("int socp_solve(const SocpProb *P, const SocpOpts *opt, SocpRes *R) {", "the SOCP solver (socp_solve)")],
    "lpsolve.c": [("int lpipm_solve(int m, int n, int nfree,", "the LP interior-point method (lpipm_solve)")],
}
for fname, items in TRIP.items():
    p = d / fname
    s = p.read_text()
    if f"{MARK} tripwire" in s: continue
    s = add_include(s)
    for start, what in items: s = tripwire(s, fname, start, what)
    p.write_text(s)
    print(f"apply_direct_hooks: {fname}: {len(items)} tripwire(s)")

p = d / "main.c"
s = p.read_text()
if MARK not in s:
    s = add_include(s)
    # 1. the options, after parsing
    a = "    if (g_opts_only) return 0;\n"
    if s.count(a) != 1: sys.exit("apply_direct_hooks: main.c: option anchor")
    force = r'''    if (cusky_direct_only()) {   /* cuSKY direct-only (tools/apply_direct_hooks.py): the factored interior-point method only */
        static const char *const zero_opts_[] = { "-mftry", "-mfipm", "-bm", "-fom", "-fomrace", "-fombound", "-lralm", "-crossover", "-conesolver", NULL };
        for (int a_ = 1; a_ < argc; a_++) {
            char w_[200];
            for (int k_ = 0; zero_opts_[k_]; k_++)
                if (!strcmp(argv[a_], zero_opts_[k_]) && a_ + 1 < argc && strtod(argv[a_ + 1], NULL) != 0.0) {
                    snprintf(w_, sizeof w_, "the option %s %s asks for another engine", argv[a_], argv[a_ + 1]); cusky_direct_stop(w_);
                }
            if ((!strcmp(argv[a_], "-dual") || !strcmp(argv[a_], "-dualold"))
                && !(a_ + 1 < argc && (!strcmp(argv[a_ + 1], "0") || !strcmp(argv[a_ + 1], "false") || !strcmp(argv[a_ + 1], "False")))) {
                snprintf(w_, sizeof w_, "the option %s asks for the dual-scaling method", argv[a_]); cusky_direct_stop(w_);
            }
            if (!strcmp(argv[a_], "-prec") || !strcmp(argv[a_], "-fomstart-x") || !strcmp(argv[a_], "-fomstart-y")) {
                snprintf(w_, sizeof w_, "the option %s asks for another engine", argv[a_]); cusky_direct_stop(w_);
            }
        }
        par.mf_try = 0; par.mfipm = 0; par.fom = 0; par.fom_race = 0.0; par.fom_bound = 0; par.bm = 0; par.lralm = 0;
        par.dual = 0; par.crossover = 0; par.conesolver = 0;
        if (par.verbose >= 0)
            printf("cuSKY direct-only mode (CUSKY_DIRECT_ONLY=1): the only optimization engine is the primal-dual interior-point method with a factored Schur complement; presolve unchanged; set: -mftry 0 -mfipm 0 -bm 0 -fom 0 -fomrace 0 -fombound 0 -lralm 0 -crossover 0 -conesolver 0, no dual scaling; another engine stops the run (exit 17)\n");
    }
'''
    s = s.replace(a, a + force)
    # 2. the restarts with the first-order engine
    sites = [
        ('printf("the Schur complement would be dense (m = %d, %.1f GB) and does not fit in memory; restarting with the first-order engine\\n"',
         'snprintf(w_, sizeof w_, "the dense Schur complement (m = %d, %.1f GB) exceeds half the memory limit (%.1f GB) and neither the sparse nor the envelope factorization takes it; BRISK would restart with the first-order engine", P->m, 8.0 * (double)P->m * P->m / 1e9, 0.5 * brisk_mem_limit() / 1e9);'),
        ('printf("first-order engine: m = %d after the dual form and free elimination still does not fit; restarting with the first-order engine\\n", P->m);',
         'snprintf(w_, sizeof w_, "after the dual form and the free elimination the dense Schur complement (m = %d, %.1f GB) still exceeds half the memory limit; BRISK would restart with the first-order engine", P->m, 8.0 * (double)P->m * P->m / 1e9);'),
        ('printf("first-order engine: no chordal conversion and m = %d does not fit; restarting with the first-order engine\\n", P->m);',
         'snprintf(w_, sizeof w_, "no chordal conversion and the dense Schur complement (m = %d, %.1f GB) exceeds half the memory limit; BRISK would restart with the first-order engine", P->m, 8.0 * (double)P->m * P->m / 1e9);'),
    ]
    for anchor, msg in sites:
        if s.count(anchor) != 1: sys.exit(f"apply_direct_hooks: main.c: restart anchor {anchor[:60]!r} found {s.count(anchor)} times")
        k = s.index(anchor); ls = s.rindex("\n", 0, k) + 1
        block = ("        if (cusky_direct_only()) {   /* cuSKY direct-only: no first-order restart */\n"
                 f"            char w_[320]; {msg}\n"
                 "            if (g_cusky_direct_have) { if (par->verbose >= 0) printf(\"cuSKY direct-only: re-solve declined: %s; the first result is kept\\n\", w_); return 5; }\n"
                 "            cusky_direct_stop(w_);\n"
                 "        }\n")
        s = s[:ls] + block + s[ls:]
    # the file types that go to other solvers before the semidefinite pipeline (brisk_main_run's dispatch)
    for call, what in [("return brisk_main_qp(argc, argv, i);", "a quadratic program (.qps) goes to the QP solver"),
                       ("return brisk_main_lp(argc, argv, i);", "a linear program (MPS) goes to the LP solver"),
                       ("return brisk_main_cbf(argc, argv, i);", "a CBF file goes to the conic solver")]:
        want = 2 if "main_qp" in call else 1   # (the QP route twice: the library's in-memory QP and a .qps file)
        if s.count(call) != want: sys.exit(f"apply_direct_hooks: main.c: dispatch anchor {call!r} found {s.count(call)} times, expected {want}")
        s = s.replace(call, '{ if (cusky_direct_only()) cusky_direct_stop("' + what + '"); ' + call + " }")
    # the flag that an interior-point result exists (the postsolve is reached only after a solve)
    a = "    /* ---- postsolve: the solution of the problem as read, and its errors */\n"
    if s.count(a) != 1: sys.exit("apply_direct_hooks: main.c: postsolve anchor")
    s = s.replace(a, "    g_cusky_direct_have = 1;   /* cuSKY direct-only: a result exists */\n" + a)
    p.write_text(s)
    print("apply_direct_hooks: main.c: options forced, the first-order restarts stopped, the result flag")
