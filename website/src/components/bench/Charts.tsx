"use client";
// The dashboard's charts (Recharts). Series colors are the validated tokens --s-cusky, --s-culorads, --s-brisk; status
// colors (--ok, --warn, --bad) are used only for outcomes and always come with a label. Grids are solid hairlines.
import type { ReactNode } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart,
  Tooltip, XAxis, YAxis, ZAxis,
} from "recharts";
import type { Row, Summary } from "@/lib/bench-model";
import { familyStats, OUTCOME_LABEL, profile } from "@/lib/bench-model";
import { mib, ratio, sci, secs } from "@/lib/format";

export const C = {
  cusky: "rgb(var(--s-cusky))", culorads: "rgb(var(--s-culorads))", brisk: "rgb(var(--s-brisk))",
  ink: "rgb(var(--ink))", ink2: "rgb(var(--ink-2))", ink3: "rgb(var(--ink-3))", line: "rgb(var(--line))", surface: "rgb(var(--surface))",
  ok: "rgb(var(--ok))", warn: "rgb(var(--warn))", bad: "rgb(var(--bad))",
};
const tick = { fill: C.ink3, fontSize: 11.5, fontFamily: "var(--font-mono, ui-monospace)" };
const decades = (lo: number, hi: number) => { const t: number[] = []; for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) t.push(10 ** e); return t; };
const fmtDec = (v: number) => (v >= 1e6 ? `${v / 1e6}M` : v >= 1000 ? `${v / 1000}k` : `${v}`);
const fmtX = (v: number) => (v >= 1000 ? v.toLocaleString("en-US") : `${Number(v.toPrecision(2))}`) + "×";
// a value label above a bar, on one line
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const TopLabel = (p: any) => <text x={p.x + p.width / 2} y={p.y - 7} textAnchor="middle" fill={C.ink2} fontSize={11}>{secs(p.value)}</text>;
const fmtPow = (v: number) => { const e = Math.round(Math.log10(v)); return e === 0 ? "1" : `1e${e}`; };

export type Names = { a: string; b: string; bSeries: "culorads" | "brisk" };

export function ChartCard({ title, desc, children, data, id, className = "" }: { title: string; desc: ReactNode; children: ReactNode; data?: ReactNode; id?: string; className?: string }) {
  return (
    <figure className={`card flex min-w-0 flex-col p-5 ${className}`} aria-labelledby={id ? `${id}-t` : undefined} data-testid="chart-card">
      <figcaption>
        <h3 id={id ? `${id}-t` : undefined} className="font-sans text-[0.98rem] font-semibold text-ink">{title}</h3>
        <p className="mt-1 text-[0.85rem] leading-relaxed text-ink-3">{desc}</p>
      </figcaption>
      <div className="mt-4 min-w-0 flex-1">{children}</div>
      {data && (
        <details className="mt-3 text-sm text-ink-2">
          <summary className="cursor-pointer select-none text-xs font-medium text-ink-3 hover:text-ink">Show the data</summary>
          <div className="mt-2 overflow-x-auto">{data}</div>
        </details>
      )}
    </figure>
  );
}

function Tip({ children }: { children: ReactNode }) {
  return <div className="rounded-lg border border-line bg-surface px-3 py-2 text-xs leading-relaxed text-ink-2 shadow-lift">{children}</div>;
}
function Dot(color: string, hollow = false) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return (p: any) => (
    <g>
      <circle cx={p.cx} cy={p.cy} r={11} fill="transparent" />
      <circle cx={p.cx} cy={p.cy} r={4.6} fill={hollow ? C.surface : color} stroke={hollow ? color : C.surface} strokeWidth={hollow ? 1.8 : 1.6} />
    </g>
  );
}
const MiniTable = ({ head, rows }: { head: string[]; rows: (string | number)[][] }) => (
  <table className="w-full text-xs tnum">
    <thead><tr>{head.map((h) => <th key={h} className="border-b border-line py-1 pr-3 text-left font-semibold text-ink">{h}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className="border-b border-line/60 py-1 pr-3">{c}</td>)}</tr>)}</tbody>
  </table>
);

/** SGM10 and the sum of counted times, both solvers, one log axis (seconds). */
export function SgmTotals({ s, names }: { s: Summary; names: Names }) {
  const data = [
    { metric: "SGM₁₀", a: s.sgmA ?? 0, b: s.sgmB ?? 0 },
    { metric: "Total counted time", a: s.sumA, b: s.sumB },
  ];
  const lo = Math.min(...data.flatMap((d) => [d.a, d.b]).filter((x) => x > 0)), hi = Math.max(...data.flatMap((d) => [d.a, d.b]));
  return (
    <ChartCard id="sgm" title="SGM₁₀ and total time" desc={`Seconds on a log scale. Unsolved results count ${secs(10800)}.`}
      data={<MiniTable head={["", names.a, names.b, "ratio"]} rows={data.map((d) => [d.metric, secs(d.a), secs(d.b), ratio(d.b / d.a)])} />}>
      <ResponsiveContainer width="100%" height={250}>
        <BarChart data={data} margin={{ top: 24, right: 8, bottom: 4, left: 0 }} barGap={2} barCategoryGap="28%">
          <CartesianGrid stroke={C.line} vertical={false} />
          <XAxis dataKey="metric" tick={{ ...tick, fontFamily: "inherit" }} axisLine={{ stroke: C.line }} tickLine={false} />
          <YAxis scale="log" domain={[Math.max(lo / 2, 0.1), hi * 2]} ticks={decades(Math.max(lo / 2, 0.1), hi * 2)} tickFormatter={fmtDec} tick={tick} axisLine={false} tickLine={false} width={44} allowDataOverflow />
          <Tooltip cursor={{ fill: "rgb(var(--ink) / 0.04)" }} content={({ payload, label }) => payload?.length ? <Tip><p className="font-semibold text-ink">{label}</p><p>{names.a}: {secs(payload[0]?.value as number)}</p><p>{names.b}: {secs(payload[1]?.value as number)}</p></Tip> : null} />
          <Legend verticalAlign="bottom" height={28} iconType="square" wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          <Bar dataKey="a" name={names.a} fill={C.cusky} radius={[4, 4, 0, 0]} isAnimationActive={false} label={TopLabel} />
          <Bar dataKey="b" name={names.b} fill={C[names.bSeries]} radius={[4, 4, 0, 0]} isAnimationActive={false} label={TopLabel} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Per-instance counted times: x = cuSKY, y = the other solver; the diagonal is equal time. */
export function RuntimeScatter({ rows, names, penalty, onPick }: { rows: Row[]; names: Names; penalty: number; onPick?: (inst: string) => void }) {
  const pts = rows.map((r) => ({ x: Math.max(r.a.counted, 0.05), y: Math.max(r.b.counted, 0.05), r }));
  const groups = [
    { key: "both", label: "both solved", color: C.ink2, hollow: false, f: (r: Row) => r.a.solved && r.b.solved },
    { key: "a", label: `only ${names.a} solved`, color: C.cusky, hollow: false, f: (r: Row) => r.a.solved && !r.b.solved },
    { key: "b", label: `only ${names.b} solved`, color: C[names.bSeries], hollow: false, f: (r: Row) => !r.a.solved && r.b.solved },
    { key: "none", label: "neither solved", color: C.ink3, hollow: true, f: (r: Row) => !r.a.solved && !r.b.solved },
  ];
  const lo = Math.min(...pts.flatMap((p) => [p.x, p.y])), hi = Math.max(...pts.flatMap((p) => [p.x, p.y]));
  const dom: [number, number] = [10 ** Math.floor(Math.log10(lo)), 10 ** Math.ceil(Math.log10(hi))];
  return (
    <ChartCard id="scatter" title="Per-instance runtime" desc={`Counted seconds, log–log. Points above the diagonal: ${names.a} is faster. Unsolved results sit at the ${secs(penalty)} penalty.`}>
      <ResponsiveContainer width="100%" height={330}>
        <ScatterChart margin={{ top: 8, right: 12, bottom: 22, left: 4 }}>
          <CartesianGrid stroke={C.line} />
          <XAxis type="number" dataKey="x" name={names.a} scale="log" domain={dom} ticks={decades(dom[0], dom[1])} tickFormatter={fmtDec} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} allowDataOverflow
            label={{ value: `${names.a} (s)`, position: "insideBottom", offset: -14, fill: C.ink3, fontSize: 12 }} />
          <YAxis type="number" dataKey="y" name={names.b} scale="log" domain={dom} ticks={decades(dom[0], dom[1])} tickFormatter={fmtDec} tick={tick} axisLine={false} tickLine={false} width={48} allowDataOverflow
            label={{ value: `${names.b} (s)`, angle: -90, position: "insideLeft", offset: 6, fill: C.ink3, fontSize: 12, style: { textAnchor: "middle" } }} />
          <ZAxis range={[60, 60]} />
          <ReferenceLine segment={[{ x: dom[0], y: dom[0] }, { x: dom[1], y: dom[1] }]} stroke={C.ink3} strokeWidth={1} ifOverflow="extendDomain" />
          <Tooltip cursor={false} content={({ payload }) => {
            const p = payload?.[0]?.payload as { r: Row } | undefined; if (!p) return null;
            return <Tip><p className="font-semibold text-ink">{p.r.instance}</p><p>{names.a}: {secs(p.r.a.counted)} ({OUTCOME_LABEL[p.r.a.outcome]})</p><p>{names.b}: {secs(p.r.b.counted)} ({OUTCOME_LABEL[p.r.b.outcome]})</p>{p.r.speedup != null && <p>speed-up {ratio(p.r.speedup)}</p>}</Tip>;
          }} />
          <Legend verticalAlign="top" height={48} wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          {groups.map((g) => (
            <Scatter key={g.key} name={g.label} data={pts.filter((p) => g.f(p.r))} fill={g.color} shape={Dot(g.color, g.hollow)} isAnimationActive={false}
              onClick={(d: { r?: Row }) => d?.r && onPick?.(d.r.instance)} />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Distribution of per-instance speed-ups (both solved), in quarter decades. */
export function SpeedupHistogram({ rows, names }: { rows: Row[]; names: Names }) {
  const sp = rows.map((r) => r.speedup).filter((x): x is number => x != null && x > 0);
  if (!sp.length) return <ChartCard id="hist" title="Speed-up distribution" desc="No instance is solved by both solvers in this selection."><p className="py-16 text-center text-sm text-ink-3">No data</p></ChartCard>;
  const lg = sp.map((x) => Math.log10(x));
  const lo = Math.floor(Math.min(...lg, -0.25) * 4) / 4, hi = Math.ceil(Math.max(...lg, 0.25) * 4) / 4;
  const bins: { x0: number; label: string; count: number; faster: "a" | "b" }[] = [];
  for (let x = lo; x < hi - 1e-9; x += 0.25) {
    const x1 = x + 0.25;
    bins.push({ x0: x, label: `${ratio(10 ** x)}–${ratio(10 ** x1)}`, count: lg.filter((v) => v >= x - 1e-12 && v < x1 - 1e-12).length, faster: x >= 0 ? "a" : "b" });
  }
  const ticks = bins.filter((b) => Math.abs(b.x0 - Math.round(b.x0)) < 1e-9).map((b) => b.label);
  return (
    <ChartCard id="hist" title="Speed-up distribution" desc={`${names.b}'s time over ${names.a}'s on the ${sp.length} instances both solve; right of 1×, ${names.a} is faster.`}
      data={<MiniTable head={["speed-up", "instances"]} rows={bins.filter((b) => b.count).map((b) => [b.label, b.count])} />}>
      <ResponsiveContainer width="100%" height={290}>
        <BarChart data={bins} margin={{ top: 8, right: 8, bottom: 22, left: 0 }} barCategoryGap={2}>
          <CartesianGrid stroke={C.line} vertical={false} />
          <XAxis dataKey="label" ticks={ticks} tickFormatter={(l: string) => fmtX(10 ** (bins.find((b) => b.label === l)?.x0 ?? 0))} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} interval={0}
            label={{ value: "speed-up (log scale)", position: "insideBottom", offset: -14, fill: C.ink3, fontSize: 12 }} />
          <YAxis allowDecimals={false} tick={tick} axisLine={false} tickLine={false} width={32} />
          <Tooltip cursor={{ fill: "rgb(var(--ink) / 0.04)" }} content={({ payload }) => { const b = payload?.[0]?.payload as (typeof bins)[number] | undefined; return b ? <Tip><p className="font-semibold text-ink">{b.label}</p><p>{b.count} instance{b.count === 1 ? "" : "s"}</p></Tip> : null; }} />
          <ReferenceLine x={bins.find((b) => Math.abs(b.x0) < 1e-9)?.label} stroke={C.ink3} />
          <Bar dataKey="count" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {bins.map((b) => <Cell key={b.x0} fill={b.faster === "a" ? C.cusky : C[names.bSeries]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <p className="mt-1 flex flex-wrap gap-4 text-xs text-ink-3">
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: C.cusky }} /> {names.a} faster</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: C[names.bSeries] }} /> {names.b} faster</span>
      </p>
    </ChartCard>
  );
}

/** Dolan–Moré performance profile. */
export function Profile({ rows, names }: { rows: Row[]; names: Names }) {
  const taus: number[] = []; for (let e = 0; e <= 4.0001; e += 0.05) taus.push(10 ** e);
  const data = profile(rows, taus);
  const at = (t: number) => data.reduce((p, d) => (Math.abs(Math.log10(d.tau) - Math.log10(t)) < Math.abs(Math.log10(p.tau) - Math.log10(t)) ? d : p));
  return (
    <ChartCard id="profile" title="Performance profile" desc="The share of instances each solver solves within τ times the faster solver's time (unsolved never counts)."
      data={<MiniTable head={["τ", names.a, names.b]} rows={[1, 2, 10, 100, 1000].map((t) => [`${t}`, `${Math.round(at(t).a * 100)}%`, `${Math.round(at(t).b * 100)}%`])} />}>
      <ResponsiveContainer width="100%" height={290}>
        <LineChart data={data} margin={{ top: 8, right: 14, bottom: 22, left: 0 }}>
          <CartesianGrid stroke={C.line} />
          <XAxis type="number" dataKey="tau" scale="log" domain={[1, 10000]} ticks={[1, 10, 100, 1000, 10000]} tickFormatter={fmtDec} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} allowDataOverflow
            label={{ value: "τ (times the fastest)", position: "insideBottom", offset: -14, fill: C.ink3, fontSize: 12 }} />
          <YAxis domain={[0, 1]} tickFormatter={(v: number) => `${Math.round(v * 100)}%`} tick={tick} axisLine={false} tickLine={false} width={40} />
          <Tooltip content={({ payload }) => { const d = payload?.[0]?.payload as { tau: number; a: number; b: number } | undefined; return d ? <Tip><p className="font-semibold text-ink">τ = {d.tau < 10 ? d.tau.toFixed(2) : Math.round(d.tau).toLocaleString("en-US")}</p><p>{names.a}: {Math.round(d.a * 100)}%</p><p>{names.b}: {Math.round(d.b * 100)}%</p></Tip> : null; }} />
          <Legend verticalAlign="top" height={26} wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          <Line type="stepAfter" dataKey="a" name={names.a} stroke={C.cusky} strokeWidth={2} dot={false} isAnimationActive={false} />
          <Line type="stepAfter" dataKey="b" name={names.b} stroke={C[names.bSeries]} strokeWidth={2} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Max DIMACS error against time, both solvers. */
export function AccuracyRuntime({ rows, names, thresholds, normLabel }: { rows: Row[]; names: Names; thresholds: number[]; normLabel: string }) {
  const pa = rows.filter((r) => r.a.err != null && r.a.time).map((r) => ({ x: r.a.time as number, y: Math.max(r.a.err as number, 1e-16), r, s: "a" }));
  const pb = rows.filter((r) => r.b.err != null && r.b.time).map((r) => ({ x: r.b.time as number, y: Math.max(r.b.err as number, 1e-16), r, s: "b" }));
  const all = [...pa, ...pb];
  if (!all.length) return null;
  const xd: [number, number] = [10 ** Math.floor(Math.log10(Math.min(...all.map((p) => p.x)))), 10 ** Math.ceil(Math.log10(Math.max(...all.map((p) => p.x))))];
  const yd: [number, number] = [10 ** Math.floor(Math.log10(Math.min(...all.map((p) => p.y)))), 10 ** Math.ceil(Math.log10(Math.max(...all.map((p) => p.y), ...thresholds)))];
  return (
    <ChartCard id="accuracy" title="Accuracy against runtime" desc={`Each run's max DIMACS error (${normLabel}) and its time, log–log. Horizontal lines mark the thresholds.`}>
      <ResponsiveContainer width="100%" height={330}>
        <ScatterChart margin={{ top: 8, right: 40, bottom: 22, left: 4 }}>
          <CartesianGrid stroke={C.line} />
          <XAxis type="number" dataKey="x" scale="log" domain={xd} ticks={decades(xd[0], xd[1])} tickFormatter={fmtDec} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} allowDataOverflow
            label={{ value: "time (s)", position: "insideBottom", offset: -14, fill: C.ink3, fontSize: 12 }} />
          <YAxis type="number" dataKey="y" scale="log" domain={yd} ticks={decades(yd[0], yd[1]).filter((_, i, a) => a.length < 9 || i % 2 === 0)} tickFormatter={fmtPow} tick={tick} axisLine={false} tickLine={false} width={44} allowDataOverflow />
          <ZAxis range={[54, 54]} />
          {thresholds.map((t) => <ReferenceLine key={t} y={t} stroke={C.ink3} label={{ value: sci(t, 0), position: "right", fill: C.ink3, fontSize: 10 }} />)}
          <Tooltip cursor={false} content={({ payload }) => { const p = payload?.[0]?.payload as { r: Row; s: string; x: number; y: number } | undefined; if (!p) return null; const sd = p.s === "a" ? p.r.a : p.r.b; return <Tip><p className="font-semibold text-ink">{p.r.instance}</p><p>{p.s === "a" ? names.a : names.b}: {secs(p.x)}, max error {sci(sd.err)}</p><p>{OUTCOME_LABEL[sd.outcome]}</p></Tip>; }} />
          <Legend verticalAlign="top" height={30} wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          <Scatter name={names.a} data={pa} fill={C.cusky} shape={Dot(C.cusky)} isAnimationActive={false} />
          <Scatter name={names.b} data={pb} fill={C[names.bSeries]} shape={Dot(C[names.bSeries])} isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Peak GPU memory per instance. */
export function Memory({ rows, names, height = 330 }: { rows: Row[]; names: Names; height?: number }) {
  const pts = rows.filter((r) => r.a.mem && r.b.mem).map((r) => ({ x: r.a.mem as number, y: r.b.mem as number, r }));
  if (!pts.length) return (
    <ChartCard id="memory" title="GPU memory" desc="Peak GPU memory was not recorded in this campaign."><p className="py-16 text-center text-sm text-ink-3">Not recorded</p></ChartCard>
  );
  const lo = Math.min(...pts.flatMap((p) => [p.x, p.y])), hi = Math.max(...pts.flatMap((p) => [p.x, p.y]));
  const dom: [number, number] = [10 ** Math.floor(Math.log10(lo)), 10 ** Math.ceil(Math.log10(hi))];
  return (
    <ChartCard id="memory" title="GPU memory" desc={`Peak device memory of the median run, MiB, log–log; above the diagonal ${names.b} used more.${rows.filter((r) => r.a.mem === 0).length ? ` Left out: ${rows.filter((r) => r.a.mem === 0).length} instances on which ${names.a} stayed on the CPU (no GPU memory).` : ""}`}>
      <ResponsiveContainer width="100%" height={height}>
        <ScatterChart margin={{ top: 8, right: 12, bottom: 22, left: 4 }}>
          <CartesianGrid stroke={C.line} />
          <XAxis type="number" dataKey="x" scale="log" domain={dom} ticks={decades(dom[0], dom[1])} tickFormatter={fmtDec} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} allowDataOverflow
            label={{ value: `${names.a} (MiB)`, position: "insideBottom", offset: -14, fill: C.ink3, fontSize: 12 }} />
          <YAxis type="number" dataKey="y" scale="log" domain={dom} ticks={decades(dom[0], dom[1])} tickFormatter={fmtDec} tick={tick} axisLine={false} tickLine={false} width={52} allowDataOverflow
            label={{ value: `${names.b} (MiB)`, angle: -90, position: "insideLeft", offset: 6, fill: C.ink3, fontSize: 12, style: { textAnchor: "middle" } }} />
          <ZAxis range={[54, 54]} />
          <ReferenceLine segment={[{ x: dom[0], y: dom[0] }, { x: dom[1], y: dom[1] }]} stroke={C.ink3} />
          <Tooltip cursor={false} content={({ payload }) => { const p = payload?.[0]?.payload as { r: Row } | undefined; return p ? <Tip><p className="font-semibold text-ink">{p.r.instance}</p><p>{names.a}: {mib(p.r.a.mem)}</p><p>{names.b}: {mib(p.r.b.mem)}</p></Tip> : null; }} />
          <Scatter name="instances" data={pts} fill={C.ink2} shape={Dot(C.ink2)} isAnimationActive={false} />
        </ScatterChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** Outcome counts per solver, labelled status colors. */
export function Outcomes({ s, names, kinds }: { s: Summary; names: Names; kinds: { key: keyof Summary["outcomes"]["a"]; label: string; color: string }[] }) {
  const data = [{ who: names.a, ...s.outcomes.a }, { who: names.b, ...s.outcomes.b }];
  return (
    <ChartCard id="outcomes" title="Solved, failed and timed out" desc={`Outcomes of the ${s.n} instances in the selection.`}
      data={<MiniTable head={["", ...kinds.map((k) => k.label)]} rows={data.map((d) => [d.who, ...kinds.map((k) => (d as unknown as Record<string, number>)[k.key])])} />}>
      <ResponsiveContainer width="100%" height={170}>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 12, bottom: 4, left: 4 }} barCategoryGap="30%">
          <CartesianGrid stroke={C.line} horizontal={false} />
          <XAxis type="number" domain={[0, s.n]} allowDecimals={false} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} />
          <YAxis type="category" dataKey="who" width={112} tick={{ ...tick, fontFamily: "inherit", fill: C.ink2 }} axisLine={false} tickLine={false} />
          <Tooltip cursor={{ fill: "rgb(var(--ink) / 0.04)" }} content={({ payload, label }) => payload?.length ? <Tip><p className="font-semibold text-ink">{label}</p>{payload.map((p) => <p key={String(p.dataKey)}>{p.name}: {String(p.value)}</p>)}</Tip> : null} />
          <Legend verticalAlign="bottom" height={30} iconType="square" wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          {kinds.map((k, i) => (
            <Bar key={k.key} dataKey={k.key} name={k.label} stackId="o" fill={k.color} stroke={C.surface} strokeWidth={2} isAnimationActive={false}
              radius={i === kinds.length - 1 ? [0, 4, 4, 0] : 0} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}

/** SGM10 per problem family. */
export function Families({ rows, names }: { rows: Row[]; names: Names }) {
  const fs = familyStats(rows);
  const vals = fs.flatMap((f) => [f.sgmA, f.sgmB]).filter((x) => x > 0);
  const dom: [number, number] = [10 ** Math.floor(Math.log10(Math.max(Math.min(...vals), 0.1))), 10 ** Math.ceil(Math.log10(Math.max(...vals)))];
  return (
    <ChartCard id="families" title="Problem families" desc="SGM₁₀ of counted seconds per family (log scale); the number of instances is in brackets."
      data={<MiniTable head={["family", "instances", `${names.a} SGM₁₀`, `${names.b} SGM₁₀`, `${names.a} solved`, `${names.b} solved`]} rows={fs.map((f) => [f.family, f.n, secs(f.sgmA), secs(f.sgmB), f.aSolved, f.bSolved])} />}>
      <ResponsiveContainer width="100%" height={Math.max(220, fs.length * 44 + 60)}>
        <BarChart data={fs.map((f) => ({ ...f, label: `${f.family} (${f.n})` }))} layout="vertical" margin={{ top: 4, right: 16, bottom: 4, left: 4 }} barGap={2} barCategoryGap="22%">
          <CartesianGrid stroke={C.line} horizontal={false} />
          <XAxis type="number" scale="log" domain={dom} ticks={decades(dom[0], dom[1])} tickFormatter={fmtDec} tick={tick} axisLine={{ stroke: C.line }} tickLine={false} allowDataOverflow />
          <YAxis type="category" dataKey="label" width={190} tick={{ fontSize: 11.5, fill: C.ink2 }} axisLine={false} tickLine={false} interval={0} />
          <Tooltip cursor={{ fill: "rgb(var(--ink) / 0.04)" }} content={({ payload, label }) => payload?.length ? <Tip><p className="font-semibold text-ink">{label}</p><p>{names.a}: {secs(payload[0]?.value as number)}</p><p>{names.b}: {secs(payload[1]?.value as number)}</p></Tip> : null} />
          <Legend verticalAlign="top" height={26} iconType="square" wrapperStyle={{ fontSize: 12, color: C.ink2 }} />
          <Bar dataKey="sgmA" name={names.a} fill={C.cusky} radius={[0, 4, 4, 0]} isAnimationActive={false} />
          <Bar dataKey="sgmB" name={names.b} fill={C[names.bSeries]} radius={[0, 4, 4, 0]} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  );
}
