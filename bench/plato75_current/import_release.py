"""Collect paired solution checks and Direct-IPM timings from a PLATO release run."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench/plato75"))
from scoring import qualified, qualified_time, sgm

CONFIG = {"1e-4": "S4", "1e-6": "S6", "1e-8": "S8D"}
PREVIOUS = ROOT / "results/plato75_refresh"
DEST = ROOT / "results/plato75_release"


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, allow_nan=False) + "\n")


def validate_check(path, input_hash):
    result = read(path)
    assert result["problem_sha256"] == input_hash
    if result.get("valid"):
        assert len(result["dimacs"]) == 6 and all(math.isfinite(v) for v in result["dimacs"])
        assert max(map(abs, result["dimacs"])) == result["max_abs_dimacs"]
    if "problem" in result:
        result["problem"] = Path(result["problem"]).name
    result.pop("solution", None)
    return result


def cell(runs, check, tolerance):
    times = [r["inner_wall_s"] for r in runs]
    assert len(runs) == (3 if times[0] < 60 else 1)
    assert all(math.isfinite(t) and t > 0 for t in times)
    error = check.get("max_abs_dimacs") if check.get("valid") else None
    # Match bench/plato75/analyze.py: a usable reduced-accuracy point can
    # qualify if its independent residual meets the requested tolerance.
    ok = [qualified(error, tolerance, r["exit"] in (0, 10, 13, 14, 15)
                    and not r["time_limit_hit"] and r["wall_s"] < 4499) for r in runs]
    return dict(status=runs[0]["status"], error=error, passed=sum(ok) > len(ok)//2,
                primal_objective=check.get("CX"), dual_objective=check.get("by"),
                seconds=statistics.median(times), scored=statistics.median(
                    qualified_time(t, accepted) for t, accepted in zip(times, ok)))


def collect(raw, revision, binary):
    manifest = read(ROOT / "results/plato75/manifest.json")
    previous_runs = read(PREVIOUS / "runs_parsed.json")
    summaries, all_runs, comparisons, file_hashes = {}, [], [], []
    assert len(manifest) == 75
    for tol, config in CONFIG.items():
        pairs = []
        for case in manifest:
            name, digest = case["file"], case["input_sha256"]
            source = raw / name / tol
            record = read(source / "timed.json")
            assert (record["name"], record["tol"], record["binary"]) == (name, tol, binary)
            assert "9374F" in record["cpu"] and "H200" in record["gpu"]
            new = record["runs"]
            old = sorted((r for r in previous_runs if (r["instance"], r["config"]) == (name, config)), key=lambda r: r["repeat"])
            for i, r in enumerate(new, 1):
                assert (r["instance"], r["config"], r["repeat"], r["input_sha256"]) == (name, config, f"r{i}", digest)
                assert len(set(r["cores"].split(","))) == 12 and r["gpu_uuid"] in record["gpu"]
                r.pop("command", None)
                all_runs.append(r)
            hashes = read(source / "solution-hashes.json")
            assert hashes["instance"] == name and hashes["tolerance"] == tol
            assert all(v is None or len(v) == 64 for k, v in hashes.items() if k.endswith("_sha256"))
            file_hashes.append(hashes)
            checked = validate_check(source / "checker.json", digest)
            old_checked = validate_check(source / "previous-checker.json", digest)
            archived = validate_check(PREVIOUS / "checks" / config / (name + ".json"), digest)
            write(DEST / "checks" / config / (name + ".json"), checked)
            write(DEST / "previous_checks" / config / (name + ".json"), old_checked)
            pair = {"baseline": cell(old, old_checked, float(tol)), "fixed": cell(new, checked, float(tol))}
            pairs.append(pair)
            row = {"instance": name, "tolerance": tol, "input_sha256": digest,
                   "archived_error": archived.get("max_abs_dimacs")}
            for label, values in (("previous", pair["baseline"]), ("release", pair["fixed"])):
                row.update({label+"_"+k: v for k, v in values.items()})
            comparisons.append(row)
        summaries[tol] = {}
        for side in ("baseline", "fixed"):
            cells = [p[side] for p in pairs]
            times = [c["seconds"] for c in cells]
            summaries[tol][side] = {"ok": sum(c["passed"] for c in cells), "total": sum(times),
                                    "raw_sgm": sgm(times), "scored_sgm": sgm([c["scored"] for c in cells])}
    with (DEST / "release-comparison.csv").open("w", newline="") as f:
        table = csv.DictWriter(f, lineterminator="\n", fieldnames=comparisons[0])
        table.writeheader()
        table.writerows(comparisons)
    with (DEST / "solution-hashes.csv").open("w", newline="") as f:
        table = csv.DictWriter(f, lineterminator="\n", fieldnames=file_hashes[0])
        table.writeheader()
        table.writerows(file_hashes)
    write(DEST / "runs_parsed.json", all_runs)
    write(DEST / "comparison.json", summaries)
    write(DEST / "protocol.json", dict(solver_revision=revision, binary_sha256=binary, gpu="NVIDIA H200",
          cpu="AMD EPYC 9374F 32-Core Processor", build_cpu="Intel Xeon Platinum 8480CL",
          cpu_cores_per_run=12, host_memory_gib=128, cusky_runs=len(all_runs), cusky_checks=225,
          previous_checks=225, cusky_default_tolerance="1e-4", cusky_solution_output="first repetition",
          reference="results/plato75_paired", previous_direct_ipm="results/plato75_refresh"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("solver_revision")
    parser.add_argument("binary_sha256")
    args = parser.parse_args()
    collect(args.raw, args.solver_revision, args.binary_sha256)
