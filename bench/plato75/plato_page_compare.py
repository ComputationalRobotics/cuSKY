#!/usr/bin/env python3
"""Are our cuLoRADS runs representative of PLATO's? Per instance, our L5 runs' (cuLoRADS defaults, H200) solver-reported
time and flag against the cuLoRADS column of PLATO's page (cuLoRADS 1.1.0 defaults on a B200; the same "Problem
Solved (t s)" time). Also BRISK's column against our cuSKY default reported time, for context only (CPU vs GPU).
Inputs: the archived page text (results/plato75/source/sparse_sdp_<date>.txt), the manifest (page names),
<dir>/analysis/plato75_per_instance.csv. Writes <dir>/analysis/plato_page_compare.{md,csv}.
usage: plato_page_compare.py"""
import csv, json, math, os, re, statistics
R = os.environ.get("PLATO75_DIR", os.path.join(os.path.dirname(__file__), "../../results/plato75"))
H = os.path.join(os.path.dirname(__file__), "../../results/plato75")
archive = os.path.join(H, "source", "sparse_sdp_2026-11-14.txt")
page = {}
if os.path.exists(archive):
    lines = open(archive, errors="replace").read().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("problem") and "BRISK" in line)
    codes = ["BRISK", "COPT", "CSDP", "MOSEK", "SDPA", "SDPT3", "SeDuMi", "cuLoRADS", "COPTPUB"]
    for line in lines[start + 2:]:
        if line.startswith("="):
            break
        fields = line.split()
        page[fields[0]] = dict(zip(codes, fields[1:]))
else:
    # The archive is not redistributed. Its two benchmark columns were published with the earlier campaign.
    with open(os.path.join(H, "../plato75_current/analysis/plato_page_compare.csv")) as f:
        for row in csv.DictReader(f):
            if row["plato_culorads"]:
                page[row["page_name"]] = {"cuLoRADS": row["plato_culorads"], "BRISK": row["plato_brisk"]}
man = json.load(open(os.path.join(H, "manifest.json")))
inst = {r["instance"]: r for r in csv.DictReader(open(os.path.join(R, "analysis", "plato75_per_instance.csv")))}


def parse(cellv):
    m = re.match(r"^(\d+(?:\.\d+)?)([a-z]*)$", cellv)
    return (float(m.group(1)), m.group(2)) if m else (None, cellv)


rows = []
for m in man:
    n, pn = m["file"], m["page_name"]
    if pn not in page: rows.append(dict(instance=n, page_name=pn, note="not in the page table")); continue
    pt, pf = parse(page[pn]["cuLoRADS"]); bt, bf = parse(page[pn]["BRISK"])
    r = inst[n]; ours = r.get("A_culorads_solver_time"); ours = float(ours) if ours not in ("", None) else None
    rows.append(dict(instance=n, page_name=pn, plato_culorads=page[pn]["cuLoRADS"], plato_culorads_time=pt, plato_culorads_flag=pf,
                     our_L5_reported=ours, our_L5_flag_official=r.get("A_culorads_flag"), our_L5_flag_sum=r.get("A_sum_culorads_flag"),
                     ratio_ours_over_plato=(ours / pt) if ours and pt else None,
                     plato_brisk=page[pn]["BRISK"], our_cusky_default_reported=float(r["A_cusky_reported_time"]) if r.get("A_cusky_reported_time") else None))
with open(os.path.join(R, "analysis", "plato_page_compare.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, lineterminator="\n", fieldnames=list(rows[0].keys()) + ["note"]); w.writeheader(); w.writerows(rows)
both = [x for x in rows if x.get("ratio_ours_over_plato") and x["plato_culorads_time"] >= 1]
rat = [x["ratio_ours_over_plato"] for x in both]
gm = math.exp(statistics.mean(math.log(r) for r in rat))
L = [f"# cuLoRADS on our H200 vs PLATO's B200 (reported solve times, defaults)\n",
     f"* instances with a time on the page (>= 1 s) and ours: {len(both)}; ratio ours / PLATO: geometric mean {gm:.3f}, median {statistics.median(rat):.3f}, "
     f"10th-90th percentile {sorted(rat)[len(rat)//10]:.2f}-{sorted(rat)[(9*len(rat))//10]:.2f}, min {min(rat):.2f}, max {max(rat):.2f}"]
# flags: PLATO's f/t vs ours
pf = {x["instance"]: (x.get("plato_culorads_flag"), x.get("our_L5_flag_official"), x.get("our_L5_flag_sum")) for x in rows if "plato_culorads_flag" in x}
agree_sum = sum(1 for p, o, s in pf.values() if (p in ("f", "t", "m")) == (s in ("f", "t")))
agree_off = sum(1 for p, o, s in pf.values() if (p in ("f", "t", "m")) == (o in ("f", "t")))
L.append(f"* PLATO's failure flags (f/t/m) vs ours (f/t): agree on {agree_off} of {len(pf)} with node3 errors, {agree_sum} with sum errors")
L.append("* differing: " + "; ".join(f"{n} PLATO '{p}' ours '{o}'/'{s}'" for n, (p, o, s) in sorted(pf.items()) if (p in ("f", "t", "m")) != (s in ("f", "t"))))
L.append("\n| instance | PLATO cuLoRADS (B200) | ours L5 reported (H200), s | ratio | our flag (node3 / sum) |\n|---|---|---|---|---|")
for x in sorted(rows, key=lambda x: -(x.get("ratio_ours_over_plato") or 0)):
    if "plato_culorads" not in x: continue
    L.append(f"| {x['instance']} | {x['plato_culorads']} | {x['our_L5_reported'] if x['our_L5_reported'] is not None else '–'} | "
             f"{x['ratio_ours_over_plato']:.2f} | {x['our_L5_flag_official'] or '(none)'} / {x['our_L5_flag_sum'] or '(none)'} |" if x.get("ratio_ours_over_plato") else
             f"| {x['instance']} | {x['plato_culorads']} | {x['our_L5_reported']} | – | {x['our_L5_flag_official'] or '(none)'} / {x['our_L5_flag_sum'] or '(none)'} |")
open(os.path.join(R, "analysis", "plato_page_compare.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L[:4]))
