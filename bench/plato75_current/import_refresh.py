"""Import the verified cuSKY runs from the H200 tolerance audit."""
import argparse
import csv
import json
import math
import statistics
import zipfile
from collections import defaultdict
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "results/plato75_refresh"
CONFIG = {"1e-4": "S4", "1e-6": "S6", "1e-8": "S8D"}


def load(path):
    return json.loads(path.read_text())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")


def numerical_records(audit):
    """Keep the numerical evidence and input digests from every test and control."""
    def portable(value):
        if isinstance(value, dict):
            return {key: portable(v) for key, v in value.items() if key != "command"}
        if isinstance(value, list):
            return [portable(v) for v in value]
        if isinstance(value, str) and value.startswith("/"):
            return Path(value).name
        return value

    counts = defaultdict(int)
    expected = {"runs": 900, "historical": 225, "historical-matched": 225,
                "deadline": 6, "strict-controls": 16, "timing-control": 4}
    with zipfile.ZipFile(audit / "cuSKY-H200-evidence.zip") as src, zipfile.ZipFile(DEST / "audit-measurements.zip", "w") as dst:
        for name in sorted(src.namelist()):
            path = Path(name)
            if path.parts[0] not in expected or path.name not in ("row.json", "result.json", "checker.json"):
                continue
            counts[path.parts[0]] += int(path.name != "checker.json")
            data = portable(json.loads(src.read(name)))
            dst.writestr(zipfile.ZipInfo(name), json.dumps(data, allow_nan=False), compress_type=zipfile.ZIP_DEFLATED)
    assert counts == expected, counts


def verify_ordinary(audit, summary, manifest):
    groups = defaultdict(dict)
    hashes = {m["file"]: m["input_sha256"] for m in manifest}
    with (audit / "PLATO-H200-default-runs.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            assert hashes[r["name"]] == r["input"] and r["valid"] == "True"
            error = max(abs(float(r[f"dimacs{i}"])) for i in range(1, 7))
            assert error == float(r["error"])
            key = (r["version"], r["tol"], r["name"])
            assert r["rep"] not in groups[key]
            groups[key][r["rep"]] = (float(r["wall"]), error)
    assert len(groups) == 450 and all(set(v) == {"1", "2"} for v in groups.values())
    for tol in CONFIG:
        for version in ("baseline", "fixed"):
            cells = [groups[version, tol, name] for name in hashes]
            times = [statistics.mean([a[0] for a in c.values()]) for c in cells]
            passed = sum(all(a[1] <= float(tol) for a in c.values()) for c in cells)
            target = summary["default"][tol][version]
            assert passed == target["ok"] and math.isclose(sum(times), target["total"])
            assert math.isclose(math.exp(statistics.mean(map(math.log, (t + 10 for t in times)))) - 10,
                                target["raw_sgm"])


def import_runs(raw, audit):
    manifest = load(ROOT / "results/plato75/manifest.json")
    summary = load(audit / "analysis.json")
    verify_ordinary(audit, summary, manifest)
    binary = (audit / "website-binary.sha256").read_text().split()[0]
    runs = []
    for case in manifest:
        name = case["file"]
        for tol, config in CONFIG.items():
            source = raw / "historical-matched" / name / tol
            row = load(source / "row.json")
            check = load(source / "checker.json")
            assert (row["name"], row["tol"], row["sha"]) == (name, tol, binary)
            assert row["input"] == check["problem_sha256"] == case["input_sha256"]
            assert check["valid"] and len(check["dimacs"]) == 6
            assert max(map(abs, check["dimacs"])) == row["error"] == check["max_abs_dimacs"]
            assert "H200" in row["gpu"] and "9374F" in row["cpu"] and len(set(row["cores"].split(","))) == 12
            assert len(row["runs"]) == (3 if row["runs"][0]["inner_wall_s"] < 60 else 1)
            for i, run in enumerate(row["runs"], 1):
                assert (run["instance"], run["config"], run["repeat"]) == (name, config, f"r{i}")
                assert math.isfinite(run["inner_wall_s"]) and run["inner_wall_s"] > 0
                run.pop("command")
                run.update(cores=row["cores"], input_sha256=row["input"])
                runs.append(run)
            check["problem"] = Path(check["problem"]).name
            # Solution files stay on the cluster. The input digest identifies this check.
            check.pop("solution", None)
            save(DEST / "checks" / config / (name + ".json"), check)
    assert len(manifest) == 75 and len(runs) == summary["total_historical_runs"]
    save(DEST / "runs_parsed.json", runs)
    save(DEST / "audit_summary.json", summary)
    for file in ("PLATO-H200-by-instance.csv", "PLATO-H200-default-runs.csv", "cuSKY-H200-comparison.pdf"):
        copyfile(audit / file, DEST / file)
    numerical_records(audit)
    archive = load(ROOT / "results/plato75_paired/protocol.json")
    save(DEST / "protocol.json", {
        "solver_revision": "4dbce0a105e01e41e83c94e140e09d40473544ef", "binary_sha256": binary,
        "gpu": archive["gpu"], "cpu": archive["cpu"], "drivers": archive["drivers"],
        "cusky_runs": len(runs), "cusky_checks": len(manifest) * len(CONFIG),
        "reference": "results/plato75_paired", "cusky_default_tolerance": "1e-4",
        "build_cpu": "Intel Xeon Platinum 8480CL", "cpu_cores_per_run": 12,
        "cusky_solution_output": "first repetition", "reference_scope": "cuLoRADS 1.1.0 archived runs; same CPU/GPU models in separate allocations",
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("audit", type=Path)
    args = parser.parse_args()
    import_runs(args.raw, args.audit)
