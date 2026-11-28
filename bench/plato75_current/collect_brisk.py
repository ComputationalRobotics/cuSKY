"""Build the 75-instance BRISK comparison from complete, independently checked pairs."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from brisk_pair import TOLERANCES, attempt_dirs, selected_complete

ROOT = Path(__file__).resolve().parents[2]
SOLVERS = ("brisk", "cusky")
TOLS = TOLERANCES


def cell(record, solver):
    runs = [r for r in record["runs"] if r["solver"] == solver]
    expected = [1, 2, 3] if runs[0]["wall_s"] < 60 else [1]
    assert [r["repeat"] for r in runs] == expected
    for r in runs:
        assert math.isfinite(r["wall_s"]) and r["wall_s"] > 0
        check = r["check"]
        if check is None:
            assert r["status"] not in ("OPTIMAL", "SOLVED TO REDUCED ACCURACY")
        else:
            assert check["problem_sha256"] == record["input_sha256"]
            assert len(check["dimacs"]) == 6 and all(math.isfinite(x) for x in check["dimacs"])
            assert max(map(abs, check["dimacs"])) == check["max_abs_dimacs"]
    middle = sorted(runs, key=lambda r: (r["wall_s"], r["repeat"]))[len(runs) // 2]
    error = middle["check"]["max_abs_dimacs"] if middle["check"] else None
    qualified = (not middle["time_limit_hit"] and error is not None and error <= float(record["tolerance"]))
    return dict(time=middle["wall_s"], reported=middle["solver_time_s"], status=middle["status"],
                err=error, iters=middle["iterations"], runs=len(runs), qualified=qualified)


def collect(scratch):
    cases = json.loads((ROOT / "results/plato75/manifest.json").read_text())
    families = {i["instance"]: i["family"] for i in json.loads((ROOT / "website/data/plato75.json").read_text())["instances"]}
    assert len(cases) == len(families) == 75
    hashes = {k: hashlib.sha256((ROOT / "bin" / v).read_bytes()).hexdigest()
              for k, v in [("brisk", "brisk-ref-brisk75paired"), ("cusky", "cusky-website")]}
    plan = scratch / "retest-plan.json"
    retests = set(json.loads(plan.read_text())["pairs"]) if plan.exists() else set()
    overlaps = {}
    records, settings = [], {}
    for tol in TOLS:
        rows = []
        for c in cases:
            name = c["file"]
            pair = scratch / (name + "-" + tol)
            initial = attempt_dirs(pair)
            if len(initial) > 1:
                overlaps[pair.name] = [a.name for a in initial]
            if (len(initial) > 1) != (pair.name in retests):
                raise ValueError(f"Initial assignments disagree with the sealed retest plan for {pair}")
            complete = selected_complete(pair, retests)
            if complete is None:
                raise ValueError(f"Missing paired measurement for {pair}")
            verified = complete.parent / "verified.json"
            rec = json.loads(verified.read_text())
            original = json.loads(complete.read_text())
            assert original == {**rec, "runs": [{k: v for k, v in row.items() if k != "check"}
                                                for row in rec["runs"]]}
            assert complete.parent.name.split("-")[0] == rec["job"]
            assert (rec["instance"], rec["tolerance"], rec["input_sha256"]) == (name, tol, c["input_sha256"])
            assert rec["gpu"].split(", ")[0] == "NVIDIA H200" and "AMD EPYC 9374F" in rec["cpu"]
            assert len(set(rec["cores"])) == len(set(map(tuple, rec["physical_cores"]))) == 12
            assert rec["binary_sha256"] == hashes
            assert sorted(rec["order"]) == list(SOLVERS)
            assert [r["solver"] for r in rec["runs"][:2]] == rec["order"]
            rows.append(dict(instance=name, family=families[name], **{k: cell(rec, k) for k in SOLVERS}))
            records.append(rec)
        summary = {k: {} for k in ("sum", "sgm", "status", "qualified")}
        for s in SOLVERS:
            times = [r[s]["time"] for r in rows]
            summary["sum"][s] = math.fsum(times)
            summary["sgm"][s] = math.exp(math.fsum(math.log(t + 10) for t in times) / len(times)) - 10
            summary["status"][s] = dict(Counter(r[s]["status"] for r in rows))
            summary["qualified"][s] = sum(r[s]["qualified"] for r in rows)
        summary["sameStatus"] = sum(r["brisk"]["status"] == r["cusky"]["status"] for r in rows)
        settings[tol] = dict(label=tol + {"1e-4": " (cuSKY default)", "1e-8": " (BRISK default)"}.get(tol, ""),
                             option="-tol " + tol, rows=rows, summary=summary)
    assert len(records) == len({(r["instance"], r["tolerance"]) for r in records}) == len(cases) * len(TOLS)
    assert Counter(r["order"][0] for r in records) == {"brisk": (len(records) + 1) // 2, "cusky": len(records) // 2}
    assert set(overlaps) == retests
    audit = dict(retimedPairs=len(retests), excludedAttempts=sum(map(len, overlaps.values())),
                 excludedAssignments=overlaps, pairs=len(records), timedRuns=sum(len(r["runs"]) for r in records),
                 solutionChecks=sum(t["check"] is not None for r in records for t in r["runs"]),
                 hosts=len({r["node"] for r in records}), gpus=len({r["gpu"] for r in records}),
                 binarySha256=hashes)
    return records, dict(experiment="brisk75", title="cuSKY vs BRISK 1.6.5 on 75 PLATO instances",
        hardware=dict(gpu="NVIDIA H200 (141 GB) for cuSKY",
                      host="12 pinned AMD EPYC 9374F cores shared by the two solvers in each pair"),
        solvers=dict(brisk=dict(name="BRISK 1.6.5", build="Unmodified CPU release, compiled on AMD EPYC 9374F"),
                     cusky=dict(name="cuSKY", build="4dbce0a1, FP64 direct IPM")),
        rules=dict(shift=10, time="Median end-to-end time per solver and instance, including input and solution I/O. Totals and shifted geometric means include all outcomes without penalties.",
                   errors="Maximum absolute DIMACS error recomputed independently from each saved solution."),
        settings=settings, audit=audit)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scratch", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    records, result = collect(args.scratch)
    args.output.mkdir(parents=True, exist_ok=True)
    outputs = [("runs.json", records), ("summary.json", result)]
    if (args.scratch / "retest-plan.json").exists():
        outputs.append(("retest-plan.json", json.loads((args.scratch / "retest-plan.json").read_text())))
    for name, value in outputs:
        tmp = args.output / (name + ".tmp")
        tmp.write_text(json.dumps(value, indent=1, allow_nan=False) + "\n")
        tmp.replace(args.output / name)
    print(result["audit"])
    for k, v in result["settings"].items():
        print(k, v["summary"])
