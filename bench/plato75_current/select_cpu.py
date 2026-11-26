"""Freeze the faster pilot platform and order the 300 production pairs by prior runtime."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scratch", type=Path)
parser.add_argument("pilots", nargs="+")
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
pilots = []
keys = None
for job in args.pilots:
    folder = args.scratch / "pilot" / job
    platform = json.loads((folder / "platform.json").read_text())
    runs = json.loads((folder / "complete.json").read_text())
    times = {(r["config"], r["instance"]): r["inner_wall_s"] for r in runs}
    assert all(r["exit"] in (0, 10, 13, 14) and not r["time_limit_hit"] for r in runs)
    assert len(runs) == len(times) == 6 and (keys is None or keys == times.keys())
    keys = times.keys()
    pilots.append(dict(cpu=platform["cpu"], job=job, binary_sha256=platform["binary_sha256"],
                       seconds={f"{c}/{n}": t for (c, n), t in sorted(times.items())},
                       geometric_mean_s=math.exp(statistics.mean(math.log(t) for t in times.values()))))
assert len({p["cpu"] for p in pilots}) == len(pilots) >= 2
assert len({p["binary_sha256"] for p in pilots}) == 1
best = min(pilots, key=lambda p: p["geometric_mean_s"])
metadata = dict(cpu=best["cpu"], binary_sha256=best["binary_sha256"], pilots=pilots,
                rule="Lowest geometric mean of six end-to-end process times, equal weight for each solver and input.")
prior = root / "results/plato75_current/analysis/plato75_per_instance.csv"
queue = []
with prior.open() as f:
    for row in csv.DictReader(f):
        for i, view in enumerate("ABCD"):
            seconds = sum(float(row[f"{view}_{k}_raw_time"]) for k in ("cusky", "culorads"))
            queue.append((seconds, row["instance"], i))
assert len(set((n, i) for _, n, i in queue)) == 300
for filename, value in (("platform.json", metadata), ("queue.json", [[n, i] for _, n, i in sorted(queue, reverse=True)])):
    p = args.scratch / filename
    with p.open("x") as f:
        json.dump(value, f, indent=1)
print(json.dumps(metadata, indent=1))
