#!/usr/bin/env python3
"""Assembles results/random_pop/REPORT_RANDOM_POP.md from the hand-written text bench/random_pop/report_template.md and
the generated tables results/random_pop/report_tables.md (report_tables.py): every placeholder {{T<id>}} in the template is
replaced by the body of section "### T<id>." (its heading dropped), so no table number is transcribed by hand.
usage: assemble_report.py"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, "..", ".."))
RES = os.path.join(R, "results", "random_pop")
tab = open(os.path.join(RES, "report_tables.md")).read()
sec = {}
for m in re.finditer(r"^### (T[0-9a-z-]+)\. (.*?)$\n(.*?)(?=^### T|\Z)", tab, re.M | re.S):
    sec[m.group(1)] = m.group(3).strip("\n")
tpl = open(os.path.join(HERE, "report_template.md")).read()
missing = sorted(set(re.findall(r"\{\{(T[0-9a-z-]+)\}\}", tpl)) - set(sec))
if missing: sys.exit(f"assemble_report: no generated section for {missing}")
out = re.sub(r"\{\{(T[0-9a-z-]+)\}\}", lambda m: sec[m.group(1)], tpl)
open(os.path.join(RES, "REPORT_RANDOM_POP.md"), "w").write(out)
print(f"assemble_report: {len(out.splitlines())} lines, {len(re.findall(r'{{T', tpl))} tables -> {os.path.join(RES, 'REPORT_RANDOM_POP.md')}")
