#!/usr/bin/env python3
"""Stage 1 iterate dumps (cuSKY): the assembled dense Schur complement M (lower triangle, as BRISK assembled it), and
the first right-hand side solved with it and BRISK's refined solution, at chosen factorizations. Offline tests
(tools/test_snapshots.cu) then factor and solve real matrices from early, middle and late iterations on the GPU and
with LAPACK. Under #ifdef CUSKY_DUMP; active only with CUSKY_DUMP_DIR set.
  CUSKY_DUMP_DIR=dir        where to write (created by the caller)
  CUSKY_DUMP_CALLS=1,8,15   which dense factorizations of the run (counted from 1) to dump (default: 1,5,10,15,20,25,30)
  CUSKY_DUMP_MAXM=20000     largest m dumped (8 m^2 bytes per dump)
Files: M_f<k>_m<m>.bin = int64 m, then m*m doubles (column-major; only the lower triangle is meaningful);
       rhs_f<k>.bin, x_f<k>.bin = int64 m, then m doubles (the first solve after factorization k: h and BRISK's dy);
       meta_f<k>.txt (m, reg, is_float, min pivot, relative residual of the solve).
usage: python3 apply_dump_hooks.py <brisk dir>   (in place, after apply_gpu_hooks.py; idempotent)"""
import sys, pathlib
p = pathlib.Path(sys.argv[1]) / "solver.c"
s = p.read_text()
if "CUSKY_DUMP" in s:
    print("apply_dump_hooks: already applied"); sys.exit(0)
def edit(s, old, new, what):
    if s.count(old) != 1: sys.exit(f"apply_dump_hooks: {what}: {s.count(old)} matches")
    return s.replace(old, new)
helpers = r'''
#ifdef CUSKY_DUMP
/* cuSKY stage 1: dumps of real Schur complements (tools/apply_dump_hooks.py) */
static int g_dump_fact = 0, g_dump_pending = 0;
static int dump_wanted(int k, int m) {
    const char *dir = getenv("CUSKY_DUMP_DIR");
    if (!dir) return 0;
    const char *mx = getenv("CUSKY_DUMP_MAXM");
    if (m > (mx ? atoi(mx) : 20000)) return 0;
    const char *c = getenv("CUSKY_DUMP_CALLS");
    if (!c) c = "1,5,10,15,20,25,30";
    char buf[512]; snprintf(buf, sizeof buf, ",%s,", c);
    char key[32]; snprintf(key, sizeof key, ",%d,", k);
    return strstr(buf, key) != NULL;
}
static void dump_vec(const char *name, int m, const double *v) {
    char fn[1024]; snprintf(fn, sizeof fn, "%s/%s", getenv("CUSKY_DUMP_DIR"), name);
    FILE *f = fopen(fn, "wb"); if (!f) return;
    long long mm = m; fwrite(&mm, sizeof mm, 1, f); fwrite(v, sizeof(double), (size_t)m, f); fclose(f);
}
static void dump_schur_M(Schur *S) {
    g_dump_fact++;
    g_dump_pending = 0;
    if (!dump_wanted(g_dump_fact, S->m)) return;
    char fn[1024]; snprintf(fn, sizeof fn, "%s/M_f%d_m%d.bin", getenv("CUSKY_DUMP_DIR"), g_dump_fact, S->m);
    FILE *f = fopen(fn, "wb"); if (!f) return;
    long long mm = S->m; fwrite(&mm, sizeof mm, 1, f); fwrite(S->M, sizeof(double), (size_t)S->m * S->m, f); fclose(f);
    g_dump_pending = 1;
}
static void dump_schur_solve(Schur *S, const double *rhs, const double *x, double rel) {
    if (!g_dump_pending) return;
    g_dump_pending = 0;
    char nm[64];
    snprintf(nm, sizeof nm, "rhs_f%d.bin", g_dump_fact); dump_vec(nm, S->m, rhs);
    snprintf(nm, sizeof nm, "x_f%d.bin", g_dump_fact); dump_vec(nm, S->m, x);
    char fn[1024]; snprintf(fn, sizeof fn, "%s/meta_f%d.txt", getenv("CUSKY_DUMP_DIR"), g_dump_fact);
    FILE *f = fopen(fn, "w");
    if (f) { fprintf(f, "m %d reg %.17g is_float %d min_pivot %.17g rel_residual %.17g\n", S->m, S->reg, S->is_float, S->min_pivot, rel); fclose(f); }
}
#endif
'''
# the helpers after the Schur struct and before schur_factor_gpu
s = edit(s, "#ifdef CUSKY_GPU\n/* cuSKY: BRISK's dense factorization (schur_factor_ below)", helpers + "#ifdef CUSKY_GPU\n/* cuSKY: BRISK's dense factorization (schur_factor_ below)", "helpers")
# dense path entry: dump M as assembled (before the host or the device touches the array)
s = edit(s, "    if (S->E) return schur_factor_env(S);\n#ifdef CUSKY_GPU\n",
         "    if (S->E) return schur_factor_env(S);\n#ifdef CUSKY_DUMP\n    dump_schur_M(S);\n#endif\n#ifdef CUSKY_GPU\n", "factor entry")
# the first solve after the factorization: h and the refined dy
s = edit(s, "    double r = schur_solve_(S, rhs, x, tol_rel);\n    S->t_solve += wtime() - t;\n",
         "    double r = schur_solve_(S, rhs, x, tol_rel);\n    S->t_solve += wtime() - t;\n#ifdef CUSKY_DUMP\n    if (!S->SC && !S->E) dump_schur_solve(S, rhs, x, r);\n#endif\n", "solve")
p.write_text(s)
print("apply_dump_hooks: solver.c patched")
