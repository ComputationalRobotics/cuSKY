// The dashboard's model: one list of rows for the current selection, from which every chart, the summary and the table
// are computed. Rules follow bench/plato75/scoring.py: SGM10 over counted times (an unsolved result counts 10,800 s);
// in the PLATO-style view, "a" (error > 1e-4) counts its time and "f"/"t" the penalty.
import { H73, P75, type Cell, type ViewKey } from "./data";
import { sgm } from "./format";

export type Experiment = "plato75" | "historical73";
export type Setting = "A" | "B" | "C" | "D" | "1e-8" | "1e-6";
export type Norm = "node3" | "sum";
export type TimeMeasure = "e2e" | "reported";
export type Outcome = "ok" | "inaccurate" | "failed" | "timeout" | "reduced" | "numerical";
export type Side = { counted: number; time: number | null; outcome: Outcome; solved: boolean; err: number | null; mem: number | null; status: string | null; runs: number; iters: number | null };
export type Row = { instance: string; family: string; m: number | null; n: number | null; a: Side; b: Side; speedup: number | null; note?: string };
export type Selection = { exp: Experiment; setting: Setting; norm: Norm; time: TimeMeasure };

export const PENALTY = P75.rules.penalty;

export const SOLVERS: Record<Experiment, { a: { key: string; name: string; series: "cusky" }; b: { key: string; name: string; series: "culorads" | "brisk" } }> = {
  plato75: { a: { key: "cusky", name: "cuSKY", series: "cusky" }, b: { key: "culorads", name: "cuLoRADS 1.1.0", series: "culorads" } },
  historical73: { a: { key: "cusky", name: "cuSKY", series: "cusky" }, b: { key: "brisk", name: "BRISK 1.6.5", series: "brisk" } },
};

export const SETTINGS: Record<Experiment, { key: Setting; label: string; short: string }[]> = {
  plato75: [
    { key: "A", label: "PLATO-style, each solver's default", short: "PLATO-style" },
    { key: "B", label: "Accuracy-qualified at 1e-4", short: "1e-4" },
    { key: "C", label: "Accuracy-qualified at 1e-6", short: "1e-6" },
    { key: "D", label: "Accuracy-qualified at 1e-8", short: "1e-8" },
  ],
  historical73: [
    { key: "1e-8", label: "Both at 1e-8 (BRISK's default tolerance)", short: "1e-8" },
    { key: "1e-6", label: "Both at 1e-6 (-acc low)", short: "1e-6" },
  ],
};

export const viewKey = (setting: Setting, norm: Norm): ViewKey => (norm === "sum" ? `${setting}_sum` : setting) as ViewKey;

function side75(c: Cell, viewA: boolean, measure: TimeMeasure): Side {
  const outcome: Outcome = viewA ? (c.flag === "" ? "ok" : c.flag === "a" ? "inaccurate" : c.flag === "t" ? "timeout" : "failed")
    : c.flag === "ok" ? "ok" : c.flag === "t" ? "timeout" : "failed";
  const solved = outcome === "ok" || outcome === "inaccurate";
  return {
    counted: (measure === "reported" ? c.reported : c.time) ?? PENALTY,
    time: measure === "reported" ? c.reportedRaw : c.raw,
    outcome, solved, err: c.err, mem: c.mem, status: c.status, runs: c.runs, iters: c.iters ?? null,
  };
}

function sideHist(s: { time: number; status: string; err: number | null; runs: number; iters: number | null }): Side {
  const outcome: Outcome = s.status === "OPTIMAL" ? "ok" : s.status === "SOLVED TO REDUCED ACCURACY" ? "reduced" : "numerical";
  return { counted: s.time, time: s.time, outcome, solved: true, err: s.err, mem: null, status: s.status, runs: s.runs, iters: s.iters };
}

export function rowsFor(sel: Selection): Row[] {
  if (sel.exp === "plato75") {
    const v = viewKey(sel.setting, sel.norm);
    const viewA = sel.setting === "A";
    return P75.instances.map((i) => {
      const a = side75(i.cells[v].cusky, viewA, sel.time), b = side75(i.cells[v].culorads, viewA, sel.time);
      const speedup = a.solved && b.solved && a.time && b.time ? b.time / a.time : null;
      return { instance: i.instance, family: i.family, m: i.m, n: i.nMax, a, b, speedup };
    });
  }
  const st = H73.settings[sel.setting as "1e-8" | "1e-6"];
  const meta = new Map(P75.instances.map((i) => [i.instance, i]));
  return st.rows.map((r) => {
    const a = sideHist(r.cusky), b = sideHist(r.brisk);
    const mi = meta.get(r.instance);
    return { instance: r.instance, family: r.family, m: mi?.m ?? null, n: mi?.nMax ?? null, a, b, speedup: b.time && a.time ? b.time / a.time : null, note: r.note };
  });
}

export type Summary = {
  n: number; sgmA: number | null; sgmB: number | null; ratio: number | null; sumA: number; sumB: number;
  outcomes: { a: Record<Outcome, number>; b: Record<Outcome, number> }; bothSolved: number; aFaster: number; bFaster: number;
  medianSpeedup: number | null; memMedian: { a: number | null; b: number | null };
};
const median = (xs: number[]) => { if (!xs.length) return null; const s = [...xs].sort((p, q) => p - q); const k = s.length >> 1; return s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2; };
const emptyOutcomes = (): Record<Outcome, number> => ({ ok: 0, inaccurate: 0, failed: 0, timeout: 0, reduced: 0, numerical: 0 });

export function summarize(rows: Row[]): Summary {
  const oa = emptyOutcomes(), ob = emptyOutcomes();
  rows.forEach((r) => { oa[r.a.outcome]++; ob[r.b.outcome]++; });
  const sp = rows.map((r) => r.speedup).filter((x): x is number => x != null);
  const sgmA = sgm(rows.map((r) => r.a.counted)), sgmB = sgm(rows.map((r) => r.b.counted));
  return {
    n: rows.length, sgmA, sgmB, ratio: sgmA && sgmB ? sgmB / sgmA : null,
    sumA: rows.reduce((s, r) => s + r.a.counted, 0), sumB: rows.reduce((s, r) => s + r.b.counted, 0),
    outcomes: { a: oa, b: ob }, bothSolved: sp.length, aFaster: sp.filter((x) => x > 1).length, bFaster: sp.filter((x) => x < 1).length,
    medianSpeedup: median(sp), memMedian: { a: median(rows.map((r) => r.a.mem).filter((x): x is number => x != null)), b: median(rows.map((r) => r.b.mem).filter((x): x is number => x != null)) },
  };
}

/** Dolan–Moré performance profile over the rows: unsolved = infinity. */
export function profile(rows: Row[], taus: number[]) {
  const ratios = rows.map((r) => {
    const ta = r.a.solved ? r.a.counted : Infinity, tb = r.b.solved ? r.b.counted : Infinity;
    const best = Math.min(ta, tb);
    return { a: Number.isFinite(best) ? ta / best : Infinity, b: Number.isFinite(best) ? tb / best : Infinity };
  });
  const n = rows.length || 1;
  return taus.map((tau) => ({ tau, a: ratios.filter((x) => x.a <= tau).length / n, b: ratios.filter((x) => x.b <= tau).length / n }));
}

export function familyStats(rows: Row[]) {
  const fams = Array.from(new Set(rows.map((r) => r.family))).sort();
  return fams.map((f) => {
    const rs = rows.filter((r) => r.family === f);
    return { family: f, n: rs.length, sgmA: sgm(rs.map((r) => r.a.counted)) ?? 0, sgmB: sgm(rs.map((r) => r.b.counted)) ?? 0,
             aSolved: rs.filter((r) => r.a.solved).length, bSolved: rs.filter((r) => r.b.solved).length };
  });
}

export const OUTCOME_LABEL: Record<Outcome, string> = {
  ok: "solved", inaccurate: "solved, error > 1e-4 (PLATO's a)", failed: "not solved / failed", timeout: "time-out",
  reduced: "reduced accuracy", numerical: "numerical difficulties",
};
