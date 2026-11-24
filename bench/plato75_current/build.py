#!/usr/bin/env python3
"""The 75-instance comparison with cuSKY's current runs (2026-11-24): the inputs of bench/plato75/analyze.py, unchanged
rules, in results/plato75_current/.

  * cuSKY: build d11, the runs of configuration A of the structured Direct-IPM campaign (results/structured_direct_ipm,
    2026-11-23): -mixed 0, the PLATO campaigns' GPU settings, CUSKY_DIRECT_ONLY=1 (BRISK's primal-dual direct IPM),
    -tol 1e-4 / 1e-6 / 1e-8 as S4 / S6 / S8 (S8 also serves view D); its verification run r1 writes X and y, repeats r2,
    r3 when r1 took under 60 s; checks results/structured_direct_ipm/checks/A_S*/ (Z = C - A*(y)).
  * cuLoRADS 1.1.0: its runs of results/plato75 (L4, L5, L6, L8; 2026-11-15/16) with the exact-sum recheck of every saved
    solution (results/dimacs_checker_fix_2026-11-23/recheck/plato75).
The same 75 canonical inputs, H200 nodes (driver 610.57.04, Xeon Platinum 8480CL, 12 cores pinned on the GPU's NUMA
node), limits (3600 s / 4500 s), repeat rule and checker.
Writes runs_parsed.json/.csv (cuLoRADS's records as parsed before, cuSKY's parsed by bench/plato75/parse_runs.py) and
checks/<config> (relative symbolic links). Then: build.sh (analyze.py, its err6 sensitivity, plato_page_compare.py).
usage: build.py"""
import json, os, sys
R = os.path.expanduser("~/cuSKY")
sys.path.insert(0, os.path.join(R, "bench/plato75"))
import parse_runs as P  # noqa: E402

OUT = os.path.join(R, "results/plato75_current")
SDI = os.path.join(R, "results/structured_direct_ipm")
RECHECK = os.path.join(R, "results/dimacs_checker_fix_2026-11-23/recheck/plato75")
CUSKY = {"S4": "A_S4", "S6": "A_S6", "S8": "A_S8"}
CULORADS = ("L4", "L5", "L6", "L8")
names = [m["file"] for m in json.load(open(os.path.join(R, "results/plato75/manifest.json")))]
assert len(names) == 75

recs = [r for r in json.load(open(os.path.join(R, "results/plato75/runs_parsed.json"))) if r["config"] in CULORADS]
assert all(r["solver"] == "culorads" for r in recs)
for cfg, src in CUSKY.items():
    for rep, sub in (("r1", ""), ("r2", "r2"), ("r3", "r3")):
        for n in names:
            base = os.path.join(SDI, "runs", src, sub, n)
            if not os.path.exists(base + ".meta"):
                assert rep != "r1", f"{src} {n}: no verification run"
                continue
            meta = open(base + ".meta").read()
            assert f"config {src} solver cusky" in meta and "/plato75_inputs/canonical/" in meta and "CUSKY_DIRECT_ONLY=1" in meta, base
            rec = P.parse_run(cfg, rep, n, base)
            assert rec["solver"] == "cusky" and rec["wall_s"] is not None, base
            recs.append(rec)
os.makedirs(OUT, exist_ok=True)
P.write(recs, OUT)

# the checks, by configuration: relative links (the analysis reads <checks>/<config>/<instance>[.r<k>].json)
ck = os.path.join(OUT, "checks"); os.makedirs(ck, exist_ok=True)
links = {**{c: os.path.join(SDI, "checks", s) for c, s in CUSKY.items()}, **{c: os.path.join(RECHECK, c) for c in CULORADS}}
for c, target in links.items():
    p = os.path.join(ck, c)
    rel = os.path.relpath(target, ck)
    if os.path.islink(p):
        assert os.readlink(p) == rel, (p, os.readlink(p), rel)
    else:
        os.symlink(rel, p)
missing = [f"{c}/{n}" for c in CUSKY for n in names if not os.path.exists(os.path.join(ck, c, n + ".json"))]
missing += [f"{r['config']}/{r['instance']}.{r['repeat']}" for r in recs if r["solver"] == "culorads" and r["repeat"] in ("r1", "r2", "r3")
            and not os.path.exists(os.path.join(ck, r["config"], f"{r['instance']}.{r['repeat']}.json"))]
by = {}
for r in recs: by[r["config"]] = by.get(r["config"], 0) + 1
print(f"build: {len(recs)} runs {by}; checks linked {sorted(links)}; missing checks: {len(missing)} {missing[:5]}")
sys.exit(1 if missing else 0)
