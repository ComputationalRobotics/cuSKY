#!/usr/bin/env node
// Checks that the statistics the website shows equal the validated result files. Independent of the site's code: it
// recomputes from the raw sources (the analysis JSON, the per-run CSV, the checked BRISK samples) and compares with
// data/*.json, and it recomputes the dashboard's summary for every selection with the same rules.
// Run from website/: `npm run verify:data`. Exit 1 on any mismatch.
import fs from "node:fs";
import crypto from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.resolve(WEB, "..");
// (the analysis of results/plato75_release: the fixed cuSKY build's runs and cuLoRADS 1.1.0's, checked with the exact-sum checker; see export-data.mjs)
const A = JSON.parse(fs.readFileSync(path.join(ROOT, "results/plato75_release/analysis/plato75_analysis.json"), "utf8"));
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
eq("primary cuSKY configuration uses the default tolerance", W.views.A.configs.cusky, "S4");
for (const i of W.instances) {
  for (const key of ["raw", "reportedRaw", "err", "runs", "mem"])
    eq(i.instance + " default = explicit 1e-4 " + key, i.cells.A.cusky[key], i.cells.B.cusky[key]);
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
const sourceJson = f => JSON.parse(fs.readFileSync(path.join(ROOT, f), "utf8"));
const pairs = sourceJson("results/brisk75_paired/runs.json");
const currentRuns = sourceJson("results/plato75_release/runs_parsed.json");
const briskDownload = sourceJson("website/public/data/brisk75_runs.json");
eq("Downloaded comparison count", briskDownload.length, pairs.length);
for (const [file, meta] of Object.entries(H.source)) {
  eq(file + " source digest", crypto.createHash("sha256").update(fs.readFileSync(path.join(ROOT, meta.file))).digest("hex"), meta.sha256);
}
eq("BRISK pair count", pairs.length, 225);
for (const tol of ["1e-4", "1e-6", "1e-8"]) {
  const { rows, summary } = H.settings[tol];
  const sourceRows = pairs.filter((p) => p.tolerance === tol);
  eq(`BRISK ${tol} coverage`, [...new Set(sourceRows.map((p) => p.instance))].sort().join(), W.instances.map((i) => i.instance).sort().join());
  for (const solver of ["brisk", "cusky"]) {
    const times = [];
    let passed = 0;
    for (const pair of sourceRows) {
      const row = rows.find((r) => r.instance === pair.instance)[solver];
      const exported = briskDownload.find(r => r.instance === pair.instance && r.tolerance === tol);
      const config = { "1e-4": "S4", "1e-6": "S6", "1e-8": "S8D" }[tol];
      const gpu = solver === "cusky";
      const samples = gpu ? currentRuns.filter(r => r.instance === pair.instance && r.config === config)
                          : pair.runs.filter(r => r.solver === "brisk");
      const time = r => gpu ? r.inner_wall_s : r.wall_s;
      samples.sort((a, b) => time(a) - time(b) || String(a.repeat).localeCompare(String(b.repeat)));
      const mid = samples[Math.floor(samples.length / 2)];
      const check = gpu ? sourceJson(`results/plato75_release/checks/${config}/${pair.instance}.json`) : mid.check;
      const error = check ? Math.max(...check.dimacs.map(Math.abs)) : null;
      const stamp = `${tol} ${pair.instance} ${solver}`;
      eq(stamp + " matched input", exported.input_sha256, pair.input_sha256);
      eq(stamp + " binary", exported.binary_sha256[solver], H.audit.binarySha256[solver]);
      if (check) eq(stamp + " checked input", check.problem_sha256, pair.input_sha256);
      const downloaded = exported.runs.filter(r => r.solver === solver);
      eq(stamp + " downloaded count", downloaded.length, samples.length);
      for (const sample of samples) {
        const repeat = gpu ? Number(sample.repeat.slice(1)) : sample.repeat;
        const saved = downloaded.find(r => r.repeat === repeat);
        const attachedCheck = gpu ? (repeat === 1 ? { problem_sha256: check.problem_sha256, dimacs: check.dimacs, max_abs_dimacs: error } : null) : sample.check;
        const expected = gpu ? { ...sample, repeat, check: attachedCheck } : sample;
        eq(stamp + " original sample " + repeat, JSON.stringify(saved), JSON.stringify(expected));
      }
      eq(`${stamp} time`, row.time, time(mid)); eq(`${stamp} reported time`, row.reported, mid.solver_time_s);
      eq(`${stamp} status`, row.status, mid.status); eq(`${stamp} iterations`, row.iters, mid.iterations);
      eq(`${stamp} repeats`, row.runs, samples.length); eq(`${stamp} error`, row.err, error);
      const eligible = r => !r.time_limit_hit && error !== null && error <= Number(tol);
      const qualified = gpu ? samples.filter(r => eligible(r) && [0, 10, 13, 14, 15].includes(r.exit) && r.wall_s < 4499).length > samples.length / 2 : eligible(mid);
      eq(`${stamp} qualified`, row.qualified, qualified);
      times.push(time(mid)); passed += Number(qualified);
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
const structured = JSON.parse(fs.readFileSync(path.join(WEB, "data/structured75.json"), "utf8"));
const protocol = JSON.parse(fs.readFileSync(path.join(ROOT, "results/plato75_release/protocol.json"), "utf8"));
const websiteReadme = fs.readFileSync(path.join(WEB, "README.md"), "utf8");
// Independently reconstruct both series from timings and the saved-X/y checks.
const releaseDir = path.join(ROOT, "results/plato75_release");
for (const [side, directory, checkFolder] of [
  ["baseline", "plato75_refresh", "previous_checks"], ["fixed", "plato75_release", "checks"],
]) {
  const measured = JSON.parse(fs.readFileSync(path.join(ROOT, "results", directory, "runs_parsed.json"), "utf8"));
  for (const [tol, config] of Object.entries({ "1e-4": "S4", "1e-6": "S6", "1e-8": "S8D" })) {
    const times = [], scores = [];
    let passed = 0;
    for (const { instance } of W.instances) {
      const runs = measured.filter(row => row.instance === instance && row.config === config);
      const check = JSON.parse(fs.readFileSync(path.join(releaseDir, checkFolder, config, instance + ".json"), "utf8"));
      const error = check.valid ? Math.max(...check.dimacs.map(Math.abs)) : Infinity;
      const med = values => values.sort((a, b) => a - b)[Math.floor(values.length / 2)];
      const flags = runs.map(r => Number(error <= Number(tol) && !r.time_limit_hit && r.wall_s < 4499 && [0, 10, 13, 14, 15].includes(r.exit)));
      const accepted = flags.reduce((a, b) => a + b, 0) > runs.length / 2;
      passed += Number(accepted);
      times.push(med(runs.map(r => r.inner_wall_s)));
      scores.push(med(runs.map((r, i) => flags[i] ? r.inner_wall_s : 10800)));
    }
    const stats = W.releaseComparison[tol][side];
    eq(side + tol + " checker verdicts", stats.ok, passed);
    eq(side + tol + " raw SGM", stats.raw_sgm, sgm(times));
    eq(side + tol + " scored SGM", stats.scored_sgm, sgm(scores));
    eq(side + tol + " total", stats.total, times.reduce((a, b) => a + b, 0));
  }
}
const release = W.releaseComparison[protocol.cusky_default_tolerance];
const previousProtocol = JSON.parse(fs.readFileSync(path.join(ROOT, "results/plato75_refresh/protocol.json"), "utf8"));
for (const [label, seconds, passed] of [
  ["Previous direct IPM", release.baseline.raw_sgm, release.baseline.ok],
  ["Release direct IPM", release.fixed.raw_sgm, release.fixed.ok],
]) {
  const expected = `| ${label} | ${protocol.cusky_default_tolerance} | **${seconds.toFixed(2)} s** | ${passed}/${W.instances.length} |`;
  eq(`website README: ${label}`, websiteReadme.split("\n").filter(line => line.startsWith(`| ${label} |`)).join("\n"), expected);
}
eq("Structured A/B uses the archived paired binary", structured.build.sha256, previousProtocol.binary_sha256);
eq("BRISK comparison uses the release cuSKY binary", H.audit.binarySha256.cusky, protocol.binary_sha256);
eq("BRISK comparison uses the CPU reference binary", H.audit.binarySha256.brisk, pairs[0].binary_sha256.brisk);
for (const [tol, { summary }] of Object.entries(H.settings)) {
  eq(tol + " cuSKY time against release SGM", summary.sgm.cusky, W.releaseComparison[tol].fixed.raw_sgm);
  eq(tol + " cuSKY total against release total", summary.sum.cusky, W.releaseComparison[tol].fixed.total);
  eq(tol + " cuSKY count against release count", summary.qualified.cusky, W.releaseComparison[tol].fixed.ok);
}
eq("Structured inputs", structured.instances.length, 75);
for (const tol of ["S4", "S6", "S8"]) for (const arm of ["A", "B"]) {
  const cells = structured.instances.map(i => i.cells[tol][arm]);
  const row = structured.summary.find(r => r.arm === arm && r.tol === tol);
  eq(tol + arm + " completed", cells.filter(c => c.attempted).length, 75);
  eq(tol + arm + " qualified", cells.filter(c => c.qualified).length, row.qualified);
}
for (const line of fs.readFileSync(path.join(WEB, "public/data/SHA256SUMS"), "utf8").trim().split("\n")) {
  const [checksum, name] = line.split("  ");
  eq(name + " SHA-256", crypto.createHash("sha256").update(fs.readFileSync(path.join(WEB, "public/data", name))).digest("hex"), checksum);
}
eq("GitHub homepage omits the standalone default-time headline", readme.includes("Time to solve at the cuSKY default"), false);
console.log(`verify-data: ${n} checks, ${bad} mismatches`);
process.exit(bad ? 1 : 0);
