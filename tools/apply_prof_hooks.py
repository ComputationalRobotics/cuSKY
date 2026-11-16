#!/usr/bin/env python3
"""Adds cuSKY's scope timers (gpu/cusky_prof.h) to BRISK functions where the time outside BRISK's own timers goes
(stage 1: the "other" bucket and the CPU-retained presolve/postsolve). Each timer is one line at the top of a
function body, under #ifdef CUSKY_PROF; the definition must be found exactly once (prototypes are skipped).
usage: python3 apply_prof_hooks.py <brisk dir>   (edits the files in place; run after apply_gpu_hooks.py)"""
import re, sys, pathlib

TARGETS = {
    "solver.c": ["brisk_solve", "brisk_solve_impl", "hsd_run", "aug_endgame", "polish_solution", "probe_polish",
                 "sqrt_restore", "polish_xmetric", "measure_candidate", "cand_lammin", "schur_factor", "schur_solve",
                 # stage 4 measurement: the step lengths and the NT scaling
                 "sdp_maxstep_lam", "maxstep", "try_step", "step_undo", "nt_prep", "nt_eig", "nt_post", "nt_scaling",
                 "nt_rhs_scaled", "eig_outside_", "sym_eig",
                 # the sparse-Z route (diamond_patch, shmup*, structural design): products through the sparse factor
                 "prod_zsp", "prod_zsp2", "aop_zifr", "zsp_op", "zsp_setup", "prod3"],
    "mfipm.c": ["mfipm_solve"],
    "ddend.c": ["dd_endgame"],
    "postsolve.c": ["postsolve", "ps_measure_xc", "ps_lammin", "ps_lammin_tol"],
    "presolve.c": ["facial_reduction", "lifted_faces", "clique_faces", "remove_dependent_rows"],
}
d = pathlib.Path(sys.argv[1])
for fn, funcs in TARGETS.items():
    p = d / fn
    s = p.read_text()
    if "cusky_prof.h" not in s:
        # after the first #include line
        i = s.index("#include")
        j = s.index("\n", i) + 1
        s = s[:j] + '#ifdef CUSKY_PROF\n#include "cusky_prof.h"\n#endif\n' + s[j:]
    for f in funcs:
        # a definition: "<type> f(" at the start of a line, whose parameter list is followed by "{" (not ";")
        hits = []
        for mt in re.finditer(r"^(?:static )?(?:inline )?[A-Za-z_][\w \*]*?\b" + re.escape(f) + r"\(", s, re.M):
            k, depth = mt.end(), 1
            while depth:
                c = s[k]; depth += (c == "(") - (c == ")"); k += 1
            rest = s[k:k + 200].lstrip()
            if rest.startswith("{"):
                hits.append(s.index("{", k))
        if len(hits) != 1:
            sys.exit(f"apply_prof_hooks: {fn}: {f}: {len(hits)} definitions found")
        b = hits[0] + 1
        if s[b:b + 40].startswith("\n#ifdef CUSKY_PROF"):
            continue
        s = s[:b] + f'\n#ifdef CUSKY_PROF\n    CUSKY_PROF_SCOPE("{f}");\n#endif' + s[b:]
    p.write_text(s)
    print(f"apply_prof_hooks: {fn}: {len(funcs)} timer(s)")
# stage 4 measurement: BRISK's parallel dense kernels, one timer per size class (CUSKY_PROF_DENSE=1)
SIZED = {"pdgemm": "(long)(*m_ > *n_ ? (*m_ > *k_ ? *m_ : *k_) : (*n_ > *k_ ? *n_ : *k_))",
         "pdsymm": "(long)(*m_ > *n_ ? *m_ : *n_)", "pdtrsm": "(long)(*m_ > *n_ ? *m_ : *n_)", "pdtrmm": "(long)(*m_ > *n_ ? *m_ : *n_)",
         "brisk_dpotrf": "(long)n", "brisk_dpotri_full": "(long)n", "brisk_dsytrd_low": "(long)n"}
p = d / "sparsechol.c"
s = p.read_text()
if "cusky_prof.h" not in s:
    i = s.index("#include"); j = s.index("\n", i) + 1
    s = s[:j] + '#ifdef CUSKY_PROF\n#include "cusky_prof.h"\n#endif\n' + s[j:]
for f, size in SIZED.items():
    hits = [mt for mt in re.finditer(r"^(?:int|void) " + re.escape(f) + r"\(", s, re.M)]
    defs = []
    for mt in hits:
        k, depth = mt.end(), 1
        while depth:
            c = s[k]; depth += (c == "(") - (c == ")"); k += 1
        if s[k:k + 200].lstrip().startswith("{"): defs.append(s.index("{", k))
    if len(defs) != 1: sys.exit(f"apply_prof_hooks: sparsechol.c: {f}: {len(defs)} definitions found")
    b = defs[0] + 1
    if s[b:b + 40].startswith("\n#ifdef CUSKY_PROF"): continue
    s = s[:b] + f'\n#ifdef CUSKY_PROF\n    CUSKY_PROF_SIZED("{f}", {size});\n#endif' + s[b:]
# the sparse factor of Z (the sparse-Z route): its inverse, multi-right-hand-side solves and numeric factorizations
SCOPED = ["schol_inverse", "schol_solve_rows", "schol_factor"]
for f in SCOPED:
    defs = []
    for mt in re.finditer(r"^(?:int|void) " + re.escape(f) + r"\(", s, re.M):
        k, depth = mt.end(), 1
        while depth:
            c = s[k]; depth += (c == "(") - (c == ")"); k += 1
        if s[k:k + 200].lstrip().startswith("{"): defs.append(s.index("{", k))
    if len(defs) != 1: sys.exit(f"apply_prof_hooks: sparsechol.c: {f}: {len(defs)} definitions found")
    b = defs[0] + 1
    if s[b:b + 40].startswith("\n#ifdef CUSKY_PROF"): continue
    s = s[:b] + f'\n#ifdef CUSKY_PROF\n    CUSKY_PROF_SCOPE("{f}");\n#endif' + s[b:]
p.write_text(s)
print(f"apply_prof_hooks: sparsechol.c: {len(SIZED)} sized timer(s), {len(SCOPED)} scope timer(s)")
