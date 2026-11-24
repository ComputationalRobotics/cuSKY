#!/usr/bin/env node
// Converts the validated benchmark outputs into the website's data files. Run from website/: `npm run data`.
//
// Sources (read-only; paths relative to the repository root). Since 2026-11-23 the 75-instance numbers come from the
// DIMACS checker's revision of 2026-11-23 (exact sums): the campaign's saved solutions rechecked in full
// (results/dimacs_checker_fix_2026-11-23/recheck/plato75, the old results kept in results/plato75/checks_final) and the
// campaign's analysis rerun on them, unchanged (bench/plato75/analyze.py, plato_page_compare.py):
//   results/dimacs_checker_fix_2026-11-23/recheck/plato75_corrected/analysis/plato75_analysis.json   the 75-instance analysis
//   results/dimacs_checker_fix_2026-11-23/recheck/plato75_corrected/analysis/plato75_runs.csv        every timed run with its check
//   results/dimacs_checker_fix_2026-11-23/recheck/plato75_corrected/err6_in_cone/plato75_analysis.json  the err6 sensitivity
//   results/structured_direct_ipm/cells.csv, summary.json   the structured Direct-IPM A/B campaign: PLATO75 rows ONLY
//   results/plato_h200_final/summary_final.csv       the historical 73-instance campaign (bench/summarize_final.py)
// Outputs:
//   data/plato75.json, data/historical73.json          read by the pages (one source for every number on the site)
//   public/data/*.json, public/data/*.csv, public/data/SHA256SUMS   the downloads offered on the site
//
// The analysis exports per-instance cells for views A-D and A_sum. The cells of B_sum, C_sum and D_sum are derived here
// from the per-run records by the protocol's rule (bench/plato75/scoring.py, analyze.py: the median run by counted time;
// solved iff the run ended normally within the limit and its recomputed max |DIMACS| <= the threshold). The same
// derivation is applied to B, C and D and must reproduce the analysis's own cells exactly, and the derived B_sum-D_sum
// cells must reproduce the analysis's view summaries; otherwise the script stops.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const WEB = path.resolve(HERE, "..");
const ROOT = path.resolve(WEB, "..");
const P75 = path.join(ROOT, "results/plato75");
const COR = path.join(ROOT, "results/dimacs_checker_fix_2026-11-23/recheck/plato75_corrected");
const SRC = {
  analysis: path.join(COR, "analysis/plato75_analysis.json"),
  runs: path.join(COR, "analysis/plato75_runs.csv"),
  err6: path.join(COR, "err6_in_cone/plato75_analysis.json"),
  hist: path.join(ROOT, "results/plato_h200_final/summary_final.csv"),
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

const VIEWS = {
  A: { title: "PLATO-style: each solver's default", threshold: null, norm: "node3", cusky: "S8", culorads: "L5" },
  B: { title: "Accuracy-qualified at 1e-4", threshold: 1e-4, norm: "node3", cusky: "S4", culorads: "L4" },
  C: { title: "Accuracy-qualified at 1e-6", threshold: 1e-6, norm: "node3", cusky: "S6", culorads: "L6" },
  D: { title: "Accuracy-qualified at 1e-8", threshold: 1e-8, norm: "node3", cusky: "S8D", culorads: "L8" },
  A_sum: { title: "PLATO-style, sum-normalized errors", threshold: null, norm: "sum", cusky: "S8", culorads: "L5" },
  B_sum: { title: "1e-4, sum-normalized errors", threshold: 1e-4, norm: "sum", cusky: "S4", culorads: "L4" },
  C_sum: { title: "1e-6, sum-normalized errors", threshold: 1e-6, norm: "sum", cusky: "S6", culorads: "L6" },
  D_sum: { title: "1e-8, sum-normalized errors", threshold: 1e-8, norm: "sum", cusky: "S8D", culorads: "L8" },
};
const CONFIGS = {
  S8: { solver: "cuSKY", tolerance: "1e-8 (BRISK's default)", options: "-mixed 0" },
  S8D: { solver: "cuSKY", tolerance: "1e-8 (BRISK's default)", options: "-mixed 0", note: "S8 re-run next to L8 on one GPU; deterministic, its solution is S8's" },
  S4: { solver: "cuSKY", tolerance: "1e-4", options: "-mixed 0 -tol 1e-4" },
  S6: { solver: "cuSKY", tolerance: "1e-6", options: "-mixed 0 -acc low" },
  L5: { solver: "cuLoRADS", tolerance: "1e-5 (cuLoRADS's default, PLATO's setting)", options: "(none)" },
  L4: { solver: "cuLoRADS", tolerance: "1e-4", options: "--phase2Tol 1e-4" },
  L6: { solver: "cuLoRADS", tolerance: "1e-6", options: "--phase2Tol 1e-6" },
  L8: { solver: "cuLoRADS", tolerance: "1e-8", options: "--phase2Tol 1e-8" },
};
const CUSKY_ENV = "CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000";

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
// timekey: "inner_wall_s" (end to end, the primary) or "solver_time_s" (reported); the median run is chosen separately
// for each time measure, as analyze.py's cell() does
function deriveCell(cfg, inst, thr, norm, timekey = "inner_wall_s") {
  const rs = byCfg.get(cfg + "|" + inst) || [];
  if (!rs.length) return null;
  const per = rs.map((r) => {
    const valid = r.check_valid === "True";
    const e = valid ? num(norm === "node3" ? r.max_dimacs_official : r.max_dimacs_sum) : null;
    const t = num(r[timekey]) ?? num(r.wall_s);
    const ok = !timedOut(r) && !failed(cfg, r) && e != null && Number.isFinite(e) && e <= thr;
    return { r, e, t, ok, flag: ok ? "ok" : timedOut(r) ? "t" : "unsolved", counted: ok ? t : PENALTY };
  });
  per.sort((a, b) => a.counted - b.counted || (a.t ?? 1e18) - (b.t ?? 1e18));
  const m = per[Math.floor(per.length / 2)];
  return { time: m.counted, raw: m.t, flag: m.flag, err: m.e, mem: num(m.r.gpumem_used_mib), runs: per.length, status: m.r.status, repeat: m.r.repeat };
}
function deriveBoth(cfg, inst, thr, norm) {
  const e = deriveCell(cfg, inst, thr, norm), r = deriveCell(cfg, inst, thr, norm, "solver_time_s");
  return e && { ...e, reported: r.time, reportedRaw: r.raw };
}

const SOLVERS = { cusky: "cuSKY", culorads: "cuLoRADS" };
const cellFields = (x, v, s) => ({
  time: x[`${v}_${s}_time`], raw: x[`${v}_${s}_raw_time`], flag: x[`${v}_${s}_flag`], err: x[`${v}_${s}_maxerr`],
  mem: x[`${v}_${s}_gpumem_mib`], rssMiB: x[`${v}_${s}_rss_kb`] != null ? round(x[`${v}_${s}_rss_kb`] / 1024, 5) : null,
  iters: x[`${v}_${s}_iterations`], runs: x[`${v}_${s}_runs`], status: x[`${v}_${s}_status`],
  reported: x[`${v}_${s}_reported_time`], reportedRaw: x[`${v}_${s}_reported_raw_time`], objErr: x[`${v}_${s}_objerr`],
});

let checked = 0;
// the norms the two normalizations divide by, from the checker's record of each instance (the recheck's S8)
const normsOf = (inst) => {
  const f = path.join(ROOT, "results/dimacs_checker_fix_2026-11-23/recheck/plato75/S8", inst + ".json");
  const n = JSON.parse(fs.readFileSync(f, "utf8")).problem_summary;
  return { bMax: n.b_max, bSum: n.b_1, cMax: n.C_max, cSum: n.C_1 };
};
const instances = A.instances.map((x) => {
  const cells = {};
  for (const v of Object.keys(VIEWS)) {
    cells[v] = {};
    for (const s of Object.keys(SOLVERS)) {
      if (x[`${v}_${s}_time`] !== undefined) {
        cells[v][s] = cellFields(x, v, s);
        if (VIEWS[v].threshold != null) {        // B, C, D: the derivation must reproduce the analysis
          const d = deriveBoth(VIEWS[v][s], x.instance, VIEWS[v].threshold, VIEWS[v].norm);
          const c = cells[v][s];
          if (!d || d.flag !== c.flag || !close(d.time, c.time) || !close(d.raw, c.raw) || !close(d.err ?? NaN, c.err ?? NaN) && !(d.err == null && c.err == null)
              || !close(d.reported, c.reported) || !close(d.reportedRaw, c.reportedRaw))
            fail(`derived cell differs from the analysis: ${x.instance} ${v} ${s}: ${JSON.stringify(d)} vs ${JSON.stringify(c)}`);
          checked++;
        }
      } else {
        const d = deriveBoth(VIEWS[v][s], x.instance, VIEWS[v].threshold, VIEWS[v].norm);
        cells[v][s] = d && { time: d.time, raw: d.raw, flag: d.flag, err: d.err, mem: d.mem, runs: d.runs, status: d.status,
                             reported: d.reported, reportedRaw: d.reportedRaw, derived: true };
      }
    }
  }
  return {
    instance: x.instance, family: x.family, m: x.m, nMax: x.psd_max, nSum: x.psd_sum, blocks: x.psd_blocks, lp: x.lp_size,
    format: x.input_format === "sdpa" ? "SDPA (.dat-s)" : x.input_format === "sedumi" ? "SeDuMi (.mat)" : x.input_format,
    reference: { objective: x.reference_objective_brisk, status: x.reference_status, agreement: x.reference_agreement },
    norms: normsOf(x.instance),
    cells,
  };
});

// the derived B_sum-D_sum cells must reproduce the analysis's view summaries
for (const v of ["B_sum", "C_sum", "D_sum"]) {
  const s = A.views[v];
  for (const k of Object.keys(SOLVERS)) {
    const ts = instances.map((i) => i.cells[v][k].time);
    const solved = instances.filter((i) => i.cells[v][k].flag === "ok").length;
    const g = sgm(ts);
    if (solved !== s[`${k}_solved`] || !close(g, s[`${k}_sgm10`], 1e-9))
      fail(`${v} ${k}: derived solved ${solved}, SGM ${g} vs the analysis ${s[`${k}_solved`]}, ${s[`${k}_sgm10`]}`);
    const gr = sgm(instances.map((i) => i.cells[v][k].reported));
    if (!close(gr, s[`${k}_sgm10_reported`], 1e-9)) fail(`${v} ${k}: derived reported-time SGM ${gr} vs the analysis ${s[`${k}_sgm10_reported`]}`);
  }
}
// and every view's SGMs must follow from the exported cells
for (const v of Object.keys(VIEWS)) for (const k of Object.keys(SOLVERS)) {
  const g = sgm(instances.map((i) => i.cells[v][k].time));
  if (!close(g, A.views[v][`${k}_sgm10`], 1e-9)) fail(`${v} ${k}: SGM from the cells ${g} vs the analysis ${A.views[v][`${k}_sgm10`]}`);
}

const pickView = (s) => ({
  key: s.key, title: s.title, threshold: s.threshold, normalization: s.normalization === "official" ? "node3" : "sum",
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
const views = Object.fromEntries(Object.keys(VIEWS).map((v) => [v, pickView(A.views[v])]));
const sens = Object.fromEntries(Object.keys(VIEWS).map((v) => [v, {
  sgm: { cusky: E6.views[v].cusky_sgm10, culorads: E6.views[v].culorads_sgm10 },
  solved: { cusky: E6.views[v].cusky_solved ?? null, culorads: E6.views[v].culorads_solved ?? null },
  flags: { cusky: E6.views[v].cusky_flags ?? null, culorads: E6.views[v].culorads_flags ?? null },
}]));

// our cuLoRADS times (H200, L5, the solver's reported time) against PLATO's published B200 times
const PCMP = path.join(COR, "analysis/plato_page_compare.csv");
const pc = parseCSV(fs.readFileSync(PCMP, "utf8")).filter((r) => num(r.plato_culorads_time) >= 1 && num(r.our_L5_reported) != null && num(r.ratio_ours_over_plato) != null);
const pr = pc.map((r) => num(r.ratio_ours_over_plato)).sort((a, b) => a - b);
const q = (p) => { const x = (pr.length - 1) * p, lo = Math.floor(x), hi = Math.ceil(x); return pr[lo] + (pr[hi] - pr[lo]) * (x - lo); };
const platoPage = { instances: pr.length, geomean: Math.exp(pr.reduce((a, r) => a + Math.log(r), 0) / pr.length), median: q(0.5), p10: q(0.1), p90: q(0.9),
                    note: "cuLoRADS's reported solve time at its default (L5) on our H200 over the time PLATO's page lists for cuLoRADS on a B200 (instances with a page time of at least 1 s)" };
if (platoPage.instances !== 72 || platoPage.geomean.toFixed(3) !== "0.914" || platoPage.median.toFixed(3) !== "0.903")
  fail(`plato page comparison: ${JSON.stringify(platoPage)} vs the published 72, 0.914, 0.903`);
SRC.pagecmp = PCMP;

const plato75 = {
  experiment: "plato75",
  title: "cuSKY vs cuLoRADS 1.1.0 on the 75 PLATO sparse-SDP instances",
  dates: "2026-11-15 to 2026-11-16",
  hardware: { gpu: "NVIDIA H200 (141 GB), driver 610.57.04, CUDA 12.9.1", host: "2 x Intel Xeon Platinum 8480CL; each run pinned to the same 12 cores on the GPU's NUMA node", nodes: Object.keys(A.audits.nodes).length },
  solvers: {
    cusky: { name: "cuSKY", build: "bin/cusky-b33 (BRISK 1.6.5 + the GPU layer)", environment: CUSKY_ENV },
    culorads: { name: "cuLoRADS 1.1.0", build: "the released Linux x86-64 binary, in an Ubuntu 22.04 container" },
  },
  rules: {
    shift: SHIFT, penalty: PENALTY, solverTimeLimit: 3600, wallLimit: WALL_LIMIT, repeatBelowS: 60,
    cell: "the median run: of three runs when the first took under 60 s, otherwise the single run",
    flags: { "": "accurate (max DIMACS error <= 1e-4)", a: "max DIMACS error > 1e-4: counts its time", f: "max DIMACS error > 1e-2 or a failed run: 10,800 s", t: "time-out: 10,800 s" },
  },
  configs: CONFIGS, views, sensitivityErr6InCone: sens, platoPage,
  oracle: A.oracle, breakdown: A.cusky_breakdown, optionalS8p: A.optional_S8p,
  audits: { gpuHours: A.audits.gpu_hours_by_solver, determinismMismatches: A.audits.cusky_determinism_mismatches, dualScale: A.audits.culorads_dual_scale_consistency, runsPerConfig: A.audits.runs_per_config },
  instances,
  source: Object.fromEntries(["analysis", "runs", "err6", "pagecmp"].map((k) => [k, { file: rel(SRC[k]), sha256: sha256(SRC[k]) }])),
  checks: { derivedCellsMatchingAnalysis: checked, note: "B-D cells re-derived from the runs equal the analysis's; B_sum-D_sum summaries reproduced" },
};

// ------------------------------------------------------------------------------------- historical 73 instances
const famOf = Object.fromEntries(instances.map((i) => [i.instance, i.family]));
const H = parseCSV(fs.readFileSync(SRC.hist, "utf8"));
const settings = {};
for (const [key, label, opt] of [["1e-8", "1e-8 (BRISK's default)", "(default)"], ["1e-6", "1e-6 (-acc low)", "-acc low"]]) {
  const rows = H.filter((r) => r.accuracy.startsWith(key)).map((r) => ({
    instance: r.instance, family: famOf[r.instance] ?? "other",
    brisk: { time: num(r.ref_time), status: r.ref_status, err: num(r.ref_err), iters: num(r.ref_its), runs: num(r.ref_runs) },
    cusky: { time: num(r.cand_time), status: r.cand_status, err: num(r.cand_err), iters: num(r.cand_its), runs: num(r.cand_runs) },
    note: r.instance === "hamming_8_3_4" ? "solved from an incorrectly converted input (a sign error): not PLATO's hamming_8_3_4" : undefined,
  }));
  if (rows.length !== 73) fail(`historical ${key}: ${rows.length} rows`);
  const tb = rows.map((r) => r.brisk.time), tc = rows.map((r) => r.cusky.time);
  const sum = (a) => a.reduce((x, y) => x + y, 0);
  const st = (k) => Object.fromEntries(["OPTIMAL", "SOLVED TO REDUCED ACCURACY", "NUMERICAL DIFFICULTIES"].map((s) => [s, rows.filter((r) => r[k].status === s).length]));
  settings[key] = { label, option: opt, rows,
    summary: { sum: { brisk: sum(tb), cusky: sum(tc) }, sgm: { brisk: sgm(tb), cusky: sgm(tc) }, status: { brisk: st("brisk"), cusky: st("cusky") },
               sameStatus: rows.filter((r) => r.brisk.status === r.cusky.status).length } };
}
// the published headline numbers (README, docs/RESULTS.md) must follow from the rows
const expect = { "1e-8": [4133.8, 990.0, 14.14, 8.57], "1e-6": [2927.2, 800.6, 11.57, 7.23] };
for (const [k, [sb, sc, gb, gc]] of Object.entries(expect)) {
  const s = settings[k].summary;
  if (s.sum.brisk.toFixed(1) !== sb.toFixed(1) || s.sum.cusky.toFixed(1) !== sc.toFixed(1) || s.sgm.brisk.toFixed(2) !== gb.toFixed(2) || s.sgm.cusky.toFixed(2) !== gc.toFixed(2))
    fail(`historical ${k}: ${JSON.stringify(s)} vs the published ${[sb, sc, gb, gc]}`);
}
const historical73 = {
  experiment: "historical73",
  title: "cuSKY vs BRISK 1.6.5 on 73 PLATO instances (historical)",
  dates: "2026-11-13 20:23 to 2026-11-14 02:22",
  hardware: { gpu: "one NVIDIA H200 (141 GB)", host: "12 cores of an Intel Xeon Platinum 8480CL on the GPU's NUMA node; both solvers on the same node and cores" },
  solvers: { brisk: { name: "BRISK 1.6.5", build: "bin/brisk-ref-b6, its default flags (CPU)" }, cusky: { name: "cuSKY", build: "bin/cusky-b33 with -mixed 0", environment: CUSKY_ENV } },
  rules: { shift: SHIFT, time: "the median of 2 or 3 runs; sums and SGMs over all 73 instances (no penalties)", errors: "the largest DIMACS error with BRISK's (sum) normalization", missing: "prob_2_4_0 and prob_2_4_1 (then only MATLAB generators)" },
  settings, unavailable: ["1e-4 (not run in this campaign)", "GPU memory (not recorded in this campaign)"],
  source: { file: rel(SRC.hist), sha256: sha256(SRC.hist) },
};

// --------------------------------------------------------------------------------------------------- outputs
fs.mkdirSync(path.join(WEB, "data"), { recursive: true });
fs.mkdirSync(path.join(WEB, "public/data"), { recursive: true });
const generated = { generatedBy: "website/scripts/export-data.mjs" };
fs.writeFileSync(path.join(WEB, "data/plato75.json"), JSON.stringify({ ...generated, ...plato75 }));
fs.writeFileSync(path.join(WEB, "data/historical73.json"), JSON.stringify({ ...generated, ...historical73 }));

const csvq = (v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
const toCSV = (head, rows) => [head.join(","), ...rows.map((r) => head.map((h) => csvq(r[h])).join(","))].join("\n") + "\n";
const flat = [];
for (const i of instances) for (const v of Object.keys(VIEWS)) {
  const row = { instance: i.instance, family: i.family, m: i.m, n_max: i.nMax, n_sum: i.nSum, psd_blocks: i.blocks, lp_size: i.lp, view: v,
                threshold: VIEWS[v].threshold ?? "", normalization: VIEWS[v].norm };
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
  hflat.push({ accuracy: k, instance: r.instance, family: r.family, brisk_time_s: r.brisk.time, brisk_status: r.brisk.status, brisk_max_dimacs_sum: r.brisk.err,
               brisk_runs: r.brisk.runs, cusky_time_s: r.cusky.time, cusky_status: r.cusky.status, cusky_max_dimacs_sum: r.cusky.err, cusky_runs: r.cusky.runs, note: r.note });
fs.writeFileSync(path.join(WEB, "public/data/historical73_instances.csv"), toCSV(Object.keys(hflat[0]), hflat));
fs.writeFileSync(path.join(WEB, "public/data/historical73.json"), JSON.stringify({ ...generated, ...historical73 }, null, 1));
// ------------------------------------------- the structured Direct-IPM A/B campaign: PLATO75 rows ONLY (never the trajectory SDPs)
const SDI = path.join(ROOT, "results/structured_direct_ipm");
SRC.structCells = path.join(SDI, "cells.csv"); SRC.structSummary = path.join(SDI, "summary.json"); SRC.structBuilds = path.join(SDI, "builds.json");
const scellsAll = parseCSV(fs.readFileSync(SRC.structCells, "utf8"));
const scells = scellsAll.filter((r) => r.set === "plato");
for (const r of scells) if (/push/i.test(r.name) || /push/i.test(r.input) || /spot_horizons/i.test(r.input)) fail(`a trajectory SDP among the PLATO rows: ${r.name}`);
const instSet = new Set(instances.map((i) => i.instance));
for (const r of scells) if (!instSet.has(r.name)) fail(`structured: not a PLATO75 instance: ${r.name}`);
if (new Set(scells.map((r) => r.name)).size !== 75) fail(`structured: ${new Set(scells.map((r) => r.name)).size} PLATO instances, expected 75`);
const ssum = JSON.parse(fs.readFileSync(SRC.structSummary, "utf8")).summary.filter((x) => x.set === "plato");
const B_ = (v) => v === "True";
const sinst = {};
for (const r of scells) {
  ((sinst[r.name] ??= {})[r.tol] ??= {})[r.arm] = {
    attempted: B_(r.attempted), time: round(num(r.time_s)), solver: round(num(r.solver_time_s)), runs: num(r.nrep), ended: B_(r.ended_normally),
    status: r.status || null, node3: num(r.max_node3), sum: num(r.max_sum), qNode3: B_(r.qualified_node3), qSum: B_(r.qualified_sum),
    chain: B_(r.struct_found), order: B_(r.order_taken), gpu: num(r.gpu_factorizations) || 0, rssGB: round(num(r.peak_rss_gb), 4), gpuMiB: num(r.gpumem_peak_mib), iters: num(r.iterations),
  };
}
// the summary's counts and SGMs recomputed here from the cells (the protocol's rules), and compared
for (const x of ssum) {
  const rows = scells.filter((r) => r.tol === x.tol && r.arm === x.arm && B_(r.attempted));
  for (const nm of ["node3", "sum"]) {
    const q = rows.filter((r) => B_(r[`qualified_${nm}`])).length;
    if (q !== x[`qualified_${nm}`]) fail(`structured: ${x.tol} ${x.arm} ${nm}: ${q} qualified in the cells, ${x[`qualified_${nm}`]} in the summary`);
    const g = sgm(rows.map((r) => (B_(r[`qualified_${nm}`]) ? num(r.time_s) : PENALTY)));
    if (!close(g, x[`sgm10_${nm}`], 1e-9)) fail(`structured: ${x.tol} ${x.arm} ${nm}: SGM10 ${g} vs ${x[`sgm10_${nm}`]}`);
  }
}
const sbuilds = fs.existsSync(SRC.structBuilds) ? JSON.parse(fs.readFileSync(SRC.structBuilds, "utf8")) : null;
const structured75 = {
  title: "The structured Direct-IPM path on PLATO75: baseline (A, the path off) against improved (B, CUSKY_STRUCT=1)",
  build: sbuilds ? { tag: sbuilds.campaign_build.tag, sha256: sbuilds.campaign_build.sha256 } : null,
  hardware: { gpu: "one NVIDIA H200 (141 GB)", host: "12 cores on the GPU's NUMA node; both arms of a cell on the same GPU, one after the other" },
  rules: { shift: SHIFT, penalty: PENALTY, solverTimeLimit: 3600, wallLimit: WALL_LIMIT,
           cell: "the median wall time of 1 run, or of 3 when the first took less than 60 s; qualified at t when the run ended normally and the independently recomputed max |DIMACS| <= t (Z = C - A*(y), checker revision 2026-11-23)" },
  summary: ssum,
  instances: Object.entries(sinst).sort((a, b) => a[0].localeCompare(b[0])).map(([k, v]) => ({ instance: k, family: (instances.find((i) => i.instance === k) || {}).family, cells: v })),
  source: { cells: { file: rel(SRC.structCells), sha256: sha256(SRC.structCells) }, summary: { file: rel(SRC.structSummary), sha256: sha256(SRC.structSummary) } },
};
fs.writeFileSync(path.join(WEB, "data/structured75.json"), JSON.stringify({ ...generated, ...structured75 }));
const sflat = [];
for (const i of structured75.instances) for (const t of ["S4", "S6", "S8"]) for (const a of ["A", "B"]) {
  const c = (i.cells[t] || {})[a]; if (!c) continue;
  sflat.push({ instance: i.instance, family: i.family, tolerance: t, arm: a, time_s: c.time, solver_time_s: c.solver, runs: c.runs, ended_normally: c.ended, status: c.status,
               max_dimacs_node3: c.node3, max_dimacs_sum: c.sum, qualified_node3: c.qNode3, qualified_sum: c.qSum, chain_found: c.chain, structured_order: c.order,
               gpu_factorizations: c.gpu, peak_rss_gb: c.rssGB, gpu_mem_mib: c.gpuMiB, iterations: c.iters });
}
fs.writeFileSync(path.join(WEB, "public/data/structured75_instances.csv"), toCSV(Object.keys(sflat[0]), sflat));
fs.writeFileSync(path.join(WEB, "public/data/structured75.json"), JSON.stringify({ ...generated, ...structured75 }, null, 1));

const outs = ["plato75_instances.csv", "plato75.json", "historical73_instances.csv", "historical73.json", "structured75_instances.csv", "structured75.json"];
fs.writeFileSync(path.join(WEB, "public/data/SHA256SUMS"), outs.map((f) => `${sha256(path.join(WEB, "public/data", f))}  ${f}`).join("\n") + "\n");
console.log(`export-data: 75 instances x ${Object.keys(VIEWS).length} views (${checked} derived cells equal the analysis's), 73 historical instances x 2 settings; wrote data/ and public/data/`);
