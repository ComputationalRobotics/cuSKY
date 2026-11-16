#!/usr/bin/env python3
"""The canonical manifest of the 75 PLATO sparse-SDP instances (plato.asu.edu/ftp/sparse_sdp.html, 9 Nov 2026 page)
for the cuSKY vs cuLoRADS benchmark (bench/plato75). Run on a compute node (it hashes and parses every input).

Per instance: the page's name and statistics row; the official source (URL, the downloaded archive's SHA-256); the
canonical input both solvers read (a symlink plato75_inputs/canonical/<name>.<ext> to the file: path, format, size,
SHA-256); the conversion applied; the structure read back by the independent reader (tools/dimacs_check.py); and the
identity evidence against PLATO's logs (plato.asu.edu/ftp/sparse_logs/): BRISK 1.6.5's problem line and objective in
PLATO's log against our BRISK 1.6.5 run on the canonical file, and the objectives in PLATO's MOSEK and COPT logs.

status:
  verified  - the official file as downloaded (gunzip only; identity by provenance), or a conversion/regeneration whose
              identity is shown (biomedP: objective agreement with PLATO's BRISK, MOSEK and COPT to 1e-6 and the same
              problem line; prob_2_4_0/1: BRISK's iteration table identical to PLATO's log)
  objective_agreement records the solver evidence separately: 'agrees <= 1e-6' / 'agrees <= 1e-4' /
  'differs (solver outcome)' (the same file and problem line, different solver results: noted per instance)
usage: make_manifest.py [--no-hash]"""
import csv, json, os, re, sys
R = os.path.expanduser("~/cuSKY")
sys.path.insert(0, os.path.join(R, "tools"))
import dimacs_check as dc

SRC = os.path.join(R, "results/plato75/source")
NS = "/n/netscratch/hankyang_lab/Lab/yukuanwei/mittelmann_sparse_sdp"
CANON = "/n/netscratch/hankyang_lab/Lab/yukuanwei/plato75_inputs/canonical"
PAGE = os.path.join(SRC, "sparse_sdp_2026-11-14.txt")
OUT = os.path.join(R, "results/plato75")
FP = os.path.join(OUT, "generated/fingerprint")
nohash = "--no-hash" in sys.argv

L = open(PAGE, errors="replace").read().splitlines()
s0 = next(i for i, l in enumerate(L) if l.startswith("problem") and "BRISK" in l)
page_names = []
for l in L[s0 + 2:]:
    if l.startswith("="): break
    page_names.append(l.split()[0])
s1 = next(i for i, l in enumerate(L) if l.strip().startswith("problem") and "variables" in l)
stats = []
for l in L[s1 + 2:]:
    if l.startswith("-"): break
    f = l.split()
    if len(f) >= 5:
        num = lambda x: int(x.replace(",", "").replace(".", ""))
        stats.append(dict(stats_name=f[0], page_variables=num(f[1]), page_constraints=num(f[2]), page_nonzeros=num(f[3]), page_blocks=num(f[4])))
assert len(page_names) == 75 and len(stats) == 75, (len(page_names), len(stats))

pi = {r["page_name"]: r["file"] for r in csv.DictReader(open(os.path.join(NS, "analysis/per_instance.csv")))}
dl = {}
for line in open(os.path.join(NS, "download_log.tsv")):
    f = line.rstrip("\n").split("\t")
    if len(f) >= 5 and f[3] != "MISSING": dl[f[0]] = dict(url=f[1], downloaded=f[2], archive_sha256=f[3], archive_bytes=int(f[4]))
GEN = json.load(open(os.path.join(OUT, "generated/prob_2_4_status.json")))
MAT = {"hamming_8_3_4", "hamming_9_5_6", "torusg3-15"}

def canonical_source(fn):
    """(real input path, archive key in the download log, conversion)"""
    if fn in GEN: return GEN[fn]["input"], None, "regenerated: PLATO's MATLAB script, R2015b (results/plato75/generated/README.md)"
    if fn in MAT: return f"{NS}/sdpa/{fn}.mat", f"{fn}.mat.gz", "gunzip of the official DIMACS SeDuMi file (read directly; the 2026-11-11 .dat-s conversion flipped the objective's sign)"
    if fn == "biomedP": return f"{NS}/sdpa/biomedP.dat-s", "biomedP.dat.gz", "DIMACS graph biomedP.dat -> min-bisection SDP in the form of PLATO's G60_mb (analysis/graph_to_bisection_sdpa.py)"
    return f"{NS}/sdpa/{fn}.dat-s", f"{fn}.dat-s.gz", "gunzip of the official PLATO file"

def brisk_log(p):
    if not p or not os.path.exists(p): return {}
    t = open(p, errors="replace").read()
    pl = re.search(r"^Problem:\s+(.*(?:\n {9,}\S.*)?)$", t, re.M)
    ob = re.search(r"primal <C,X> = (\S+), dual b'y = (\S+)", t) or re.search(r"primal objective (\S+)\s+dual objective (\S+)", t)
    st = re.search(r"^\s*Status:\s+([A-Z][A-Z ]+[A-Z])", t, re.M) or re.search(r"^status: ([A-Z][A-Z ]+[A-Z])", t, re.M)
    return dict(problem=" ".join(pl.group(1).split()) if pl else None, pobj=float(ob.group(1).rstrip(",")) if ob else None,
                dobj=float(ob.group(2)) if ob else None, status=st.group(1) if st else None)

def plato_obj(solver, fn):
    ext = dict(MOSEK="msk", COPT="cop")[solver]
    p = os.path.join(SRC, "plato_logs", solver, f"{fn}.{ext}")
    if not os.path.exists(p): return None
    t = open(p, errors="replace").read()
    o = re.findall(r"Primal\.\s+obj:\s*(\S+)", t) if solver == "MOSEK" else re.findall(r"Objective:\s*(\S+)", t)
    return float(o[-1]) if o else None

def historical_input(fn):
    p = os.path.join(R, "results/plato_h200_final/ref8/r1", fn + ".meta")
    if not os.path.exists(p): return None
    m = re.search(r" input (\S+)", open(p).read())
    return m.group(1) if m else None

os.makedirs(CANON, exist_ok=True)
rows = []
for k, (pn, st) in enumerate(zip(page_names, stats)):
    fn = pi.get(pn, pn if pn.startswith("prob_2_4") else None)
    row = dict(order=k + 1, page_name=pn, file=fn, **st)
    real, key, conv = canonical_source(fn)
    ext = ".mat" if real.endswith(".mat") else ".dat-s"
    canon = os.path.join(CANON, fn + ext)
    if not os.path.lexists(canon): os.symlink(real, canon)
    elif os.path.realpath(canon) != os.path.realpath(real): raise SystemExit(f"{canon} points elsewhere")
    row.update(input=canon, input_real=real, conversion=conv, input_format="sedumi" if ext == ".mat" else "sdpa",
               input_bytes=os.path.getsize(real), input_sha256=None if nohash else dc.sha256(real))
    if key and key in dl: row.update(source_url=dl[key]["url"], source_archive_sha256=dl[key]["archive_sha256"], source_downloaded=dl[key]["downloaded"])
    elif fn in GEN: row.update(source_url=f"https://plato.asu.edu/ftp/sdp/{fn}.m + genHardSDP.m (Wei and Wolkowicz)")
    P = dc.read_problem(real); row.update({f"st_{a}": b for a, b in P.summary().items()})
    hist = historical_input(fn)
    row["historical_campaign_input"] = hist
    row["historical_input_differs"] = bool(hist and os.path.realpath(hist) != os.path.realpath(real))
    # our BRISK 1.6.5 log on this very file
    if fn in GEN: ours = brisk_log(os.path.join(FP, "prob_2_4_0_dats.log" if fn == "prob_2_4_0" else "prob_2_4_1.log"))
    elif row["historical_input_differs"]: ours = brisk_log(os.path.join(FP, fn + ".log"))
    else: ours = brisk_log(os.path.join(R, "results/plato_h200_final/ref8/r1", fn + ".log"))
    theirs = brisk_log(os.path.join(SRC, "plato_logs/BRISK", fn + ".bri"))
    row.update({f"our_brisk_{a}": b for a, b in ours.items()}); row.update({f"plato_brisk_{a}": b for a, b in theirs.items()})
    mosek, copt = plato_obj("MOSEK", fn), plato_obj("COPT", fn)
    row.update(plato_mosek_obj=mosek, plato_copt_obj=copt)
    ev, rels = [], {}
    if ours.get("problem") and theirs.get("problem"):
        ev.append("problem line " + ("identical" if ours["problem"] == theirs["problem"] else f"DIFFERS ({ours['problem']} | {theirs['problem']})"))
    if ours.get("pobj") is not None:
        if theirs.get("pobj") is not None: rels["brisk"] = abs(ours["pobj"] - theirs["pobj"]) / max(1.0, abs(theirs["pobj"]))
        # MOSEK and COPT print the SDPA file's maximization sense: compared up to the sign convention
        for nm, v in (("mosek", mosek), ("copt", copt)):
            if v is not None: rels[nm] = min(abs(ours["pobj"] - v), abs(ours["pobj"] + v)) / max(1.0, abs(v))
    for nm, r in rels.items(): row[f"{nm}_objective_rel_diff"] = r; ev.append(f"{nm} objective rel. diff {r:.1e}")
    best = min(rels.values()) if rels else None
    agree = ("agrees <= 1e-6" if best is not None and best <= 1e-6 else "agrees <= 1e-4" if best is not None and best <= 1e-4
             else "differs (solver outcome)" if best is not None else "no objective in the logs")
    if fn in GEN: agree = "iteration table identical to PLATO's BRISK log"
    row.update(objective_agreement=agree, identity_evidence="; ".join(ev))
    if fn in GEN: status = GEN[fn]["status"]
    elif fn == "biomedP": status = "verified" if (best is not None and best <= 1e-6) else "unverified"
    else: status = "verified"                   # official file as downloaded
    if any("DIFFERS" in e for e in ev): status = "MISMATCH"
    row["status"] = status
    rows.append(row)

keys = []
for r in rows:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(OUT, "manifest.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
json.dump(rows, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
from collections import Counter
print("status:", Counter(r["status"] for r in rows)); print("objective agreement:", Counter(r["objective_agreement"] for r in rows))
for r in rows:
    if r["status"] != "verified" or r["objective_agreement"] not in ("agrees <= 1e-6",) or r["historical_input_differs"]:
        print(f"{r['order']:2d} {r['page_name']:12s} {r['file']:34s} {r['status']:9s} {r['objective_agreement']:28s} hist-differs={r['historical_input_differs']}  {r['identity_evidence'][:150]}")
