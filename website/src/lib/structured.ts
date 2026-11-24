// Typed access to the structured Direct-IPM A/B data on PLATO75 (data/structured75.json, written by scripts/export-data.mjs
// from results/structured_direct_ipm; PLATO75 rows only).
import raw from "@data/structured75.json";

export type Arm = "A" | "B";
export type Tol = "S4" | "S6" | "S8";
export type SCell = {
  attempted: boolean; time: number | null; solver: number | null; runs: number | null; ended: boolean; status: string | null;
  node3: number | null; sum: number | null; qNode3: boolean; qSum: boolean; chain: boolean; order: boolean; gpu: number;
  rssGB: number | null; gpuMiB: number | null; iters: number | null;
};
export type SInstance = { instance: string; family: string; cells: Partial<Record<Tol, Partial<Record<Arm, SCell>>>> };
export type SSummary = {
  set: string; tol: Tol; arm: Arm; planned: number; attempted: number; missing: number; ended_normally: number; direct_only_failures: number;
  timeouts: number; median_time_s: number | null; qualified_node3: number; qualified_sum: number; sgm10_node3: number | null; sgm10_sum: number | null;
  common_feasible_node3: number; common_feasible_sum: number; common_feasible_sgm10_node3: number | null; common_feasible_sgm10_sum: number | null;
  chain_found: number; order_taken: number; gpu_factorized: number; median_peak_rss_gb: number | null; max_gpumem_peak_mib: number | null;
};
export type Structured75 = {
  title: string; build: { tag: string; sha256: string } | null; hardware: { gpu: string; host: string };
  rules: { shift: number; penalty: number; solverTimeLimit: number; wallLimit: number; cell: string };
  summary: SSummary[]; instances: SInstance[];
  source: Record<string, { file: string; sha256: string }>;
};

export const ST75 = raw as unknown as Structured75;
export const TOLS: Tol[] = ["S4", "S6", "S8"];
export const TOL_VALUE: Record<Tol, string> = { S4: "1e-4", S6: "1e-6", S8: "1e-8" };
export const sumOf = (tol: Tol, arm: Arm) => ST75.summary.find((s) => s.tol === tol && s.arm === arm)!;
