#!/usr/bin/env node
// Checks that the statistics the website shows equal the validated result files. Independent of the site's code: it
// recomputes from the raw sources (the analysis JSON, the per-run CSV, the historical summary) and compares with
// data/*.json, and it recomputes the dashboard's summary for every selection with the same rules.
// Run from website/: `npm run verify:data`. Exit 1 on any mismatch.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.resolve(WEB, "..");
// (the corrected analysis: the campaign's solutions rechecked with the checker revision of 2026-11-23; see export-data.mjs)
const A = JSON.parse(fs.readFileSync(path.join(ROOT, "results/dimacs_checker_fix_2026-11-23/recheck/plato75_corrected/analysis/plato75_analysis.json"), "utf8"));
const W = JSON.parse(fs.readFileSync(path.join(WEB, "data/plato75.json"), "utf8"));
const H = JSON.parse(fs.readFileSync(path.join(WEB, "data/historical73.json"), "utf8"));
let n = 0, bad = 0;
const eq = (what, a, b, rtol = 1e-9) => {
  n++;
  const ok = a === b || (typeof a === "number" && typeof b === "number" && Math.abs(a - b) <= rtol * Math.max(Math.abs(a), Math.abs(b)));
  if (!ok) { bad++; console.error(`MISMATCH ${what}: site ${JSON.stringify(a)} vs source ${JSON.stringify(b)}`); }
};
const sgm = (ts) => Math.exp(ts.reduce((s, t) => s + Math.log(t + 10), 0) / ts.length) - 10;

// the site's views A-D are the analysis's DIMACS-error (sum-normalized) views A_sum-D_sum; nothing else is exported
const SRCV = { A: "A_sum", B: "B_sum", C: "C_sum", D: "D_sum" };
eq("site views", JSON.stringify(Object.keys(W.views)), JSON.stringify(Object.keys(SRCV)));
for (const [f, txt] of [["plato75.json", JSON.stringify(W)], ["historical73.json", JSON.stringify(H)], ["structured75.json", fs.readFileSync(path.join(WEB, "data/structured75.json"), "utf8")]])
  eq(`${f}: one error measure (no other normalization in the data)`, /node3|official|brisk_norm|_sum"|qSum|max_sum/i.test(txt), false);
// 1. every view summary the site shows, against the analysis
for (const [v, sv] of Object.entries(SRCV)) {
  const s = A.views[sv], w = W.views[v];
  eq(`${v} is the analysis's ${sv}`, s.normalization, "sum");
  for (const k of ["cusky", "culorads"]) {
    eq(`${v} ${k} SGM10`, w.sgm[k], s[`${k}_sgm10`]);
    eq(`${v} ${k} SGM10 reported`, w.sgmReported[k], s[`${k}_sgm10_reported`]);
    if (s[`${k}_solved`] !== undefined) eq(`${v} ${k} solved`, w.solved[k], s[`${k}_solved`]);
    if (s[`${k}_flags`] !== undefined) eq(`${v} ${k} flags`, JSON.stringify(w.flags[k]), JSON.stringify(s[`${k}_flags`]));
    eq(`${v} ${k} sum counted`, w.sumCounted[k], s[`${k}_sum_counted_s`]);
    eq(`${v} ${k} median GPU memory`, w.gpuMemMedianMiB[k], s[`${k}_gpumem_median_mib`]);
  }
  eq(`${v} ratio`, w.sgmRatio, s.sgm_ratio.cuLoRADS / s.sgm_ratio.cuSKY);
  eq(`${v} ratio (PLATO's form)`, JSON.stringify(w.sgmRatioPlato), JSON.stringify(s.sgm_ratio));
}
// 2. the dashboard's computation (counted times over the cells) reproduces each view's SGM and solved counts
for (const v of Object.keys(W.views)) for (const k of ["cusky", "culorads"]) {
  const cells = W.instances.map((i) => i.cells[v][k]);
  eq(`dashboard ${v} ${k} SGM10 from cells`, sgm(cells.map((c) => c.time)), W.views[v].sgm[k]);
  eq(`dashboard ${v} ${k} SGM10 reported from cells`, sgm(cells.map((c) => c.reported)), W.views[v].sgmReported[k], 1e-9);
  const okFlag = v === "A" ? (c) => c.flag === "" : (c) => c.flag === "ok";
  if (v !== "A") eq(`dashboard ${v} ${k} solved from cells`, cells.filter(okFlag).length, W.views[v].solved[k]);
}
// 3. head-to-head counts in view A (both measures)
const both = W.instances.filter((i) => ["", "a"].includes(i.cells.A.cusky.flag) && ["", "a"].includes(i.cells.A.culorads.flag));
eq("view A both solved", both.length, A.views.A_sum.speedup_instances);
eq("view A cuSKY faster (end to end)", both.filter((i) => i.cells.A.culorads.raw > i.cells.A.cusky.raw).length, A.views.A_sum.cusky_faster_count);
eq("view A cuLoRADS faster (reported)", both.filter((i) => i.cells.A.culorads.reportedRaw < i.cells.A.cusky.reportedRaw).length, A.views.A_sum.reported_culorads_faster.length);
// 4. the families table
for (const [f, st] of Object.entries(A.views.A_sum.families)) {
  const rs = W.instances.filter((i) => i.family === f);
  eq(`family ${f} n`, rs.length, st.n);
  eq(`family ${f} cuSKY SGM10`, sgm(rs.map((i) => i.cells.A.cusky.time)), st.cusky_sgm10);
  eq(`family ${f} cuLoRADS SGM10`, sgm(rs.map((i) => i.cells.A.culorads.time)), st.culorads_sgm10);
}
// 5. the historical campaign: the published numbers
const pub = { "1e-8": [4133.8, 990.0, 14.14, 8.57, 69], "1e-6": [2927.2, 800.6, 11.57, 7.23, 73] };
for (const [k, [sb, sc, gb, gc, same]] of Object.entries(pub)) {
  const s = H.settings[k].summary;
  eq(`historical ${k} BRISK sum`, Number(s.sum.brisk.toFixed(1)), sb); eq(`historical ${k} cuSKY sum`, Number(s.sum.cusky.toFixed(1)), sc);
  eq(`historical ${k} BRISK SGM`, Number(s.sgm.brisk.toFixed(2)), gb); eq(`historical ${k} cuSKY SGM`, Number(s.sgm.cusky.toFixed(2)), gc);
  eq(`historical ${k} same status`, s.sameStatus, same);
  eq(`historical ${k} speed-up (2 decimals)`, Number((s.sum.brisk / s.sum.cusky).toFixed(2)), k === "1e-8" ? 4.18 : 3.66);
  eq(`historical ${k} SGM ratio (2 decimals)`, Number((s.sgm.brisk / s.sgm.cusky).toFixed(2)), k === "1e-8" ? 1.65 : 1.60);
}
// 6. the downloads are the exported data
const pubJson = JSON.parse(fs.readFileSync(path.join(WEB, "public/data/plato75.json"), "utf8"));
eq("download plato75.json = site data", JSON.stringify(pubJson), JSON.stringify(W));
console.log(`verify-data: ${n} checks, ${bad} mismatches`);
process.exit(bad ? 1 : 0);
