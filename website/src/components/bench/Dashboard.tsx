"use client";
import { useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { H73, P75 } from "@/lib/data";
import {
  PENALTY, rowsFor, SETTINGS, SOLVERS, summarize, viewKey, OUTCOME_LABEL,
  type Experiment, type Norm, type Outcome, type Row, type Selection, type Setting, type TimeMeasure,
} from "@/lib/bench-model";
import { int, mib, ratio, sci, secs } from "@/lib/format";
import InfoTip from "../InfoTip";
import { CheckIcon, ClockIcon, DownloadIcon, SearchIcon, XMark, AlertIcon } from "../Icons";
import { AccuracyRuntime, C, Families, Memory, Outcomes, Profile, RuntimeScatter, SgmTotals, SpeedupHistogram, type Names } from "./Charts";

// ------------------------------------------------------------------------------------------------ small controls
function Segmented<T extends string>({ label, value, options, onChange, testid }: {
  label: string; value: T; options: { value: T; label: string; disabled?: boolean; title?: string }[]; onChange: (v: T) => void; testid: string;
}) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const enabled = options.map((o, i) => (o.disabled ? -1 : i)).filter((i) => i >= 0);
  const move = (dir: number) => {
    const cur = options.findIndex((o) => o.value === value), pos = enabled.indexOf(cur);
    const nxt = enabled[(pos + dir + enabled.length) % enabled.length];
    onChange(options[nxt].value); refs.current[nxt]?.focus();
  };
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex flex-wrap rounded-lg border border-line bg-surface-2/60 p-1" data-testid={testid}
      onKeyDown={(e: KeyboardEvent) => { if (e.key === "ArrowRight" || e.key === "ArrowDown") { e.preventDefault(); move(1); } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") { e.preventDefault(); move(-1); } }}>
      {options.map((o, i) => (
        <button key={o.value} ref={(el) => { refs.current[i] = el; }} type="button" role="radio" aria-checked={value === o.value}
          tabIndex={value === o.value ? 0 : -1} disabled={o.disabled} title={o.title} onClick={() => onChange(o.value)} data-value={o.value}
          className={`rounded-md px-3 py-1.5 text-sm transition disabled:cursor-not-allowed disabled:opacity-40 ${value === o.value ? "bg-surface font-medium text-ink shadow-card" : "text-ink-2 hover:text-ink"}`}>
          {o.label}
        </button>
      ))}
    </div>
  );
}
const Field = ({ label, tip, children }: { label: string; tip?: ReactNode; children: ReactNode }) => (
  <div className="flex min-w-0 flex-col gap-1.5">
    <span className="flex items-center gap-1 text-[0.72rem] font-medium uppercase tracking-[0.12em] text-ink-3">{label}{tip && <InfoTip label={`About: ${label}`}>{tip}</InfoTip>}</span>
    {children}
  </div>
);
const selectCls = "h-9 rounded-lg border border-line bg-surface px-2.5 text-sm text-ink focus-visible:outline focus-visible:outline-2";

function OutcomeBadge({ o }: { o: Outcome }) {
  const map: Record<Outcome, { icon: ReactNode; cls: string; short: string }> = {
    ok: { icon: <CheckIcon size={13} />, cls: "text-ok", short: "solved" },
    inaccurate: { icon: <AlertIcon size={13} />, cls: "text-warn", short: "a" },
    failed: { icon: <XMark size={13} />, cls: "text-bad", short: "not solved" },
    timeout: { icon: <ClockIcon size={13} />, cls: "text-bad", short: "time-out" },
    reduced: { icon: <AlertIcon size={13} />, cls: "text-warn", short: "reduced" },
    numerical: { icon: <XMark size={13} />, cls: "text-bad", short: "num. diff." },
  };
  const m = map[o];
  return <span className={`inline-flex items-center gap-1 text-[0.72rem] ${m.cls}`} title={OUTCOME_LABEL[o]}>{m.icon}{m.short}</span>;
}

// ------------------------------------------------------------------------------------------------------ export
function download(name: string, mime: string, text: string) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
const csvq = (v: unknown) => { const s = v == null ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
function flatRows(rows: Row[], names: Names) {
  const k = (s: string) => s.split(" ")[0].toLowerCase();
  return rows.map((r) => ({
    instance: r.instance, family: r.family, m: r.m, n_max: r.n,
    [`${k(names.a)}_counted_time_s`]: r.a.counted, [`${k(names.a)}_time_s`]: r.a.time, [`${k(names.a)}_outcome`]: r.a.outcome, [`${k(names.a)}_max_dimacs`]: r.a.err, [`${k(names.a)}_gpu_mem_mib`]: r.a.mem, [`${k(names.a)}_status`]: r.a.status, [`${k(names.a)}_runs`]: r.a.runs,
    [`${k(names.b)}_counted_time_s`]: r.b.counted, [`${k(names.b)}_time_s`]: r.b.time, [`${k(names.b)}_outcome`]: r.b.outcome, [`${k(names.b)}_max_dimacs`]: r.b.err, [`${k(names.b)}_gpu_mem_mib`]: r.b.mem, [`${k(names.b)}_status`]: r.b.status, [`${k(names.b)}_runs`]: r.b.runs,
    speedup: r.speedup, note: r.note ?? "",
  }));
}

// ------------------------------------------------------------------------------------------------------- main
type SortKey = "instance" | "family" | "m" | "n" | "a" | "b" | "speedup" | "aerr" | "berr" | "amem" | "bmem";
const STATUS_FILTERS: Record<Experiment, { value: string; label: string; f: (r: Row) => boolean }[]> = {
  plato75: [
    { value: "all", label: "All outcomes", f: () => true },
    { value: "both", label: "Both solved", f: (r) => r.a.solved && r.b.solved },
    { value: "a", label: "Only cuSKY solved", f: (r) => r.a.solved && !r.b.solved },
    { value: "b", label: "Only cuLoRADS solved", f: (r) => !r.a.solved && r.b.solved },
    { value: "none", label: "Neither solved", f: (r) => !r.a.solved && !r.b.solved },
    { value: "timeout", label: "Any time-out", f: (r) => r.a.outcome === "timeout" || r.b.outcome === "timeout" },
  ],
  historical73: [
    { value: "all", label: "All statuses", f: () => true },
    { value: "same", label: "Same status", f: (r) => r.a.status === r.b.status },
    { value: "diff", label: "Different status", f: (r) => r.a.status !== r.b.status },
    { value: "a", label: "cuSKY not OPTIMAL", f: (r) => r.a.status !== "OPTIMAL" },
    { value: "b", label: "BRISK not OPTIMAL", f: (r) => r.b.status !== "OPTIMAL" },
  ],
};

export default function Dashboard() {
  const [exp, setExp] = useState<Experiment>("plato75");
  const [setting, setSetting] = useState<Setting>("A");
  const [norm, setNorm] = useState<Norm>("node3");
  const [time, setTime] = useState<TimeMeasure>("e2e");
  const [q, setQ] = useState("");
  const [family, setFamily] = useState("all");
  const [status, setStatus] = useState("all");
  const [sort, setSort] = useState<{ key: SortKey; dir: 1 | -1 }>({ key: "b", dir: -1 });
  const [picked, setPicked] = useState<string | null>(null);

  const changeExp = (e: Experiment) => { setExp(e); setSetting(SETTINGS[e][0].key); setStatus("all"); setFamily("all"); setPicked(null); };
  // (a setting of the other experiment never reaches the model, even for one render)
  const eff: Setting = SETTINGS[exp].some((x) => x.key === setting) ? setting : SETTINGS[exp][0].key;
  const sel: Selection = { exp, setting: eff, norm: exp === "plato75" ? norm : "sum", time: exp === "plato75" ? time : "e2e" };
  const names: Names = { a: SOLVERS[exp].a.name, b: SOLVERS[exp].b.name, bSeries: SOLVERS[exp].b.series };
  const all = useMemo(() => rowsFor(sel), [exp, eff, norm, time]); // eslint-disable-line react-hooks/exhaustive-deps
  const families = useMemo(() => Array.from(new Set(all.map((r) => r.family))).sort(), [all]);
  const sf = STATUS_FILTERS[exp].find((s) => s.value === status) ?? STATUS_FILTERS[exp][0];
  const rows = useMemo(() => all.filter((r) => (family === "all" || r.family === family) && sf.f(r) && (!q.trim() || r.instance.toLowerCase().includes(q.trim().toLowerCase()))),
    [all, family, sf, q]);
  const s = useMemo(() => summarize(rows), [rows]);
  const filtered = rows.length !== all.length;

  const sorted = useMemo(() => {
    const val = (r: Row): number | string => {
      switch (sort.key) {
        case "instance": return r.instance.toLowerCase(); case "family": return r.family; case "m": return r.m ?? -1; case "n": return r.n ?? -1;
        case "a": return r.a.counted; case "b": return r.b.counted; case "speedup": return r.speedup ?? -1;
        case "aerr": return r.a.err ?? Infinity; case "berr": return r.b.err ?? Infinity; case "amem": return r.a.mem ?? -1; case "bmem": return r.b.mem ?? -1;
      }
    };
    return [...rows].sort((x, y) => { const a = val(x), b = val(y); return (a < b ? -1 : a > b ? 1 : 0) * sort.dir; });
  }, [rows, sort]);

  const thresholds = exp === "plato75" ? (eff === "A" ? [1e-4, 1e-2] : [P75.views[viewKey(eff, norm)].threshold as number]) : [];
  const view = exp === "plato75" ? P75.views[viewKey(eff, norm)] : null;
  const hist = exp === "historical73" ? H73.settings[eff as "1e-8" | "1e-6"] : null;
  const isA = exp === "plato75" && eff === "A";
  const kinds = exp === "plato75"
    ? [{ key: "ok" as const, label: "solved", color: C.ok }, ...(isA ? [{ key: "inaccurate" as const, label: "error > 1e-4 (a)", color: C.warn }] : []), { key: "failed" as const, label: isA ? "failed or > 1e-2 (f)" : "not solved", color: C.bad }, { key: "timeout" as const, label: "time-out", color: C.ink3 }]
    : [{ key: "ok" as const, label: "OPTIMAL", color: C.ok }, { key: "reduced" as const, label: "reduced accuracy", color: C.warn }, { key: "numerical" as const, label: "numerical difficulties", color: C.bad }];

  const exportName = `cusky-benchmark_${exp}_${eff}${exp === "plato75" ? `_${norm}_${time}` : ""}${filtered ? "_filtered" : ""}`;
  const meta = () => ({
    experiment: exp === "plato75" ? P75.title : H73.title, setting: SETTINGS[exp].find((x) => x.key === eff)?.label,
    normalization: exp === "plato75" ? (norm === "node3" ? "node3 (official): 1 + max|b_i|, 1 + max|C_ij|" : "sum: 1 + sum|b_i|, 1 + sum|C_ij|") : H73.rules.errors,
    timeMeasure: exp === "plato75" ? (time === "e2e" ? "end-to-end process wall time" : "the solver's own reported time") : H73.rules.time,
    penaltySeconds: exp === "plato75" ? PENALTY : null, filters: { search: q, family, status }, instances: rows.length,
    source: exp === "plato75" ? P75.source : H73.source,
  });
  const sortBtn = (key: SortKey, label: ReactNode, align: "left" | "right" = "right") => (
    <th scope="col" aria-sort={sort.key === key ? (sort.dir === 1 ? "ascending" : "descending") : "none"} className={`px-3 py-2.5 font-semibold text-ink ${align === "right" ? "text-right" : "text-left"}`}>
      <button type="button" data-testid={`sort-${key}`} onClick={() => setSort((p) => ({ key, dir: p.key === key ? (p.dir === 1 ? -1 : 1) : key === "instance" || key === "family" ? 1 : -1 }))}
        className={`inline-flex items-center gap-1 whitespace-nowrap hover:text-crimson-ink ${align === "right" ? "flex-row-reverse" : ""}`}>
        {label}<span aria-hidden className={`text-[0.7rem] ${sort.key === key ? "text-crimson" : "text-ink-3/50"}`}>{sort.key === key ? (sort.dir === 1 ? "▲" : "▼") : "↕"}</span>
      </button>
    </th>
  );

  return (
    <div className="space-y-8" data-testid="dashboard">
      {/* the one control row: everything below follows it */}
      <div className="card space-y-4 p-4 sm:p-5">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-4">
          <Field label="Experiment" tip="The 75-instance comparison with cuLoRADS 1.1.0 is the current benchmark; the 73-instance comparison with BRISK 1.6.5 is an earlier campaign, shown separately.">
            <Segmented label="Experiment" testid="ctl-experiment" value={exp} onChange={changeExp}
              options={[{ value: "plato75", label: "75 instances · vs cuLoRADS" }, { value: "historical73", label: "73 instances · vs BRISK (historical)" }]} />
          </Field>
          <Field label="Accuracy" tip={exp === "plato75"
            ? "PLATO-style: each solver's default, results flagged by their error (a > 1e-4 counts its time; f > 1e-2 counts 10,800 s). 1e-4, 1e-6, 1e-8: each solver set to that tolerance; solved only if the independently recomputed max DIMACS error is at most the threshold."
            : "The historical campaign ran both solvers at 1e-8 (BRISK's default) and 1e-6 (-acc low). 1e-4 was not run."}>
            <Segmented label="Accuracy" testid="ctl-accuracy" value={eff} onChange={setSetting}
              options={exp === "plato75"
                ? [{ value: "A", label: "PLATO-style" }, { value: "B", label: "1e-4" }, { value: "C", label: "1e-6" }, { value: "D", label: "1e-8" }]
                : [{ value: "A", label: "PLATO-style", disabled: true, title: "Not part of this campaign" }, { value: "B", label: "1e-4", disabled: true, title: "Not run in this campaign" }, { value: "1e-6", label: "1e-6" }, { value: "1e-8", label: "1e-8" }]} />
          </Field>
          {exp === "plato75" && (
            <>
              <Field label="Error normalization" tip="node3 (the 7th DIMACS Challenge's definition, which PLATO cites) divides by 1 + max|b_i| and 1 + max|C_ij|. Both solvers print errors divided by 1 + Σ|b_i| and 1 + Σ|C_ij| instead, which is more lenient.">
                <Segmented label="Error normalization" testid="ctl-norm" value={norm} onChange={setNorm} options={[{ value: "node3", label: "Official (node3)" }, { value: "sum", label: "Sum" }]} />
              </Field>
              <Field label="Time" tip="End to end: the solver process's wall time (for cuLoRADS inside its container, excluding the container's start). Reported: each solver's own printed time, as PLATO lists; cuLoRADS's excludes reading the input and its start-up.">
                <Segmented label="Time measure" testid="ctl-time" value={time} onChange={setTime} options={[{ value: "e2e", label: "End to end" }, { value: "reported", label: "Solver-reported" }]} />
              </Field>
            </>
          )}
        </div>
        <div className="flex flex-wrap items-end gap-x-4 gap-y-3 border-t border-line pt-4">
          <Field label="Search">
            <label className="relative block">
              <span className="sr-only">Search instances</span>
              <SearchIcon size={15} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-3" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="instance name" className={`${selectCls} w-52 pl-8`} data-testid="ctl-search" />
            </label>
          </Field>
          <Field label="Family">
            <select value={family} onChange={(e) => setFamily(e.target.value)} className={selectCls} data-testid="ctl-family" aria-label="Problem family">
              <option value="all">All families</option>
              {families.map((f) => <option key={f} value={f}>{f}</option>)}
            </select>
          </Field>
          <Field label="Status">
            <select value={status} onChange={(e) => setStatus(e.target.value)} className={selectCls} data-testid="ctl-status" aria-label="Solver status">
              {STATUS_FILTERS[exp].map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
          </Field>
          {filtered && (
            <button type="button" className="btn-ghost h-9 py-0" onClick={() => { setQ(""); setFamily("all"); setStatus("all"); }} data-testid="ctl-reset">Reset filters</button>
          )}
          <p className="ml-auto text-sm text-ink-3" aria-live="polite" data-testid="row-count">{rows.length} of {all.length} instances</p>
        </div>
      </div>

      {/* the selection in words */}
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 text-sm text-ink-2">
        <span className="chip">{exp === "plato75" ? `${P75.dates} · current` : "2026-11-13/14 · historical"}</span>
        <span>{exp === "plato75" ? `${view?.title}; ${norm === "node3" ? "official (node3)" : "sum-normalized"} errors; ${time === "e2e" ? "end-to-end" : "solver-reported"} times. Configurations: cuSKY ${view?.configs.cusky}, cuLoRADS ${view?.configs.culorads}.` : `${hist?.label}. Median of 2–3 runs; sums and SGMs over all 73 instances without penalties.`}</span>
      </div>

      {/* summary */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="summary">
        <div className="card p-5" data-testid="sum-sgm">
          <p className="text-sm font-medium text-ink">SGM₁₀ {filtered && <span className="text-ink-3">(filtered)</span>}</p>
          <div className="mt-3 space-y-1.5">
            <p className="flex items-baseline justify-between gap-3"><span className="flex items-center gap-2 text-sm text-ink-2"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: C.cusky }} />{names.a}</span><span className="pnum text-xl font-semibold text-ink" data-testid="sgm-a">{secs(s.sgmA)}</span></p>
            <p className="flex items-baseline justify-between gap-3"><span className="flex items-center gap-2 text-sm text-ink-2"><span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: C[names.bSeries] }} />{names.b}</span><span className="pnum text-xl font-semibold text-ink" data-testid="sgm-b">{secs(s.sgmB)}</span></p>
          </div>
          <p className="mt-3 text-xs text-ink-3">ratio <span className="font-medium text-ink-2" data-testid="sgm-ratio">{ratio(s.ratio)}</span>{s.ratio != null && (s.ratio >= 1 ? ` in ${names.a}'s favor` : ` in ${names.b}'s favor`)}</p>
        </div>
        <div className="card p-5" data-testid="sum-solved">
          <p className="text-sm font-medium text-ink">{exp === "plato75" ? (isA ? "Accurate (≤ 1e-4) / flagged" : "Solved to the threshold") : "Ended OPTIMAL"}</p>
          <div className="mt-3 space-y-1.5 text-sm">
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.a}</span><span className="pnum font-semibold text-ink" data-testid="solved-a">{isA ? `${s.outcomes.a.ok} / ${s.outcomes.a.inaccurate + s.outcomes.a.failed + s.outcomes.a.timeout}` : s.outcomes.a.ok} <span className="font-normal text-ink-3">of {s.n}</span></span></p>
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.b}</span><span className="pnum font-semibold text-ink" data-testid="solved-b">{isA ? `${s.outcomes.b.ok} / ${s.outcomes.b.inaccurate + s.outcomes.b.failed + s.outcomes.b.timeout}` : s.outcomes.b.ok} <span className="font-normal text-ink-3">of {s.n}</span></span></p>
          </div>
          <p className="mt-3 text-xs text-ink-3">{isA ? "flags: a (error > 1e-4), f (> 1e-2 or failed), t (time-out)" : exp === "plato75" ? `recomputed max DIMACS error ≤ ${sci(thresholds[0], 0)}` : "the solvers' own statuses"}</p>
        </div>
        <div className="card p-5" data-testid="sum-total">
          <p className="text-sm font-medium text-ink">Total counted time</p>
          <div className="mt-3 space-y-1.5 text-sm">
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.a}</span><span className="pnum font-semibold text-ink">{secs(s.sumA)}</span></p>
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.b}</span><span className="pnum font-semibold text-ink">{secs(s.sumB)}</span></p>
          </div>
          <p className="mt-3 text-xs text-ink-3">{exp === "plato75" ? `unsolved results count ${int(PENALTY)} s` : `ratio ${ratio(s.sumB / s.sumA)}`}</p>
        </div>
        <div className="card p-5" data-testid="sum-faster">
          <p className="text-sm font-medium text-ink">Head to head</p>
          <div className="mt-3 space-y-1.5 text-sm">
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.a} faster</span><span className="pnum font-semibold text-ink" data-testid="faster-a">{s.aFaster} <span className="font-normal text-ink-3">of {s.bothSolved}</span></span></p>
            <p className="flex justify-between gap-3"><span className="text-ink-2">{names.b} faster</span><span className="pnum font-semibold text-ink" data-testid="faster-b">{s.bFaster} <span className="font-normal text-ink-3">of {s.bothSolved}</span></span></p>
          </div>
          <p className="mt-3 text-xs text-ink-3">instances both solve{exp === "plato75" ? `; median GPU memory ${mib(s.memMedian.a)} vs ${mib(s.memMedian.b)}` : ""}</p>
        </div>
      </div>

      {rows.length === 0 ? (
        <p className="card p-10 text-center text-ink-3">No instance matches these filters.</p>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <SgmTotals s={s} names={names} />
          <Outcomes s={s} names={names} kinds={kinds} />
          <RuntimeScatter rows={rows} names={names} penalty={PENALTY} onPick={(i) => { setPicked(i); document.getElementById(`row-${i}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); }} />
          <SpeedupHistogram rows={rows} names={names} />
          <Profile rows={rows} names={names} />
          <AccuracyRuntime rows={rows} names={names} thresholds={thresholds} normLabel={exp === "plato75" ? (norm === "node3" ? "official normalization" : "sum normalization") : "BRISK's sum normalization"} />
          <Memory rows={rows} names={names} height={Math.max(330, new Set(rows.map((r) => r.family)).size * 44 + 30)} />
          <Families rows={rows} names={names} />
        </div>
      )}

      {/* the table: every value of every chart */}
      <section aria-labelledby="table-title" className="card overflow-hidden" id="table">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
          <div>
            <h3 id="table-title" className="font-sans text-[0.98rem] font-semibold text-ink">All instances</h3>
            <p className="text-xs text-ink-3">Times are the median run&apos;s; {exp === "plato75" ? "an unsolved result shows its own time and counts the penalty" : "errors as BRISK prints them (sum normalization)"}. Click a column to sort.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-ghost py-2" data-testid="export-csv"
              onClick={() => { const fr = flatRows(sorted, names); const head = Object.keys(fr[0] ?? {}); download(`${exportName}.csv`, "text/csv", [`# ${JSON.stringify(meta())}`, head.join(","), ...fr.map((r) => head.map((h) => csvq((r as Record<string, unknown>)[h])).join(","))].join("\n") + "\n"); }}>
              <DownloadIcon size={15} /> CSV
            </button>
            <button type="button" className="btn-ghost py-2" data-testid="export-json"
              onClick={() => download(`${exportName}.json`, "application/json", JSON.stringify({ meta: meta(), rows: flatRows(sorted, names) }, null, 1))}>
              <DownloadIcon size={15} /> JSON
            </button>
          </div>
        </div>
        <div className="max-h-[42rem] overflow-auto">
          <table className="w-full min-w-[980px] text-sm" data-testid="bench-table">
            <thead className="sticky top-0 z-10 bg-surface shadow-[0_1px_0_rgb(var(--line))]">
              <tr className="text-xs">
                {sortBtn("instance", "Instance", "left")}{sortBtn("family", "Family", "left")}{sortBtn("m", "m")}{sortBtn("n", "largest n")}
                {sortBtn("a", <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-[2px]" style={{ background: C.cusky }} />{names.a}</span>)}
                {sortBtn("b", <span className="inline-flex items-center gap-1.5"><span className="h-2 w-2 rounded-[2px]" style={{ background: C[names.bSeries] }} />{names.b.split(" ")[0]}</span>)}
                {sortBtn("speedup", "Speed-up")}{sortBtn("aerr", `${names.a} error`)}{sortBtn("berr", `${names.b.split(" ")[0]} error`)}
                {exp === "plato75" && <>{sortBtn("amem", `${names.a} GPU`)}{sortBtn("bmem", `${names.b.split(" ")[0]} GPU`)}</>}
              </tr>
            </thead>
            <tbody className="tnum text-ink-2">
              {sorted.map((r) => (
                <tr key={r.instance} id={`row-${r.instance}`} className={`border-b border-line/60 transition-colors hover:bg-surface-2/60 ${picked === r.instance ? "bg-crimson/[0.06]" : ""}`}>
                  <th scope="row" className="sticky left-0 bg-surface px-3 py-2 text-left font-mono text-[0.8rem] font-normal text-ink">
                    {r.instance}{r.note && <span className="ml-1 text-warn" title={r.note}>†</span>}
                  </th>
                  <td className="whitespace-nowrap px-3 py-2 text-xs">{r.family}</td>
                  <td className="px-3 py-2 text-right">{int(r.m)}</td>
                  <td className="px-3 py-2 text-right">{int(r.n)}</td>
                  {[r.a, r.b].map((sd, i) => (
                    <td key={i} className="px-3 py-2 text-right" title={sd.counted !== sd.time ? `counted ${secs(sd.counted)}` : undefined}>
                      <div className="text-ink">{secs(sd.time)}</div><OutcomeBadge o={sd.outcome} />
                    </td>
                  ))}
                  <td className="px-3 py-2 text-right font-medium text-ink">{r.speedup != null ? ratio(r.speedup) : <span className="text-ink-3">—</span>}</td>
                  <td className="px-3 py-2 text-right font-mono text-[0.78rem]">{sci(r.a.err)}</td>
                  <td className="px-3 py-2 text-right font-mono text-[0.78rem]">{sci(r.b.err)}</td>
                  {exp === "plato75" && [r.a.mem, r.b.mem].map((m, i) => (
                    <td key={`m${i}`} className="whitespace-nowrap px-3 py-2 text-right">{m === 0 ? <span className="text-xs text-ink-3" title="No GPU memory was used: the problem stayed on the CPU (CUDA was not started)">CPU only</span> : mib(m)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {exp === "historical73" && <p className="border-t border-line px-5 py-3 text-xs text-ink-3">† hamming_8_3_4 was solved from an incorrectly converted input (a sign error), not PLATO&apos;s hamming_8_3_4. The instance takes about 1 s.</p>}
      </section>
    </div>
  );
}
