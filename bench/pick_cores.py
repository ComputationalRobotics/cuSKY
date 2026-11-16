#!/usr/bin/env python3
"""Prints n CPUs of this process's allowed set, preferring the NUMA node of CUDA device d (from sysfs), as a taskset
list; also prints the choice on stderr. usage: pick_cores.py <n> [device index]"""
import os, subprocess, sys
n = int(sys.argv[1]); dev = int(sys.argv[2]) if len(sys.argv) > 2 else 0
allowed = sorted(os.sched_getaffinity(0))
node = -1
try:
    bus = subprocess.run(["nvidia-smi", "-i", str(dev), "--query-gpu=pci.bus_id", "--format=csv,noheader"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True).stdout.strip()
    bus = bus.lower()
    if bus.startswith("00000000:"): bus = "0000:" + bus[9:]
    node = int(open(f"/sys/bus/pci/devices/{bus}/numa_node").read())
except Exception as e:
    print(f"pick_cores: no NUMA node for device {dev} ({e})", file=sys.stderr)
def cpus_of(nd):
    out = set()
    for part in open(f"/sys/devices/system/node/node{nd}/cpulist").read().strip().split(","):
        a, _, b = part.partition("-"); out.update(range(int(a), int(b or a) + 1))
    return out
local = [c for c in allowed if node >= 0 and c in cpus_of(node)]
pick = (local + [c for c in allowed if c not in local])[:n]
print(f"pick_cores: device {dev} on NUMA node {node}; {len(local)} of {len(allowed)} allowed CPUs local; using {pick}", file=sys.stderr)
print(",".join(map(str, pick)))
