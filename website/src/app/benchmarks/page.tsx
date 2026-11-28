import type { Metadata } from "next";
import Link from "next/link";
import Dashboard from "@/components/bench/Dashboard";
import StructuredAB from "@/components/bench/StructuredAB";
import { ST75 } from "@/lib/structured";
import TeX from "@/components/TeX";
import { Callout, MoreLink, PageHeader, SectionTitle } from "@/components/ui";
import { DownloadIcon } from "@/components/Icons";
import { BREAKDOWN_LABEL, BRISK75, P75 } from "@/lib/data";
import { hours, int, ratio, secs } from "@/lib/format";
import { CULORADS, PLATO, blob, tree } from "@/lib/site";

export const metadata: Metadata = { title: "Benchmarks" };

const DOWNLOADS = [
  { file: "structured75_instances.csv", what: "75 instances × 3 accuracies × 2 arms of the structured Direct-IPM comparison: times, statuses, DIMACS errors, the path's use" },
  { file: "structured75.json", what: "the same with the summaries and source checksums" },
  { file: "plato75_instances.csv", what: "75 instances × 4 views, both solvers: counted and raw times, flags, DIMACS errors, GPU memory, statuses" },
  { file: "plato75.json", what: "the same with the view summaries, configurations, the oracle table, audits and source checksums" },
  { file: "brisk75_instances.csv", what: "75 instances × 3 tolerances: BRISK 1.6.5 and cuSKY times, statuses, errors" },
  { file: "brisk75.json", what: "the same with the campaign's summaries" },
  { file: "PLATO-H200-default-runs.csv", what: "900 ordinary-settings runs, including all six checked residuals, elapsed time and input hashes" },
  { file: "PLATO-H200-by-instance.csv", what: "225 instance/tolerance comparisons across builds and presets" },
  { file: "plato75_runs.csv", what: "Every timed cuSKY and cuLoRADS run used in the GPU comparison" },
  { file: "brisk75_runs.json", what: "All matched BRISK and cuSKY measurements, hardware records and checked residuals" },
  { file: "structured75_runs.csv", what: "Individual runs with the structured path off and on" },
  { file: "structured75_checks.csv", what: "Independent verification outputs for the 450 structured experiment cells" },
  { file: "structured75_pairs.json", what: "Input and build hashes, physical allocation and order for each structured pair" },
  { file: "audit_summary.json", what: "Ordinary settings, compiler controls, deadline checks and timing variability" },
  { file: "audit-measurements.zip", what: "Raw numerical measurements and checker outputs for the H200 tolerance audit" },
  { file: "cuSKY-H200-comparison.pdf", what: "Chinese report on the solver fixes and H200 measurements" },
  { file: "SHA256SUMS", what: "SHA-256 checksums of the downloads" },
];

export default function Benchmarks() {
  const A = P75.views.A, sens = P75.sensitivityErr6InCone;
  const oracles = Object.values(P75.oracle).sort((a, b) => b.threshold - a.threshold);
  const views = ["A", "B", "C", "D"] as const;
  const cuskyFirst = views.every((v) => P75.views[v].winner === "cuSKY");
  const cuskySameErr6 = views.every((v) => sens[v].sgm.cusky === P75.views[v].sgm.cusky && sens[v].solved.cusky === P75.views[v].solved.cusky);
  const qual = (v: "B" | "C" | "D", src: "main" | "sens") => (src === "main" ? P75.views[v].solved.culorads : sens[v].solved.culorads);
  const comps = Object.entries(P75.breakdown.components).sort((a, b) => b[1].share - a[1].share);
  return (
    <>
      <PageHeader eyebrow="Benchmarks" title="Interactive benchmark dashboard"
        lead={<>cuSKY was compared with {CULORADS.name} {CULORADS.version} and with BRISK 1.6.5 on all 75 instances of{" "}
          <a className="link" href={PLATO.url}>PLATO&apos;s sparse-SDP benchmark</a>. Each run used 12 pinned AMD EPYC 9374F CPU cores.
          cuSKY and cuLoRADS used an NVIDIA H200 GPU. BRISK ran on the same cores as its paired cuSKY run. The cuLoRADS reference came from an earlier campaign on the same hardware models.</>} />

      <div className="container-page py-12">
        <Dashboard />
      </div>

      <div className="container-page space-y-8 py-12">
        <section aria-labelledby="ordinary" className="space-y-6">
          <SectionTitle id="ordinary" eyebrow="Default solver settings" title="Time to solve at the default tolerance"
            lead="End-to-end wall time on all 75 inputs with 12 threads and solution output. Each cell uses the mean of two repetitions (the two-sample median). SGM₁₀ includes all measured times. The performance dashboard above uses the direct-IPM GPU preset." />
          <div className="card overflow-x-auto p-6"><table className="w-full text-left text-sm">
            <thead><tr><th>Tolerance</th><th>Before fixes · SGM₁₀</th><th>Current · SGM₁₀</th><th>Current total</th><th>At target · before / current</th></tr></thead>
            <tbody>{Object.entries(P75.ordinary).map(([tol, row]) => <tr key={tol} className="border-t border-line"><td className="py-2">{tol}{tol === "1e-4" ? " (default)" : ""}</td><td>{secs(row.baseline.raw_sgm)}</td><td>{secs(row.fixed.raw_sgm)}</td><td>{secs(row.fixed.total)}</td><td>{row.baseline.ok} / {row.fixed.ok}</td></tr>)}</tbody>
          </table></div>
        </section>
        <section aria-labelledby="structured" className="space-y-8">
          <SectionTitle id="structured" eyebrow="Structured Direct IPM" title="The structured Newton path on the 75 instances"
            lead={<>On the current build, every instance was run at 1e-4, 1e-6 and 1e-8 twice on the same H200: with the structured path off (A, the general Direct IPM)
              and on (B, <code className="font-mono text-[0.9em]">CUSKY_STRUCT=1</code>){ST75.build ? <>, cuSKY build {ST75.build.tag}</> : null}. Both arms ran in direct-only mode, and
              everything else was identical. Accuracy is judged as on the dashboard: by the DIMACS error, recomputed independently with Z = C − A*(y).</>} />
          <StructuredAB />
          <Callout title="What the structured path does on these instances">
            The path changes a run only where BRISK factors a sparse Schur complement and the detector finds a chain whose order costs fewer flops, or the
            factor is large enough for the GPU. Elsewhere both arms use the general Direct IPM, so the reported differences include run-to-run variation.
            How the path works: <Link className="link" href="/features/#structured">features</Link>; the data:
            {" "}<a className="link" href="/data/structured75_instances.csv">structured75_instances.csv</a>.
          </Callout>
        </section>
      </div>

      <div className="container-page space-y-20 py-12">
        <section aria-labelledby="methodology" className="space-y-10">
          <SectionTitle id="methodology" eyebrow="Methodology" title="How the numbers are made"
            lead={<>The full protocol is <a className="link" href={blob("docs/BENCHMARK_PLATO75.md")}>BENCHMARK_PLATO75.md</a>, and the results with their sources are in <a className="link" href={blob("results/plato75_refresh/README.md")}>results/plato75_refresh</a>.</>} />
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">Shifted geometric mean</h3>
              <p className="text-sm leading-relaxed text-ink-2">PLATO ranks solvers by the shifted geometric mean of their times, with a shift of s = {P75.rules.shift} s, so that very short times do not dominate:</p>
              <TeX display tex={String.raw`\mathrm{SGM}_{10}(t)=\exp\Big(\frac{1}{N}\sum_{i=1}^{N}\log(t_i+10)\Big)-10`} />
              <p className="text-sm leading-relaxed text-ink-2">A ratio compares two solvers&apos; SGMs over the same instances; PLATO lists ratios with 1 for the fastest.</p>
            </div>
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">Failures, flags and time-outs</h3>
              <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-ink-2 marker:text-ink-3">
                <li><strong className="text-ink">PLATO-style view.</strong> cuSKY at 1e-4 and cuLoRADS at 1e-5. A result is flagged <em>a</em> when its DIMACS error exceeds 1e-4 (its time counts) and <em>f</em> when it exceeds 1e-2 or the run failed ({int(P75.rules.penalty)} s, PLATO&apos;s penalty).</li>
                <li><strong className="text-ink">Accuracy-qualified views.</strong> Each solver set to 1e-4, 1e-6 or 1e-8. A result counts as solved only if the run ended within the limit and its independently recomputed DIMACS error is at most the threshold; otherwise it counts {int(P75.rules.penalty)} s. A successful termination still requires an independent accuracy check.</li>
                <li><strong className="text-ink">Time-outs.</strong> Each solver&apos;s own limit was {int(P75.rules.solverTimeLimit)} s, PLATO&apos;s GPU limit; a time-out counts {int(P75.rules.penalty)} s. Counted at 3,600 s instead, cuLoRADS&apos;s view-A SGM₁₀ is {secs(A.sgmTimeout3600?.culorads)} instead of {secs(A.sgm.culorads)}.</li>
                <li><strong className="text-ink">Repeats.</strong> {P75.rules.cell}.</li>
              </ul>
            </div>
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">The DIMACS error</h3>
              <p className="text-sm leading-relaxed text-ink-2">Every saved solution was checked by one independent checker on the original problem data, with Z = C − A*(y). Its six errors are the 7th DIMACS Challenge&apos;s; err1 and err4, for example:</p>
              <TeX display tex={String.raw`\mathrm{err}_1=\frac{\lVert\mathcal{A}(X)-b\rVert_2}{1+\lVert b\rVert_1},\qquad \mathrm{err}_4=\frac{\max\{0,-\lambda_{\min}(Z)\}}{1+\lVert C\rVert_1}`} />
              <p className="text-sm leading-relaxed text-ink-2">with ‖b‖₁ = Σ|b<sub>i</sub>| and ‖C‖₁ = Σ|C<sub>ij</sub>|. The DIMACS error of a solution is the largest |err<sub>j</sub>|, the measure both solvers print. <Link className="link" href="/docs/accuracy/">The definitions in full</Link>.</p>
            </div>
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">Solver configurations</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="border-b border-line text-left text-ink"><th className="py-2 pr-3 font-semibold">config</th><th className="py-2 pr-3 font-semibold">solver</th><th className="py-2 pr-3 font-semibold">tolerance</th><th className="py-2 font-semibold">options</th></tr></thead>
                  <tbody className="text-ink-2">
                    {Object.entries(P75.configs).map(([k, c]) => (
                      <tr key={k} className="border-b border-line/60"><td className="py-1.5 pr-3 font-mono text-xs text-ink">{k}</td><td className="py-1.5 pr-3">{c.solver}</td><td className="py-1.5 pr-3">{c.tolerance}</td><td className="py-1.5 font-mono text-xs">{c.options}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-xs leading-relaxed text-ink-3">cuSKY also ran with its benchmark environment: <code className="break-all font-mono">{P75.solvers.cusky.environment}</code>. cuLoRADS ran its released binary unchanged.</p>
            </div>
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">Hardware and timing</h3>
              <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-ink-2 marker:text-ink-3">
                <li><strong className="text-ink">cuLoRADS comparison</strong> · {P75.hardware.gpu}; {P75.hardware.host}. One run at a time per GPU, on {P75.hardware.nodes} nodes.</li>
                <li><strong className="text-ink">BRISK comparison</strong> · {BRISK75.hardware.gpu}; {BRISK75.hardware.host}.</li>
                <li><strong className="text-ink">End-to-end time</strong> is the solver process&apos;s wall time; for cuLoRADS it runs inside an Ubuntu 22.04 container whose start is excluded (with it, cuLoRADS&apos;s view-A SGM₁₀ is {secs(A.sgmOuter?.culorads)}). <strong className="text-ink">Reported time</strong> is the solver&apos;s own, as PLATO lists; cuLoRADS&apos;s leaves out reading the input and its start-up.</li>
                <li><strong className="text-ink">Against PLATO&apos;s numbers:</strong> PLATO ran cuLoRADS on a B200. Our cuLoRADS times on the H200 are {P75.platoPage.geomean.toFixed(2)}× PLATO&apos;s on average (geometric mean over {P75.platoPage.instances} instances; median {P75.platoPage.median.toFixed(2)}).</li>
              </ul>
            </div>
            <div className="card space-y-3 p-6">
              <h3 className="font-sans text-base font-semibold">Sensitivity checks</h3>
              <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-ink-2 marker:text-ink-3">
                <li><strong className="text-ink">Each solver&apos;s best setting, chosen afterwards.</strong> With the fastest qualifying configuration per instance, cuLoRADS reaches 1e-4 on {oracles[0].cuLoRADS_solved} of 75 instances and cuSKY on {oracles[0].cuSKY_solved}.</li>
                <li><strong className="text-ink">The err6 rule.</strong> The DIMACS definition introduces err6 only for X and Z in the cone; the protocol counts it always. Counted only there, {cuskySameErr6 ? "cuSKY's numbers do not change; " : ""}cuLoRADS&apos;s view-A SGM₁₀ becomes {secs(sens.A.sgm.culorads)} (ratio {ratio(sens.A.sgm.culorads / sens.A.sgm.cusky)} instead of {ratio(A.sgmRatio)}), and it qualifies on {qual("B", "sens")} / {qual("C", "sens")} / {qual("D", "sens")} instances at 1e-4 / 1e-6 / 1e-8 instead of {qual("B", "main")} / {qual("C", "main")} / {qual("D", "main")}.</li>
                <li><strong className="text-ink">Audits.</strong> cuSKY&apos;s repeated runs {(P75.audits.determinismMismatches as unknown[]).length === 0 ? "all agreed" : "did not all agree"} in iterations, status and objective; cuLoRADS&apos;s saved duals were rescaled by an exactly identified power of ten in {(P75.audits.dualScale as Record<string, number>)["True"] ?? 0} of {Object.values(P75.audits.dualScale as Record<string, number>).reduce((a, b) => a + b, 0)} runs. The benchmark used {hours(P75.audits.gpuHours.cuSKY + P75.audits.gpuHours.cuLoRADS)} of H200 time ({hours(P75.audits.gpuHours.cuSKY)} cuSKY, {hours(P75.audits.gpuHours.cuLoRADS)} cuLoRADS).</li>
              </ul>
            </div>
          </div>
          <Callout kind="warn" title="Reading the results">
            {cuskyFirst ? "cuSKY ranks first in every view. " : ""}On the solvers&apos; own reported times, cuLoRADS&apos;s low-rank method is faster on {A.reported.culoradsFaster.length} of
            the {A.reported.bothSolved} instances both solve at the default tolerances, up to {ratio(A.reported.culoradsFaster[0].ratio)} ({A.reported.culoradsFaster[0].instance}); end to end,
            reading the input and start-up remove most of that advantage. Choose the time measure in the dashboard to see both.
          </Callout>
        </section>

        <section aria-labelledby="more" className="grid gap-10 lg:grid-cols-2">
          <div className="space-y-5">
            <SectionTitle id="more" eyebrow="More results" title="Each solver's best configuration" lead="For each instance, the fastest of a solver's four configurations whose median run qualifies. Not a protocol (the choice uses the outcome), but a bound on what tuning could give." />
            <div className="card overflow-x-auto p-1">
              <table className="w-full text-sm tnum">
                <thead><tr className="border-b border-line text-left text-ink"><th className="px-4 py-2.5 font-semibold">DIMACS error ≤</th><th className="px-4 py-2.5 text-right font-semibold">cuSKY solved · SGM₁₀</th><th className="px-4 py-2.5 text-right font-semibold">cuLoRADS solved · SGM₁₀</th></tr></thead>
                <tbody className="text-ink-2">
                  {oracles.map((o) => (
                    <tr key={o.threshold} className="border-b border-line/60 last:border-0"><td className="px-4 py-2">{o.threshold.toExponential(0)}</td><td className="px-4 py-2 text-right">{o.cuSKY_solved} · {secs(o.cuSKY_sgm10)}</td><td className="px-4 py-2 text-right">{o.cuLoRADS_solved} · {secs(o.cuLoRADS_sgm10)}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <div className="space-y-5">
            <SectionTitle eyebrow="More results" title="Where cuSKY's time goes" lead={`Direct-IPM benchmark timers at the default tolerance (${P75.breakdown.note.split(";")[0]}).`} />
            <div className="card p-5">
              <ul className="space-y-2.5">
                {comps.map(([k, c]) => (
                  <li key={k} className="grid grid-cols-[minmax(0,13rem)_1fr_3rem] items-center gap-3 text-sm">
                    <span className="truncate text-ink-2" title={BREAKDOWN_LABEL[k] ?? k}>{BREAKDOWN_LABEL[k] ?? k}</span>
                    <span className="h-2 overflow-hidden rounded-full bg-surface-2"><span className="block h-full rounded-full bg-s-cusky" style={{ width: `${Math.max(1, c.share * 100 / comps[0][1].share)}%` }} /></span>
                    <span className="text-right tnum text-ink">{Math.round(c.share * 100)}%</span>
                  </li>
                ))}
              </ul>
              <p className="mt-4 text-xs text-ink-3">Shares of the summed time over the 75 instances; the bar lengths are relative to the largest share.</p>
            </div>
          </div>
        </section>

        <section aria-labelledby="downloads" className="space-y-6">
          <SectionTitle id="downloads" eyebrow="Data and reproducibility" title="Download the data, rerun the analysis"
            lead={<>The files below are generated from the validated results by <code className="font-mono text-[0.9em]">website/scripts/export-data.mjs</code>, which checks them against the analysis before writing. The dashboard&apos;s CSV and JSON buttons export the current selection.</>} />
          <ul className="grid gap-3 md:grid-cols-2">
            {DOWNLOADS.map((d) => (
              <li key={d.file} className="card flex items-start justify-between gap-4 p-4">
                <div><p className="font-mono text-sm text-ink">{d.file}</p><p className="mt-1 text-xs leading-relaxed text-ink-3">{d.what}</p></div>
                <a className="btn-ghost shrink-0 py-2" href={`/data/${d.file}`} download data-testid="download-link"><DownloadIcon size={15} /> Download</a>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-x-8 gap-y-3">
            <MoreLink href={tree("bench/plato75")}>The benchmark scripts (GitHub)</MoreLink>
            <MoreLink href={tree("results/plato75_refresh")}>The raw results (GitHub)</MoreLink>
            <MoreLink href="/docs/reproducibility/">How to reproduce</MoreLink>
          </div>
          <p className="text-xs text-ink-3">GitHub links need access to the private repository.</p>
        </section>
      </div>
    </>
  );
}
