#!/usr/bin/env node
// Converts the validated benchmark outputs into the website's data files. Run from website/: `npm run data`.
//
// The DIMACS error on this site (2026-11-24) is the checker's default: max_j |err_j| of the six DIMACS errors with
// 1 + sum_i |b_i| (err1, err2) and 1 + sum_ij |C_ij| (err3, err4), Z = C - A*(y), recomputed from the original data
// (tools/dimacs_check.py). Only results judged by it are exported.
//
// Sources (read-only; paths relative to the repository root). The 75-instance numbers come from results/plato75_release
// (bench/plato75_current/analyze_pairs.sh): the refreshed cuSKY runs and the cuLoRADS reference used the same CPU and GPU models.
// The website's A-D views are the analysis's sum-normalized A_sum-D_sum views.
//   results/plato75_release/analysis/plato75_analysis.json       the 75-instance analysis
//   results/plato75_release/analysis/plato75_runs.csv            every timed run with its check
//   results/plato75_release/err6_in_cone/plato75_analysis.json   the err6 sensitivity
//   results/plato75_refresh/structured/cells.csv, summary.json   the structured Direct-IPM A/B campaign: PLATO75 rows ONLY
//   results/brisk75_paired/{summary,runs}.json         CPU BRISK measurements
//   results/plato75_release/{runs_parsed.json,checks}  cuSKY measurements for the BRISK comparison
// Outputs:
//   data/plato75.json, data/brisk75.json          read by the pages (one source for every number on the site)
//   public/data/*.json, public/data/*.csv, public/data/SHA256SUMS   the downloads offered on the site
//
// Every per-instance cell is derived here from the per-run records by the protocol's rule (bench/plato75/scoring.py,
// analyze.py: the median run by counted time; view A: PLATO's flags from the DIMACS error; views B-D: solved iff the run
// ended normally within the limit and its DIMACS error <= the threshold; GPU memory and RSS the largest over the runs).
// The derived view-A cells must equal the analysis's A_sum cells, the derived B-D cells must reproduce the analysis's
// B_sum-D_sum summaries, and the memory of every cell must equal the analysis's record of the same runs; otherwise the
// script stops.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, "..");
const ROOT = path.resolve(WEB, "..");
const P75 = path.join(ROOT, "results/plato75");
const COR = path.join(ROOT, "results/plato75_release");
const previous = path.join(ROOT, "results/plato75_refresh");
const previousProtocol = JSON.parse(fs.readFileSync(path.join(previous, "protocol.json"), "utf8"));
const protocol = JSON.parse(fs.readFileSync(path.join(COR, "protocol.json"), "utf8"));
const SRC = {
  protocol: path.join(COR, "protocol.json"),
  analysis: path.join(COR, "analysis/plato75_analysis.json"),
  runs: path.join(COR, "analysis/plato75_runs.csv"),
  err6: path.join(COR, "err6_in_cone/plato75_analysis.json"),
  brisk: path.join(ROOT, "results/brisk75_paired/summary.json"),
  briskRuns: path.join(ROOT, "results/brisk75_paired/runs.json"),
};
const PENALTY = 10800, SHIFT = 10, WALL_LIMIT = 4500;

const sha256 = (f) => crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const rel = (f) => path.relative(ROOT, f);
function fail(msg) { console.error("export-data: " + msg); process.exit(1); }
function sgm(ts) {
  if (!ts.length) return null;
  let s = 0; for (const t of ts) { if (!(t >= 0) || !Number.isFinite(t)) fail(`invalid time ${t}`); s += Math.log(t + SHIFT); }
  return Math.exp(s / ts.length) - SHIFT;
}
function close(a, b, rtol = 1e-9) { return a === b || (a != null && b != null && Math.abs(a - b) <= rtol * Math.max(Math.abs(a), Math.abs(b), 1e-300)); }
function parseCSV(text) {
  const rows = []; let row = [], field = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { field += '"'; i++; } else q = false; } else field += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(field); field = ""; }
    else if (c === "\n") { row.push(field); rows.push(row); row = []; field = ""; }
    else if (c !== "\r") field += c;
  }
  if (field.length || row.length) { row.push(field); rows.push(row); }
  const head = rows.shift();
  return rows.filter((r) => r.length === head.length).map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}
const num = (s) => (s === "" || s == null || s === "None" ? null : Number(s));
const round = (x, d = 6) => (x == null || !Number.isFinite(x) ? x : Number(x.toPrecision(d)));

// ------------------------------------------------------------------------------------------------- 75 instances
const A = JSON.parse(fs.readFileSync(SRC.analysis, "utf8"));
const E6 = JSON.parse(fs.readFileSync(SRC.err6, "utf8"));
const runs = parseCSV(fs.readFileSync(SRC.runs, "utf8"));

// the site's views: the analysis's sum-normalized views (A_sum-D_sum), named A-D
const VIEWS = {
  A: { src: "A_sum", mem: "A", title: "PLATO-style: each solver's default tolerance", threshold: null, cusky: "S4", culorads: "L5" },
  B: { src: "B_sum", mem: "B", title: "Accuracy-qualified at 1e-4", threshold: 1e-4, cusky: "S4", culorads: "L4" },
  C: { src: "C_sum", mem: "C", title: "Accuracy-qualified at 1e-6", threshold: 1e-6, cusky: "S6", culorads: "L6" },
  D: { src: "D_sum", mem: "D", title: "Accuracy-qualified at 1e-8", threshold: 1e-8, cusky: "S8D", culorads: "L8" },
};
for (const [v, d] of Object.entries(VIEWS)) {
  const s = A.views[d.src];
  if (s.normalization !== "sum" || s.cusky_config !== d.cusky || s.culorads_config !== d.culorads || s.threshold !== d.threshold)
    fail(`view ${v}: the analysis's ${d.src} is ${s.normalization}, ${s.cusky_config}/${s.culorads_config}, ${s.threshold}`);
}
const DIMACS_ERROR = "max_j |err_j| of the six DIMACS errors, err1 and err2 divided by 1 + sum_i |b_i|, err3 and err4 by 1 + sum_ij |C_ij| (the full symmetric matrices), with Z = C - A*(y), recomputed from the original problem data (tools/dimacs_check.py)";
const CONFIGS = {
  S8D: { solver: "cuSKY", tolerance: "1e-8", options: "-tol 1e-8" },
  S4: { solver: "cuSKY", tolerance: "1e-4 (cuSKY default)", options: "(default)" },
  S6: { solver: "cuSKY", tolerance: "1e-6", options: "-tol 1e-6" },
  L5: { solver: "cuLoRADS", tolerance: "1e-5 (cuLoRADS's default, PLATO's setting)", options: "(none)" },
  L4: { solver: "cuLoRADS", tolerance: "1e-4", options: "--phase2Tol 1e-4" },
  L6: { solver: "cuLoRADS", tolerance: "1e-6", options: "--phase2Tol 1e-6" },
  L8: { solver: "cuLoRADS", tolerance: "1e-8", options: "--phase2Tol 1e-8" },
};
const CUSKY_ENV_75 = "OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1";

// the protocol's cell rule, applied to the per-run records
const byCfg = new Map();
for (const r of runs) {
  if (!["r1", "r2", "r3"].includes(r.repeat)) continue;
  const k = r.config + "|" + r.instance; if (!byCfg.has(k)) byCfg.set(k, []); byCfg.get(k).push(r);
}
const timedOut = (r) => r.time_limit_hit === "True" || num(r.wall_s) == null || num(r.wall_s) >= WALL_LIMIT - 1;
function failed(cfg, r) {
  const ex = num(r.exit);
  if (ex == null) return true;
  if (CONFIGS[cfg].solver === "cuSKY") return ![0, 10, 13, 14, 15].includes(ex);
  return ex !== 0 || r.status !== "Problem Solved";
}
// PLATO's flag of one result (bench/plato75/scoring.py plato_flag): "" accurate, a > 1e-4, f > 1e-2 or failed, t time-out
function platoFlag(e, bad, tout) {
  if (tout) return "t";
  if (bad || e == null || !Number.isFinite(e) || e > 1e-2) return "f";
  return e > 1e-4 ? "a" : "";
}
// timekey: "inner_wall_s" (end to end, the primary) or "solver_time_s" (reported); the median run is chosen separately
// for each time measure, as analyze.py's cell() does
function deriveCell(cfg, inst, thr, timekey = "inner_wall_s") {
  const rs = byCfg.get(cfg + "|" + inst) || [];
  if (!rs.length) return null;
  const per = rs.map((r) => {
    const e = r.check_valid === "True" ? num(r.max_dimacs_sum) : null;
    const t = num(r[timekey]) ?? num(r.wall_s);
    let flag, counted;
    if (thr == null) {
      flag = platoFlag(e, failed(cfg, r), timedOut(r)); counted = flag === "f" || flag === "t" ? PENALTY : t;
    } else {
      const ok = !timedOut(r) && !failed(cfg, r) && e != null && Number.isFinite(e) && e <= thr;
      flag = ok ? "ok" : timedOut(r) ? "t" : "unsolved"; counted = ok ? t : PENALTY;
    }
    return { r, e, t, flag, counted };
  });
  per.sort((a, b) => a.counted - b.counted || (a.t ?? 1e18) - (b.t ?? 1e18));
  const m = per[Math.floor(per.length / 2)];
  const mx = (k) => {
    const samples = per.map((x) => num(x.r[k])).filter((value) => value != null);
    return samples.length ? Math.max(...samples) : null;
  };
  return { time: m.counted, raw: m.t, flag: m.flag, err: m.e, mem: mx("gpumem_used_mib"), rssKB: mx("max_rss_kb"), runs: per.length,
           status: m.r.status, iters: num(m.r.iterations), repeat: m.r.repeat };
}

const SOLVERS = { cusky: "cuSKY", culorads: "cuLoRADS" };
let checked = 0;
const instances = A.instances.map((x) => {
  const cells = {};
  for (const [v, d] of Object.entries(VIEWS)) {
    cells[v] = {};
    for (const s of Object.keys(SOLVERS)) {
      const e = deriveCell(d[s], x.instance, d.threshold), r = deriveCell(d[s], x.instance, d.threshold, "solver_time_s");
      if (!e) fail(`no runs: ${x.instance} ${v} ${s}`);
      const c = { time: e.time, raw: e.raw, flag: e.flag, err: e.err, mem: e.mem, rssMiB: e.rssKB == null ? null : round(e.rssKB / 1024, 5), iters: e.iters, runs: e.runs,
                  status: e.status, reported: r.time, reportedRaw: r.raw };
      // the largest memory over the runs does not depend on the normalization: the analysis's record of the same runs
      if (!close(c.mem, x[`${d.mem}_${s}_gpumem_mib`]) || !close(e.rssKB, x[`${d.mem}_${s}_rss_kb`]))
        fail(`memory differs from the analysis: ${x.instance} ${v} ${s}: ${c.mem} MiB, ${e.rssKB} kB vs ${x[`${d.mem}_${s}_gpumem_mib`]}, ${x[`${d.mem}_${s}_rss_kb`]}`);
      if (d.threshold == null) {      // view A: the analysis's own A_sum cells
        const p = `${d.src}_${s}_`;
        if (c.flag !== x[p + "flag"] || !close(c.time, x[p + "time"]) || !close(c.raw, x[p + "raw_time"]) || !(close(c.err, x[p + "maxerr"]) || (c.err == null && x[p + "maxerr"] == null))
            || c.runs !== x[p + "runs"] || !close(c.reported, x[p + "reported_time"]) || !close(c.reportedRaw, x[p + "reported_raw_time"]))
          fail(`derived cell differs from the analysis: ${x.instance} ${v} ${s}: ${JSON.stringify(c)}`);
        checked++;
      }
      cells[v][s] = c;
    }
  }
  return {
    instance: x.instance, family: x.family, m: x.m, nMax: x.psd_max, nSum: x.psd_sum, blocks: x.psd_blocks, lp: x.lp_size,
    format: x.input_format === "sdpa" ? "SDPA (.dat-s)" : x.input_format === "sedumi" ? "SeDuMi (.mat)" : x.input_format,
    reference: { objective: x.reference_objective_brisk, status: x.reference_status, agreement: x.reference_agreement },
    cells,
  };
});

// the derived cells must reproduce the analysis's view summaries (counts, SGMs over both time measures)
for (const [v, d] of Object.entries(VIEWS)) {
  const s = A.views[d.src];
  for (const k of Object.keys(SOLVERS)) {
    const g = sgm(instances.map((i) => i.cells[v][k].time)), gr = sgm(instances.map((i) => i.cells[v][k].reported));
    if (!close(g, s[`${k}_sgm10`], 1e-9) || !close(gr, s[`${k}_sgm10_reported`], 1e-9)) fail(`${v} ${k}: SGMs ${g}, ${gr} vs the analysis ${s[`${k}_sgm10`]}, ${s[`${k}_sgm10_reported`]}`);
    const flags = {}; for (const i of instances) flags[i.cells[v][k].flag] = (flags[i.cells[v][k].flag] || 0) + 1;
    for (const [fl, n] of Object.entries(s[`${k}_flags`])) if (flags[fl] !== n) fail(`${v} ${k}: ${flags[fl]} cells flagged "${fl}", the analysis ${n}`);
    if (d.threshold != null && flags.ok !== s[`${k}_solved`]) fail(`${v} ${k}: derived solved ${flags.ok} vs the analysis ${s[`${k}_solved`]}`);
    checked++;
  }
}

const pickView = (s, v) => ({
  key: v, title: VIEWS[v].title, threshold: s.threshold,
  configs: { cusky: s.cusky_config, culorads: s.culorads_config },
  sgm: { cusky: s.cusky_sgm10, culorads: s.culorads_sgm10 }, sgmReported: { cusky: s.cusky_sgm10_reported, culorads: s.culorads_sgm10_reported },
  sgmRatio: s.culorads_sgm10 / s.cusky_sgm10, sgmRatioReported: s.culorads_sgm10_reported / s.cusky_sgm10_reported,
  sgmRatioPlato: s.sgm_ratio, winner: s.winner_sgm10,
  solved: { cusky: s.cusky_solved ?? null, culorads: s.culorads_solved ?? null }, flags: { cusky: s.cusky_flags ?? null, culorads: s.culorads_flags ?? null },
  timeouts: { cusky: s.cusky_timeouts, culorads: s.culorads_timeouts },
  sumCounted: { cusky: s.cusky_sum_counted_s, culorads: s.culorads_sum_counted_s }, sumRaw: { cusky: s.cusky_sum_raw_s, culorads: s.culorads_sum_raw_s },
  gpuMemMedianMiB: { cusky: s.cusky_gpumem_median_mib, culorads: s.culorads_gpumem_median_mib }, gpuMemMaxMiB: { cusky: s.cusky_gpumem_max_mib, culorads: s.culorads_gpumem_max_mib },
  fasterCount: { cusky: s.cusky_faster_count, culorads: s.culorads_faster_count }, bothSolved: s.speedup_instances,
  medianSpeedup: s.median_speedup_cusky_over_culorads, onlyCusky: s.only_cusky_solved, onlyCulorads: s.only_culorads_solved, neither: s.neither_solved,
  sgmTimeout3600: s.cusky_sgm10_timeout3600 != null ? { cusky: s.cusky_sgm10_timeout3600, culorads: s.culorads_sgm10_timeout3600 } : null,
  sgmOuter: s.cusky_sgm10_outer != null ? { cusky: s.cusky_sgm10_outer, culorads: s.culorads_sgm10_outer } : null,
  reported: { bothSolved: s.reported_speedup_instances, cuskyFaster: s.reported_cusky_faster_count, culoradsFaster: s.reported_culorads_faster ?? [],
              medianSpeedup: s.reported_median_speedup_cusky_over_culorads },
  families: s.families,
});
const views = Object.fromEntries(Object.keys(VIEWS).map((v) => [v, pickView(A.views[VIEWS[v].src], v)]));
const sens = Object.fromEntries(Object.entries(VIEWS).map(([v, d]) => [v, {
  sgm: { cusky: E6.views[d.src].cusky_sgm10, culorads: E6.views[d.src].culorads_sgm10 },
  solved: { cusky: E6.views[d.src].cusky_solved ?? null, culorads: E6.views[d.src].culorads_solved ?? null },
  flags: { cusky: E6.views[d.src].cusky_flags ?? null, culorads: E6.views[d.src].culorads_flags ?? null },
}]));
// each solver's best configuration per instance (the analysis's oracle), judged by the DIMACS error
const oracle = Object.fromEntries(Object.entries(A.oracle).filter(([k, o]) => o.normalization === "sum").map(([k, o]) => [String(o.threshold),
  { threshold: o.threshold, instances: o.instances, cuSKY_sgm10: o.cuSKY_sgm10, cuLoRADS_sgm10: o.cuLoRADS_sgm10, cuSKY_solved: o.cuSKY_solved, cuLoRADS_solved: o.cuLoRADS_solved }]));
if (Object.keys(oracle).length !== 3) fail(`oracle: ${Object.keys(oracle)}`);

// our cuLoRADS times (H200, L5, the solver's reported time) against PLATO's published B200 times
const PCMP = path.join(COR, "analysis/plato_page_compare.csv");
const pc = parseCSV(fs.readFileSync(PCMP, "utf8")).filter((r) => num(r.plato_culorads_time) >= 1 && num(r.our_L5_reported) != null && num(r.ratio_ours_over_plato) != null);
const pr = pc.map((r) => num(r.ratio_ours_over_plato)).sort((a, b) => a - b);
const q = (p) => { const x = (pr.length - 1) * p, lo = Math.floor(x), hi = Math.ceil(x); return pr[lo] + (pr[hi] - pr[lo]) * (x - lo); };
const platoPage = { instances: pr.length, geomean: Math.exp(pr.reduce((a, r) => a + Math.log(r), 0) / pr.length), median: q(0.5), p10: q(0.1), p90: q(0.9),
                    note: "cuLoRADS's reported solve time at its default (L5) on our H200 over the time PLATO's page lists for cuLoRADS on a B200 (instances with a page time of at least 1 s)" };
if (!pc.length || pc.some((r) => !close(num(r.ratio_ours_over_plato), num(r.our_L5_reported) / num(r.plato_culorads_time))))
  fail("PLATO page ratios disagree with the reported times");
SRC.pagecmp = PCMP;

const plato75 = {
  experiment: "plato75",
  title: "cuSKY vs cuLoRADS 1.1.0 on the 75 PLATO sparse-SDP instances",
  releaseComparison: JSON.parse(fs.readFileSync(path.join(COR, "comparison.json"), "utf8")),
  hardware: { gpu: `${protocol.gpu} (141 GB), CUDA 12.9.1`, host: `${protocol.cpu}, 12 pinned CPU cores per run in separate allocations`, nodes: Object.keys(A.audits.nodes).length },
  solvers: {
    cusky: { name: "cuSKY", build: `cuSKY ${protocol.solver_revision.slice(0, 8)} (binary SHA-256 ${protocol.binary_sha256})`, environment: CUSKY_ENV_75 },
    culorads: { name: "cuLoRADS 1.1.0", build: "the released Linux x86-64 binary, in an Ubuntu 22.04 container" },
  },
  rules: {
    shift: SHIFT, penalty: PENALTY, solverTimeLimit: 3600, wallLimit: WALL_LIMIT, repeatBelowS: 60,
    cell: "the median run: of three runs when the first took under 60 s, otherwise the single run",
    flags: { "": "accurate (DIMACS error <= 1e-4)", a: "DIMACS error > 1e-4: counts its time", f: "DIMACS error > 1e-2 or a failed run: 10,800 s", t: "time-out: 10,800 s" },
    dimacsError: DIMACS_ERROR,
  },
  configs: CONFIGS, views, sensitivityErr6InCone: sens, platoPage,
  oracle, breakdown: A.cusky_breakdown,
  audits: { gpuHours: A.audits.gpu_hours_by_solver, determinismMismatches: A.audits.cusky_determinism_mismatches, dualScale: A.audits.culorads_dual_scale_consistency, runsPerConfig: A.audits.runs_per_config },
  instances,
  source: Object.fromEntries(["protocol", "analysis", "runs", "err6", "pagecmp"].map((k) => [k, { file: rel(SRC[k]), sha256: sha256(SRC[k]) }])),
  checks: { derivedCellsMatchingAnalysis: checked, note: "cells derived from the runs: view A equal to the analysis's cells, views B-D reproducing its summaries; every cell's memory equal to its record" },
};

// Match the CPU and GPU measurements by input and requested tolerance.
const readJSON = file => JSON.parse(fs.readFileSync(file, "utf8"));
const releaseRunsFile = path.join(COR, "runs_parsed.json");
const releaseRuns = readJSON(releaseRunsFile);
const cpuSummary = readJSON(SRC.brisk);
const cpuRecords = readJSON(SRC.briskRuns);
const briskDownloads = [];
const settings = {};
const briskSha = cpuSummary.audit.binarySha256.brisk;
const configByTol = { "1e-4": "S4", "1e-6": "S6", "1e-8": "S8D" };
for (const [tol, config] of Object.entries(configByTol)) {
  const { label, option, rows: cpuRows } = cpuSummary.settings[tol];
  const rows = [];
  for (const { instance, family, brisk } of cpuRows) {
    const cpu = cpuRecords.find(r => r.instance === instance && r.tolerance === tol);
    const samples = releaseRuns.filter(r => r.instance === instance && r.config === config);
    const first = samples.find(r => r.repeat === "r1");
    const check = readJSON(path.join(COR, "checks", config, instance + ".json"));
    if (!cpu || !first || !check.valid || cpu.binary_sha256.brisk !== briskSha ||
        check.problem_sha256 !== cpu.input_sha256 || samples.some(r => r.input_sha256 !== cpu.input_sha256) ||
        samples.length !== (first.inner_wall_s < 60 ? 3 : 1)) fail("Invalid comparison records: " + instance + " " + tol);
    const timings = [...samples].sort((a, b) => a.inner_wall_s - b.inner_wall_s || a.repeat.localeCompare(b.repeat));
    const middle = timings[Math.floor(timings.length / 2)];
    const err = check.max_abs_dimacs;
    const accepted = samples.filter(r => err <= Number(tol) && !r.time_limit_hit && r.wall_s < 4499 && [0, 10, 13, 14, 15].includes(r.exit));
    const cusky = { time: middle.inner_wall_s, reported: middle.solver_time_s, status: middle.status, err,
      iters: middle.iterations, runs: samples.length, qualified: accepted.length > samples.length / 2 };
    rows.push({ instance, family, brisk, cusky });

    const { job, node, cpu: cpuModel, cores, physical_cores } = cpu;
    const briskSamples = cpu.runs.filter(r => r.solver === "brisk");
    const checked = { problem_sha256: check.problem_sha256, dimacs: check.dimacs, max_abs_dimacs: err };
    briskDownloads.push({ instance, tolerance: tol, input_sha256: cpu.input_sha256,
      binary_sha256: { brisk: briskSha, cusky: protocol.binary_sha256 },
      brisk_hardware: { job, node, cpu: cpuModel, cores, physical_cores },
      cusky_hardware: { cpu: protocol.cpu, gpu: protocol.gpu, cpu_cores_per_run: protocol.cpu_cores_per_run },
      runs: [...briskSamples, ...samples.map(r => ({ ...r, repeat: Number(r.repeat.slice(1)), check: r === first ? checked : null }))] });
  }
  if (rows.length !== 75 || new Set(rows.map(r => r.instance)).size !== 75) fail("Incomplete BRISK view at " + tol);
  const summary = { sum: {}, sgm: {}, status: {}, qualified: {}, sameStatus: rows.filter(r => r.brisk.status === r.cusky.status).length };
  for (const solver of ["brisk", "cusky"]) {
    const cells = rows.map(r => r[solver]);
    const times = cells.map(c => c.time);
    summary.sum[solver] = times.reduce((a, b) => a + b, 0);
    summary.sgm[solver] = sgm(times);
    summary.qualified[solver] = cells.filter(c => c.qualified).length;
    summary.status[solver] = {};
    for (const { status } of cells) summary.status[solver][status] = (summary.status[solver][status] ?? 0) + 1;
  }
  settings[tol] = { label, option, rows, summary };
}
const brisk75 = {
  experiment: "brisk75", title: cpuSummary.title, settings,
  hardware: { gpu: cpuSummary.hardware.gpu, host: "12 pinned AMD EPYC 9374F cores per run" },
  solvers: { brisk: cpuSummary.solvers.brisk, cusky: { name: "cuSKY", build: protocol.solver_revision + ", FP64 direct IPM" } },
  rules: { shift: SHIFT, time: "Median end-to-end time per solver and instance. Totals and shifted geometric means include all outcomes without penalties.",
    errors: "Independent DIMACS checks on saved solutions. The BRISK residual is from the median-time run and the cuSKY residual is from its first run." },
  audit: { pairs: briskDownloads.length, timedRuns: briskDownloads.reduce((n, p) => n + p.runs.length, 0),
    solutionChecks: briskDownloads.reduce((n, p) => n + p.runs.filter(r => r.check).length, 0),
    binarySha256: { brisk: briskSha, cusky: protocol.binary_sha256 } },
  source: Object.fromEntries(Object.entries({ briskSummary: SRC.brisk, briskRuns: SRC.briskRuns, cuskyRuns: releaseRunsFile,
    cuskyProtocol: SRC.protocol, cuskyComparison: path.join(COR, "release-comparison.csv") }).map(
      ([key, file]) => [key, { file: rel(file), sha256: sha256(file) }])),
};

// GitHub renders the root README directly. Refresh its BRISK table from the same validated rows.
const readmeFile = path.join(ROOT, "README.md");
const doc = fs.readFileSync(readmeFile, "utf8");
const tableBlock = /<!-- brisk75-table -->[\s\S]*?<!-- \/brisk75-table -->/g;
if (Array.from(doc.matchAll(tableBlock)).length !== 1) fail("Missing or duplicate BRISK table in README");
const briskTable = ["<!-- brisk75-table -->", "", "| Tolerance | BRISK total / SGM₁₀ (s) | cuSKY total / SGM₁₀ (s) | Speed-up, total / SGM₁₀ | BRISK / cuSKY at target | Same final status |",
  "|---|---:|---:|---:|---:|---:|"];
for (const tol of ["1e-4", "1e-6", "1e-8"]) {
  const { sum, sgm, qualified, sameStatus } = settings[tol].summary;
  briskTable.push(`| ${tol} | ${sum.brisk.toFixed(1)} / ${sgm.brisk.toFixed(2)} | ${sum.cusky.toFixed(1)} / ${sgm.cusky.toFixed(2)} | ${(sum.brisk / sum.cusky).toFixed(2)}× / ${(sgm.brisk / sgm.cusky).toFixed(2)}× | ${qualified.brisk} / ${qualified.cusky} | ${sameStatus}/75 |`);
}
const defaults = views.A;
const tolerance = protocol.cusky_default_tolerance;
const current = plato75.releaseComparison[tolerance].fixed;
const before = plato75.releaseComparison[tolerance].baseline;
const plain = (v) => v.toFixed(2);
const display = (v) => v.toLocaleString("en-US");
const norm = (side, field) => plain(A.views.A_sum[side + "_" + field]) + " / " + plain(A.views.A[side + "_" + field]) + " s";
const counts = (side, suffix) => ["B", "C", "D"].map(key => A.views[key + suffix][side + "_solved"]).join(" / ");
const flags = side => (defaults.flags[side].f ?? 0) + " / " + (defaults.flags[side].t ?? 0);
const memory = side => display(defaults.gpuMemMedianMiB[side]) + " / " + display(defaults.gpuMemMaxMiB[side]) + " MiB";
const sourceCounts = Object.values(plato75.audits.runsPerConfig).reduce((a, b) => a + b, 0);
const top = defaults.reported.culoradsFaster[0];
const rows = [
  ["PLATO-style SGM₁₀ at each solver's default, end to end (sum / node3)", norm("cusky", "sgm10"), norm("culorads", "sgm10")],
  ["Same score using solver-reported time (sum / node3)", norm("cusky", "sgm10_reported"), norm("culorads", "sgm10_reported")],
  ["Instances reaching 1e-4 at each solver's default (sum)", defaults.flags.cusky[""], defaults.flags.culorads[""]],
  ["Instances reaching 1e-4 / 1e-6 / 1e-8 at the matching tolerance (sum)", counts("cusky", "_sum"), counts("culorads", "_sum")],
  ["Same targets (node3)", counts("cusky", ""), counts("culorads", "")],
  ["Failures / timeouts at the defaults (sum)", flags("cusky"), flags("culorads")],
  ["Total end-to-end time at the defaults, before penalties", plain(defaults.sumRaw.cusky / 3600) + " h", plain(defaults.sumRaw.culorads / 3600) + " h"],
  ["Peak GPU memory at the defaults, median / maximum", memory("cusky"), memory("culorads")],
];
const platoTable = [
  "<!-- plato75-table -->", "",
  "| | cuSKY | cuLoRADS 1.1.0 |", "|---|---:|---:|",
  ...rows.map(([label, a, b]) => "| " + label + " | **" + a + "** | " + b + " |"),
  "",
  "The table uses " + display(sourceCounts) + " timed runs at the indicated tolerances. The default view uses cuSKY at 1e-4 and cuLoRADS at 1e-5. Of the " + defaults.bothSolved + " instances with a countable time for both solvers, cuLoRADS was faster on " + defaults.reported.culoradsFaster.length + " by solver-reported time and on " + defaults.fasterCount.culorads + " end to end. Its largest reported-time advantage was " + top.ratio.toFixed(1) + "× on " + top.instance + ".",
  "", "<!-- /plato75-table -->",
];
const platoBlock = /<!-- plato75-table -->[\s\S]*?<!-- \/plato75-table -->/g;
if (Array.from(doc.matchAll(platoBlock)).length !== 1) fail("Missing or duplicate PLATO table in README");
const synced = doc.replace(platoBlock, platoTable.join("\n")).replace(tableBlock, [...briskTable, "", "<!-- /brisk75-table -->"].join("\n"));
if (doc !== synced) fs.writeFileSync(readmeFile, synced);

const websiteReadme = path.join(WEB, "README.md");
const websiteDoc = fs.readFileSync(websiteReadme, "utf8");
const defaultTimesBlock = /<!-- cusky-default-times -->[\s\S]*?<!-- \/cusky-default-times -->/g;
if (Array.from(websiteDoc.matchAll(defaultTimesBlock)).length !== 1) fail("Missing or duplicate default times table in website/README.md");
if (views.B.threshold !== Number(tolerance) || views.B.configs.cusky !== defaults.configs.cusky)
  fail("Default headline times and qualification counts must use the same cuSKY tolerance");
const defaultTimesTable = [
  "<!-- cusky-default-times -->", "",
  "| cuSKY settings | Default SDP tolerance | End-to-end SGM₁₀ | At target |",
  "|---|---:|---:|---:|",
  `| Previous direct IPM | ${tolerance} | **${plain(before.raw_sgm)} s** | ${before.ok}/${instances.length} |`,
  `| Release direct IPM | ${tolerance} | **${plain(current.raw_sgm)} s** | ${current.ok}/${instances.length} |`,
  "", "<!-- /cusky-default-times -->",
];
const updatedWebsiteDoc = websiteDoc.replace(defaultTimesBlock, defaultTimesTable.join("\n"));
if (websiteDoc !== updatedWebsiteDoc) fs.writeFileSync(websiteReadme, updatedWebsiteDoc);

// --------------------------------------------------------------------------------------------------- outputs
fs.mkdirSync(path.join(WEB, "data"), { recursive: true });
fs.mkdirSync(path.join(WEB, "public/data"), { recursive: true });
const generated = { generatedBy: "website/scripts/export-data.mjs" };
fs.writeFileSync(path.join(WEB, "data/plato75.json"), JSON.stringify({ ...generated, ...plato75 }));
fs.writeFileSync(path.join(WEB, "data/brisk75.json"), JSON.stringify({ ...generated, ...brisk75 }));

const csvq = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
const toCSV = (head, rows) => [head.join(","), ...rows.map((r) => head.map((h) => csvq(r[h])).join(","))].join("\n") + "\n";
const flat = [];
for (const i of instances) for (const v of Object.keys(VIEWS)) {
  const row = { instance: i.instance, family: i.family, m: i.m, n_max: i.nMax, n_sum: i.nSum, psd_blocks: i.blocks, lp_size: i.lp, view: v,
                threshold: VIEWS[v].threshold ?? "" };
  for (const s of Object.keys(SOLVERS)) {
    const c = i.cells[v][s] || {};
    Object.assign(row, { [`${s}_config`]: VIEWS[v][s], [`${s}_counted_time_s`]: c.time, [`${s}_time_s`]: c.raw, [`${s}_reported_time_s`]: c.reportedRaw,
      [`${s}_flag`]: c.flag, [`${s}_max_dimacs`]: c.err, [`${s}_gpu_mem_mib`]: c.mem, [`${s}_runs`]: c.runs, [`${s}_status`]: c.status });
  }
  flat.push(row);
}
fs.writeFileSync(path.join(WEB, "public/data/plato75_instances.csv"), toCSV(Object.keys(flat[0]), flat));
fs.writeFileSync(path.join(WEB, "public/data/plato75.json"), JSON.stringify({ ...generated, ...plato75 }, null, 1));
const hflat = [];
for (const [k, s] of Object.entries(settings)) for (const r of s.rows)
  hflat.push({ accuracy: k, instance: r.instance, family: r.family, brisk_time_s: r.brisk.time, brisk_status: r.brisk.status, brisk_max_dimacs: r.brisk.err,
               brisk_runs: r.brisk.runs, brisk_reported_time_s: r.brisk.reported, brisk_qualified: r.brisk.qualified, cusky_time_s: r.cusky.time, cusky_status: r.cusky.status, cusky_max_dimacs: r.cusky.err, cusky_runs: r.cusky.runs, cusky_reported_time_s: r.cusky.reported, cusky_qualified: r.cusky.qualified });
fs.writeFileSync(path.join(WEB, "public/data/brisk75_instances.csv"), toCSV(Object.keys(hflat[0]), hflat));
fs.writeFileSync(path.join(WEB, "public/data/brisk75.json"), JSON.stringify({ ...generated, ...brisk75 }, null, 1));
// ------------------------------------------- the structured Direct-IPM A/B campaign: PLATO75 rows ONLY (never the trajectory SDPs)
const SDI = path.join(ROOT, "results/plato75_refresh/structured");
SRC.structCells = path.join(SDI, "cells.csv"); SRC.structSummary = path.join(SDI, "summary.json"); SRC.structBuilds = path.join(SDI, "builds.json");
const scellsAll = parseCSV(fs.readFileSync(SRC.structCells, "utf8"));
const scells = scellsAll.filter((r) => r.set === "plato");
for (const r of scells) if (/push/i.test(r.name) || /push/i.test(r.input) || /spot_horizons/i.test(r.input)) fail(`a trajectory SDP among the PLATO rows: ${r.name}`);
const instSet = new Set(instances.map((i) => i.instance));
for (const r of scells) if (!instSet.has(r.name)) fail(`structured: not a PLATO75 instance: ${r.name}`);
if (new Set(scells.map((r) => r.name)).size !== 75) fail(`structured: ${new Set(scells.map((r) => r.name)).size} PLATO instances, expected 75`);
if (scells.length !== 450 || new Set(scells.map(r => [r.name, r.arm, r.tol].join("|"))).size !== 450) fail("Structured experiment requires all 450 distinct arm cells");
const ssum = JSON.parse(fs.readFileSync(SRC.structSummary, "utf8")).summary.filter((x) => x.set === "plato");
const B_ = (v) => v === "True";
const sinst = {};
for (const r of scells) {
  ((sinst[r.name] ??= {})[r.tol] ??= {})[r.arm] = {
    attempted: B_(r.attempted), time: round(num(r.time_s)), solver: round(num(r.solver_time_s)), runs: num(r.nrep), ended: B_(r.ended_normally),
    status: r.status || null, err: num(r.max_sum), qualified: B_(r.qualified_sum),
    chain: B_(r.struct_found), order: B_(r.order_taken), gpu: num(r.gpu_factorizations) || 0, rssGB: round(num(r.peak_rss_gb), 4), gpuMiB: num(r.gpumem_peak_mib), iters: num(r.iterations),
  };
}
// qualified = ended normally and DIMACS error (the sum-normalized max, the analysis's max_sum / qualified_sum) <= t.
// The summary's counts and SGMs recomputed here from the cells (the protocol's rules), and compared
for (const x of ssum) {
  const rows = scells.filter((r) => r.tol === x.tol && r.arm === x.arm && B_(r.attempted));
  const q = rows.filter((r) => B_(r.qualified_sum)).length;
  if (q !== x.qualified_sum) fail(`structured: ${x.tol} ${x.arm}: ${q} qualified in the cells, ${x.qualified_sum} in the summary`);
  for (const r of rows) {
    const t = { S4: 1e-4, S6: 1e-6, S8: 1e-8 }[r.tol], e = num(r.max_sum);
    if (B_(r.qualified_sum) !== (B_(r.ended_normally) && e != null && e <= t)) fail(`structured: ${r.name} ${r.tol} ${r.arm}: qualified ${r.qualified_sum} vs error ${e}`);
  }
  const g = sgm(rows.map((r) => (B_(r.qualified_sum) ? num(r.time_s) : PENALTY)));
  if (!close(g, x.sgm10_sum, 1e-9)) fail(`structured: ${x.tol} ${x.arm}: SGM10 ${g} vs ${x.sgm10_sum}`);
  const other = (nm) => scells.find((r) => r.tol === x.tol && r.arm === (x.arm === "A" ? "B" : "A") && r.name === nm);
  const both = rows.filter((r) => B_(r.qualified_sum) && B_((other(r.name) || {}).qualified_sum));
  if (both.length !== x.common_feasible_sum || !close(both.length ? sgm(both.map((r) => num(r.time_s))) : null, x.common_feasible_sgm10_sum, 1e-9))
    fail(`structured: ${x.tol} ${x.arm}: common-feasible ${both.length} vs ${x.common_feasible_sum}`);
}
const ssumOut = ssum.map((x) => ({
  tol: x.tol, arm: x.arm, planned: x.planned, attempted: x.attempted, missing: x.missing, ended_normally: x.ended_normally, direct_only_failures: x.direct_only_failures,
  timeouts: x.timeouts, median_time_s: x.median_time_s, qualified: x.qualified_sum, sgm10: x.sgm10_sum, common_feasible: x.common_feasible_sum,
  common_feasible_sgm10: x.common_feasible_sgm10_sum, chain_found: x.chain_found, order_taken: x.order_taken, gpu_factorized: x.gpu_factorized,
  median_peak_rss_gb: x.median_peak_rss_gb, max_gpumem_peak_mib: x.max_gpumem_peak_mib,
}));
const sbuilds = JSON.parse(fs.readFileSync(SRC.structBuilds, "utf8"));
if (sbuilds.campaign_build.sha256 !== previousProtocol.binary_sha256) fail("Structured experiment used a different cuSKY binary");
const structured75 = {
  title: "The structured Direct-IPM path on PLATO75: baseline (A, the path off) against improved (B, CUSKY_STRUCT=1)",
  build: sbuilds ? { tag: sbuilds.campaign_build.tag, sha256: sbuilds.campaign_build.sha256 } : null,
  hardware: { gpu: "one NVIDIA H200 (141 GB)", host: "12 cores on the GPU's NUMA node; both arms of a cell on the same GPU, one after the other" },
  rules: { shift: SHIFT, penalty: PENALTY, solverTimeLimit: 3600, wallLimit: WALL_LIMIT,
           cell: "the median wall time of 1 run, or of 3 when the first took less than 60 s; qualified at t when the run ended normally and its DIMACS error <= t",
           dimacsError: DIMACS_ERROR },
  summary: ssumOut,
  instances: Object.entries(sinst).sort((a, b) => a[0].localeCompare(b[0])).map(([k, v]) => ({ instance: k, family: (instances.find((i) => i.instance === k) || {}).family, cells: v })),
  source: { cells: { file: rel(SRC.structCells), sha256: sha256(SRC.structCells) }, summary: { file: rel(SRC.structSummary), sha256: sha256(SRC.structSummary) } },
};
fs.writeFileSync(path.join(WEB, "data/structured75.json"), JSON.stringify({ ...generated, ...structured75 }));
const sflat = [];
for (const i of structured75.instances) for (const t of ["S4", "S6", "S8"]) for (const a of ["A", "B"]) {
  const c = (i.cells[t] || {})[a]; if (!c) continue;
  sflat.push({ instance: i.instance, family: i.family, tolerance: t, arm: a, time_s: c.time, solver_time_s: c.solver, runs: c.runs, ended_normally: c.ended, status: c.status,
               max_dimacs: c.err, qualified: c.qualified, chain_found: c.chain, structured_order: c.order,
               gpu_factorizations: c.gpu, peak_rss_gb: c.rssGB, gpu_mem_mib: c.gpuMiB, iterations: c.iters });
}
fs.writeFileSync(path.join(WEB, "public/data/structured75_instances.csv"), toCSV(Object.keys(sflat[0]), sflat));
fs.writeFileSync(path.join(WEB, "public/data/structured75.json"), JSON.stringify({ ...generated, ...structured75 }, null, 1));

const runFiles = {
  "release-comparison.csv": path.join(COR, "release-comparison.csv"),
  "plato75_runs.csv": SRC.runs,
  "structured75_runs.csv": path.join(SDI, "runs.csv"), "structured75_checks.csv": path.join(SDI, "checks.csv"),
  "structured75_pairs.json": path.join(SDI, "pairs.json"),
};
for (const [name, source] of Object.entries(runFiles)) fs.copyFileSync(source, path.join(WEB, "public/data", name));
fs.writeFileSync(path.join(WEB, "public/data/brisk75_runs.json"), JSON.stringify(briskDownloads, null, 1) + "\n");
const outs = ["brisk75_runs.json", ...Object.keys(runFiles),"plato75_instances.csv", "plato75.json", "brisk75_instances.csv", "brisk75.json", "structured75_instances.csv", "structured75.json"];
fs.writeFileSync(path.join(WEB, "public/data/SHA256SUMS"), outs.map((f) => `${sha256(path.join(WEB, "public/data", f))}  ${f}`).join("\n") + "\n");
console.log(`export-data: 75 instances x ${Object.keys(VIEWS).length} views (${checked} derived cells and summaries checked against the analysis), 75 BRISK pairs x 3 settings; wrote data/ and public/data/`);
