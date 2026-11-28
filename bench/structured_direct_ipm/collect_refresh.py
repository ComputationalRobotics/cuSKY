"""Validate both arms of every measured PLATO pair before exporting its website data."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
store = Path(os.environ["STRUCT75_DIR"])
out = ROOT / "results/plato75_refresh/structured"
manifest = {m["file"]: m["input_sha256"] for m in json.loads((ROOT / "results/plato75/manifest.json").read_text())}
binary = json.loads((out.parent / "protocol.json").read_text())["binary_sha256"]
checker_hash = hashlib.sha256((ROOT / "tools/dimacs_check.py").read_bytes()).hexdigest()
queue = ROOT / "bench/structured_direct_ipm/queue_plato.txt"
hardware = []
out.mkdir(parents=True, exist_ok=True)
for line in queue.read_text().splitlines():
    configs, name, _ = line.split("|")
    arms = configs.split(",")
    pair = store / "pairs" / (name + "-" + arms[0][-2:]) / "complete"
    h = json.loads((pair / "hardware.json").read_text())
    assert h["binary"] == binary and h["input"] == manifest[name]
    for cfg in arms:
        check = json.loads((store / "checks" / cfg / (name + ".json")).read_text())
        assert check["valid"] and check["problem_sha256"] == manifest[name]
        records = sorted((pair / cfg).glob("r[123]"))
        first_wall = None
        for rep in records:
            lines = (rep / (name + ".meta")).read_text().splitlines()
            device = next(l.split() for l in lines if l.startswith("node "))
            assert device[device.index("gpu") + 1] == h["gpu"].split(", ")[1]
            assert device[device.index("cores") + 1] == ",".join(h["cores"])
            timing = next(l.split() for l in lines if l.startswith("start "))
            if rep.name == "r1":
                first_wall = float(timing[timing.index("wall") + 1])
        assert len(records) == (3 if first_wall < 60 else 1)
    hardware.append(dict(name=name, tolerance=arms[0][-2:], order=arms, **h))
assert len(hardware) == len({(h["name"], h["tolerance"]) for h in hardware}) == 225
env = dict(os.environ, SDIPM_QUEUES="plato=" + str(queue), SDIPM_RUNS=str(store / "runs"), SDIPM_CHECKS=str(store / "checks"))
with TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, ROOT / "bench/structured_direct_ipm/analyze.py"], env=dict(env, SDIPM_OUT=tmp), check=True)
    source = Path(tmp)
    for file in source.glob("*.csv"):
        with file.open(newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            fields = reader.fieldnames
        for r in rows:
            if "input" in r:
                r["input"] = Path(r["input"]).name
            if "checker_sha256" in r:
                r["checker_sha256"] = checker_hash
        with (out / file.name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    summary = json.loads((source / "summary.json").read_text())
    assert len(summary["summary"]) == 6 and all(r["attempted"] == 75 and r["missing"] == 0 for r in summary["summary"])
    summary["checker_sha256"] = checker_hash
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
(out / "builds.json").write_text(json.dumps({"campaign_build": {"tag": "4dbce0a1", "sha256": binary},
                                             "checker_sha256": checker_hash}, indent=1) + "\n")
(out / "pairs.json").write_text(json.dumps(hardware, indent=1) + "\n")
