#!/usr/bin/env node
// Checks that the statistics the website shows equal the validated result files. Independent of the site's code: it
// recomputes from the raw sources (the analysis JSON, the per-run CSV, the checked BRISK samples) and compares with
// data/*.json, and it recomputes the dashboard's summary for every selection with the same rules.
// Run from website/: `npm run verify:data`. Exit 1 on any mismatch.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.resolve(WEB, "..");
// (the analysis of results/plato75_paired: the fixed cuSKY build's runs and cuLoRADS 1.1.0's, checked with the exact-sum checker; see export-data.mjs)
const A = JSON.parse(fs.readFileSync(path.join(ROOT, "results/plato75_paired/analysis/plato75_analysis.json"), "utf8"));
const W = JSON.parse(fs.readFileSync(path.join(WEB, "data/plato75.json"), "utf8"));
const H = JSON.parse(fs.readFileSync(path.join(WEB, "data/brisk75.json"), "utf8"));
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
for (const [f, txt] of [["plato75.json", JSON.stringify(W)], ["brisk75.json", JSON.stringify(H)], ["structured75.json", fs.readFileSync(path.join(WEB, "data/structured75.json"), "utf8")]])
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
// 5. Select the middle measured run independently, then check the paired BRISK tables.
const pairs = JSON.parse(fs.readFileSync(path.join(ROOT, H.source.runs.file), "utf8"));
eq("BRISK pair count", pairs.length, 150);
for (const tol of ["1e-8", "1e-6"]) {
  const { rows, summary } = H.settings[tol];
  const sourceRows = pairs.filter((p) => p.tolerance === tol);
  eq(`BRISK ${tol} coverage`, [...new Set(sourceRows.map((p) => p.instance))].sort().join(), W.instances.map((i) => i.instance).sort().join());
  for (const solver of ["brisk", "cusky"]) {
    const times = [];
    let passed = 0;
    for (const pair of sourceRows) {
      const row = rows.find((r) => r.instance === pair.instance)[solver];
      const samples = pair.runs.filter((r) => r.solver === solver).sort((a, b) => a.wall_s - b.wall_s || a.repeat - b.repeat);
      const mid = samples[Math.floor(samples.length / 2)];
      const error = mid.check ? Math.max(...mid.check.dimacs.map(Math.abs)) : null;
      const stamp = `${tol} ${pair.instance} ${solver}`;
      eq(`${stamp} time`, row.time, mid.wall_s); eq(`${stamp} reported time`, row.reported, mid.solver_time_s);
      eq(`${stamp} status`, row.status, mid.status); eq(`${stamp} iterations`, row.iters, mid.iterations);
      eq(`${stamp} repeats`, row.runs, samples.length); eq(`${stamp} error`, row.err, error);
      const qualified = !mid.time_limit_hit && error !== null && error <= Number(tol);
      eq(`${stamp} qualified`, row.qualified, qualified);
      times.push(mid.wall_s); passed += Number(qualified);
    }
    eq(`BRISK ${tol} ${solver} total`, summary.sum[solver], times.reduce((a, b) => a + b, 0));
    eq(`BRISK ${tol} ${solver} SGM`, summary.sgm[solver], sgm(times));
    eq(`BRISK ${tol} ${solver} accuracy count`, summary.qualified[solver], passed);
  }
  eq(`BRISK ${tol} status agreement`, summary.sameStatus, rows.filter((r) => r.brisk.status === r.cusky.status).length);
}
eq("download brisk75.json = site data", JSON.stringify(JSON.parse(fs.readFileSync(path.join(WEB, "public/data/brisk75.json"), "utf8"))), JSON.stringify(H));
// The README is GitHub's homepage. Compare both headline tables with the benchmark export.
const readme = fs.readFileSync(path.join(ROOT, "README.md"), "utf8");
const row = (label) => readme.split("\n").find((line) => line.startsWith("| " + label + " |")) || "";
const defaults = W.views.A.sgm;
eq("GitHub homepage: cuLoRADS default scores", row("PLATO-style SGM₁₀ at each solver's default, end to end (sum / node3)"),
  `| PLATO-style SGM₁₀ at each solver's default, end to end (sum / node3) | **${defaults.cusky.toFixed(2)} / ${A.views.A.cusky_sgm10.toFixed(2)} s** | ${defaults.culorads.toFixed(2)} / ${A.views.A.culorads_sgm10.toFixed(2)} s |`);
for (const [tol, st] of Object.entries(H.settings)) {
  const { sum, sgm, qualified, sameStatus } = st.summary;
  eq(`GitHub homepage: BRISK ${tol} scores`, row(tol),
    `| ${tol} | ${sum.brisk.toFixed(1)} / ${sgm.brisk.toFixed(2)} | ${sum.cusky.toFixed(1)} / ${sgm.cusky.toFixed(2)} | ${(sum.brisk / sum.cusky).toFixed(2)}× / ${(sgm.brisk / sgm.cusky).toFixed(2)}× | ${qualified.brisk} / ${qualified.cusky} | ${sameStatus}/75 |`);
}
// 6. the downloads are the exported data
const pubJson = JSON.parse(fs.readFileSync(path.join(WEB, "public/data/plato75.json"), "utf8"));
eq("download plato75.json = site data", JSON.stringify(pubJson), JSON.stringify(W));
console.log(`verify-data: ${n} checks, ${bad} mismatches`);
process.exit(bad ? 1 : 0);
