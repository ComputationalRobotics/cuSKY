"use client";
// The structured Direct-IPM A/B comparison on PLATO75 (data/structured75.json): counts of qualified runs, SGM10 with the
// PLATO penalty, the common-feasible subset, and the per-instance time ratio B/A. A = the structured path off (the general
// Direct IPM), B = CUSKY_STRUCT=1; the same build, GPU and settings otherwise. PLATO75 only.
import { useMemo, useState } from "react";
import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { ChartCard, C } from "./Charts";
import { ST75, TOLS, TOL_VALUE, sumOf, type Tol } from "@/lib/structured";
import { ratio, secs } from "@/lib/format";

type Norm = "node3" | "sum";
const tick = { fill: C.ink3, fontSize: 11.5, fontFamily: "var(--font-mono, ui-monospace)" };

export default function StructuredAB() {
  const [tol, setTol] = useState<Tol>("S8");
  const [norm, setNorm] = useState<Norm>("node3");
  const q = norm === "node3" ? "qNode3" : "qSum";
  const pts = useMemo(() => ST75.instances.flatMap((i) => {
    const a = i.cells[tol]?.A, b = i.cells[tol]?.B;
    if (!a || !b || !a[q] || !b[q] || a.time == null || b.time == null) return [];
    return [{ instance: i.instance, a: a.time, b: b.time, r: b.time / a.time, gpu: b.gpu > 0, order: b.order }];
  }), [tol, q]);
  const same = pts.filter((p) => Math.abs(p.r - 1) <= 0.05).length;
  const faster = pts.filter((p) => p.r < 0.95).length, slower = pts.filter((p) => p.r > 1.05).length;
  const lo = Math.min(...pts.map((p) => p.r), 0.5), hi = Math.max(...pts.map((p) => p.r), 2);
  // decade ticks on the time axis (Recharts' automatic log ticks stop short of the data)
  const tmin = Math.min(...pts.map((p) => p.a), 1), tmax = Math.max(...pts.map((p) => p.a), 10);
  const xticks: number[] = []; for (let e = Math.floor(Math.log10(tmin)); e <= Math.ceil(Math.log10(tmax)); e++) xticks.push(10 ** e);
  const fmtT = (v: number) => (v >= 1 ? `${v.toLocaleString("en-US")} s` : `${v} s`);
  return (
    <div className="space-y-6" data-testid="structured-ab">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span className="text-ink-3">Accuracy</span>
        {TOLS.map((t) => (
          <button key={t} onClick={() => setTol(t)} aria-pressed={tol === t} className={`rounded-md px-3 py-1.5 ring-1 ring-line ${tol === t ? "bg-ink text-surface" : "text-ink-2 hover:text-ink"}`}>{TOL_VALUE[t]}</button>
        ))}
        <span className="ml-4 text-ink-3">Normalization</span>
        {(["node3", "sum"] as Norm[]).map((n) => (
          <button key={n} onClick={() => setNorm(n)} aria-pressed={norm === n} className={`rounded-md px-3 py-1.5 ring-1 ring-line ${norm === n ? "bg-ink text-surface" : "text-ink-2 hover:text-ink"}`}>{n === "node3" ? "node3 (official)" : "sum (BRISK)"}</button>
        ))}
      </div>
      <div className="card overflow-x-auto">
        <table className="w-full min-w-[760px] text-left text-sm" data-testid="structured-table">
          <thead>
            <tr className="border-b border-line text-ink">
              <th className="px-4 py-3 font-semibold">Accuracy</th>
              <th className="px-4 py-3 font-semibold">Qualified, node3 (A → B)</th>
              <th className="px-4 py-3 font-semibold">Qualified, sum (A → B)</th>
              <th className="px-4 py-3 font-semibold">SGM₁₀ {norm} (A → B)</th>
              <th className="px-4 py-3 font-semibold">Both qualified ({norm}): SGM₁₀ A → B</th>
              <th className="px-4 py-3 font-semibold">Path used in B</th>
            </tr>
          </thead>
          <tbody className="text-ink-2">
            {TOLS.map((t) => {
              const a = sumOf(t, "A"), b = sumOf(t, "B");
              const g = (s: typeof a) => (norm === "node3" ? s.sgm10_node3 : s.sgm10_sum);
              const cf = (s: typeof a) => (norm === "node3" ? s.common_feasible_sgm10_node3 : s.common_feasible_sgm10_sum);
              const cfn = norm === "node3" ? b.common_feasible_node3 : b.common_feasible_sum;
              return (
                <tr key={t} className={`border-b border-line/70 last:border-0 ${t === tol ? "bg-surface-2" : ""}`}>
                  <td className="px-4 py-3 font-medium text-ink">{TOL_VALUE[t]}</td>
                  <td className="px-4 py-3 font-mono">{a.qualified_node3} → {b.qualified_node3} <span className="text-ink-3">of {a.planned}</span></td>
                  <td className="px-4 py-3 font-mono">{a.qualified_sum} → {b.qualified_sum} <span className="text-ink-3">of {a.planned}</span></td>
                  <td className="px-4 py-3 font-mono">{g(a) != null ? secs(g(a)!) : "–"} → {g(b) != null ? secs(g(b)!) : "–"}</td>
                  <td className="px-4 py-3 font-mono">{cfn} instances: {cf(a) != null ? secs(cf(a)!) : "–"} → {cf(b) != null ? secs(cf(b)!) : "–"}</td>
                  <td className="px-4 py-3">chain found {b.chain_found}, structured order {b.order_taken}, GPU factorization {b.gpu_factorized}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <ChartCard id="structured-ratio" title={`Time with the structured path, relative to without it (accuracy ${TOL_VALUE[tol]}, ${norm})`}
        desc={<>Each point is an instance qualified in both arms ({pts.length}); below 1 the structured path was faster. Within ±5 %: {same}; faster: {faster}; slower: {slower}.
          Where the path does not apply, B runs the general Direct IPM and the difference is run-to-run timing.</>}>
        <div className="h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 10, right: 16, bottom: 28, left: 8 }}>
              <CartesianGrid stroke={C.line} />
              <XAxis type="number" dataKey="a" scale="log" domain={[xticks[0], xticks[xticks.length - 1]]} ticks={xticks} tickFormatter={fmtT} allowDataOverflow tick={tick} name="time without (s)"
                label={{ value: "time with the path off (s)", position: "insideBottom", offset: -16, fill: C.ink3, fontSize: 12 }} />
              <YAxis type="number" dataKey="r" scale="log" domain={[lo * 0.9, hi * 1.1]} tick={tick} tickFormatter={(v: number) => ratio(v)} name="B / A" />
              <ReferenceLine y={1} stroke={C.ink3} />
              <Tooltip cursor={{ stroke: C.line }} content={({ payload }) => {
                const p = payload?.[0]?.payload as (typeof pts)[number] | undefined;
                if (!p) return null;
                return (<div className="card px-3 py-2 text-xs"><p className="font-semibold text-ink">{p.instance}</p><p className="text-ink-2">off {secs(p.a)}, on {secs(p.b)} ({ratio(p.r)})</p></div>);
              }} />
              <Scatter data={pts} fill={C.cusky} />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>
    </div>
  );
}
