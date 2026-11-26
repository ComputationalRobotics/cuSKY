"""Collect all 300 hardware-matched pairs, with their checked solutions, for analyze.py."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scratch", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
cases = json.loads((root / "results/plato75/manifest.json").read_text())
platform = json.loads((args.scratch / "platform.json").read_text())
configs = [("S8", "L5"), ("S4", "L4"), ("S6", "L6"), ("S8D", "L8")]
all_runs, pairing, checks, dates = [], [], {}, []
for case in cases:
    name = case["file"]
    for i, pair in enumerate(configs):
        completed, = (args.scratch / "pairs" / f"{name}-{i}").glob("*/checked")
        folder = completed.parent
        env = json.loads((folder / "platform.json").read_text())
        assert env["cpu"] == platform["cpu"] and env["binary_sha256"] == platform["binary_sha256"]
        gpu, uuid, driver = env["gpu"].split(", ")
        assert gpu == "NVIDIA H200" and len(set(env["cores"])) == 12
        measurements = json.loads((folder / "complete.json").read_text())
        assert {r["config"] for r in measurements} == set(pair)
        pairing.append(dict(instance=name, view="ABCD"[i], node=env["node"], gpu_uuid=uuid,
                            driver=driver, cores=env["cores"], job=env["job"]))
        for cfg in pair:
            rows = [r for r in measurements if r["config"] == cfg]
            assert [r["repeat"] for r in rows] == (["r1", "r2", "r3"] if rows[0]["inner_wall_s"] < 60 else ["r1"])
            for r in rows:
                assert r["node"] == env["node"] and r["gpu_uuid"] == uuid and r["job"] == env["job"]
                assert case["input_sha256"] == r["input_sha256"]
                meta = folder / cfg / r["repeat"] / (name + ".meta")
                lines = meta.read_text().splitlines()
                assert lines[1].endswith("cores " + ",".join(map(str, env["cores"])))
                dates.append(datetime.fromtimestamp(float(lines[-1].split()[1]), timezone.utc).date().isoformat())
                if r.pop("solution_dir") is not None:
                    c = json.loads((folder / "checks" / f"{cfg}-{r['repeat']}.json").read_text())
                    assert c["problem_sha256"] == case["input_sha256"]
                    c["problem"] = Path(case["input"]).name
                    if "solution" in c:
                        c["solution"] = Path(c["solution"]).name
                    if c.get("dual_scale", {}).get("log"):
                        c["dual_scale"]["log"] = name + ".log"
                    suffix = "" if r["solver"] == "cusky" else "." + r["repeat"]
                    checks[(cfg, name + suffix + ".json")] = c
                r.pop("command", None)
                all_runs.append(r)
assert len(pairing) == 300
assert len(checks) == 300 + sum(r["solver"] == "culorads" for r in all_runs)
args.out.mkdir(parents=True, exist_ok=True)
def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")
    temp.replace(path)
for (cfg, filename), check in checks.items():
    write(args.out / "checks" / cfg / filename, check)
write(args.out / "runs_parsed.json", all_runs)
write(args.out / "pairs.json", pairing)
write(args.out / "protocol.json", dict(**platform, dates=[min(dates), max(dates)], gpu=gpu,
      drivers=sorted({p["driver"] for p in pairing}), pairs=len(pairing), timed_runs=len(all_runs),
      solution_checks=len(checks), culorads_version=env["culorads_version"],
      checker_sha256=hashlib.sha256((root / "tools/dimacs_check.py").read_bytes()).hexdigest()))
print(f"{len(pairing)} paired comparisons, {len(all_runs)} runs, {len(checks)} checks")
