// Typed access to the benchmark data written by scripts/export-data.mjs. Every number on the site comes from here.
import plato75Raw from "@data/plato75.json";
import briskRaw from "@data/brisk75.json";

export type SolverKey75 = "cusky" | "culorads";
export type ViewKey = "A" | "B" | "C" | "D";
export type Cell = {
  time: number; raw: number | null; flag: string; err: number | null; mem: number | null; rssMiB?: number | null;
  iters?: number | null; runs: number; status: string | null; reported: number | null; reportedRaw: number | null;
};
export type Instance75 = {
  instance: string; family: string; m: number; nMax: number; nSum: number; blocks: number; lp: number; format: string;
  reference: { objective: number | null; status: string | null; agreement: string | null };
  cells: Record<ViewKey, Record<SolverKey75, Cell>>;
};
export type FamilyStat = { n: number; cusky_sgm10: number; culorads_sgm10: number; cusky_wins: number; culorads_wins: number };
export type View = {
  key: ViewKey; title: string; threshold: number | null;
  configs: Record<SolverKey75, string>;
  sgm: Record<SolverKey75, number>; sgmReported: Record<SolverKey75, number>; sgmRatio: number; sgmRatioReported: number; sgmRatioPlato: Record<string, number>; winner: string;
  solved: Record<SolverKey75, number | null>; flags: Record<SolverKey75, Record<string, number> | null>;
  timeouts: Record<SolverKey75, number>; sumCounted: Record<SolverKey75, number>; sumRaw: Record<SolverKey75, number>;
  gpuMemMedianMiB: Record<SolverKey75, number | null>; gpuMemMaxMiB: Record<SolverKey75, number | null>;
  fasterCount: Record<SolverKey75, number>; bothSolved: number; medianSpeedup: number | null;
  onlyCusky: number | string[]; onlyCulorads: number | string[]; neither: number | string[];
  families: Record<string, FamilyStat>;
  sgmTimeout3600: Record<SolverKey75, number> | null; sgmOuter: Record<SolverKey75, number> | null;
  reported: { bothSolved: number; cuskyFaster: number; culoradsFaster: { instance: string; ratio: number }[]; medianSpeedup: number | null };
};
export type Plato75 = {
  title: string; releaseComparison: Record<string, Record<"baseline" | "fixed", { ok: number; raw_sgm: number; total: number }>>; hardware: { gpu: string; host: string; nodes: number };
  solvers: Record<SolverKey75, { name: string; build: string; environment?: string }>;
  rules: { shift: number; penalty: number; solverTimeLimit: number; wallLimit: number; repeatBelowS: number; cell: string; flags: Record<string, string>; dimacsError: string };
  configs: Record<string, { solver: string; tolerance: string; options: string; note?: string }>;
  views: Record<ViewKey, View>;
  sensitivityErr6InCone: Record<ViewKey, { sgm: Record<SolverKey75, number>; solved: Record<SolverKey75, number | null>; flags: Record<SolverKey75, Record<string, number> | null> }>;
  platoPage: { instances: number; geomean: number; median: number; p10: number; p90: number; note: string };
  oracle: Record<string, { threshold: number; instances: number; cuSKY_sgm10: number; cuLoRADS_sgm10: number; cuSKY_solved: number; cuLoRADS_solved: number }>;
  breakdown: { note: string; components: Record<string, { seconds: number; share: number }> };
  audits: { gpuHours: Record<string, number>; determinismMismatches: unknown; dualScale: unknown; runsPerConfig: Record<string, number> };
  instances: Instance75[];
  source: Record<string, { file: string; sha256: string }>;
  checks: { derivedCellsMatchingAnalysis: number; note: string };
};
export type BriskSide = { qualified: boolean; reported: number | null; time: number; status: string; err: number | null; iters: number | null; runs: number };
export type BriskRow = { instance: string; family: string; brisk: BriskSide; cusky: BriskSide; note?: string };
export type BriskSetting = {
  label: string; option: string; rows: BriskRow[];
  summary: { sum: { brisk: number; cusky: number }; sgm: { brisk: number; cusky: number }; status: Record<"brisk" | "cusky", Record<string, number>>; sameStatus: number };
};
export type Brisk75 = {
  title: string; hardware: { gpu: string; host: string };
  rules: { shift: number; time: string; errors: string };
  settings: Record<"1e-4" | "1e-6" | "1e-8", BriskSetting>;
  source: Record<string, { file: string; sha256: string }>;
};

export const P75 = plato75Raw as unknown as Plato75;
export const BRISK75 = briskRaw as unknown as Brisk75;

export const FAMILIES75 = Array.from(new Set(P75.instances.map((i) => i.family))).sort();

// headline numbers (each used on several pages; computed here once)
export const HEAD = {
  A: P75.views.A, B: P75.views.B, C: P75.views.C, D: P75.views.D,
  h4: BRISK75.settings["1e-4"].summary, h8: BRISK75.settings["1e-8"].summary, h6: BRISK75.settings["1e-6"].summary,
  failsAtDefaults: {
    cusky: (P75.views.A.flags.cusky?.f ?? 0) + (P75.views.A.flags.cusky?.t ?? 0),
    culoradsF: P75.views.A.flags.culorads?.f ?? 0,
    culoradsT: P75.views.A.flags.culorads?.t ?? 0,
  },
};

export const BREAKDOWN_LABEL: Record<string, string> = {
  dense: "dense block algebra", other: "other BRISK work", step: "step lengths", schur: "Schur assembly", presolve: "presolve",
  matrix_free_first: "matrix-free first attempt", chol_solve: "Schur factorization and solves", outside_solver: "start-up, CUDA init and exit",
  postsolve: "postsolve", setup: "setup", read: "reading the input",
};
