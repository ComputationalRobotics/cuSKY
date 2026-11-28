import Link from "next/link";
import CodeBlock from "@/components/CodeBlock";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { BRISK75, P75 } from "@/lib/data";
import { PLATO, assetPath, blob, tree } from "@/lib/site";

const S = "reproducibility";

export default function Reproducibility() {
  const fmt = P75.instances.reduce<Record<string, number>>((a, i) => ((a[i.format] = (a[i.format] ?? 0) + 1), a), {});
  return (
    <>
      <H2 slug={S} id="datasets" />
      <p>
        The benchmark uses all {P75.instances.length} instances of <a href={PLATO.url}>Mittelmann&apos;s sparse-SDP benchmark (PLATO)</a>, as {Object.entries(fmt).map(([k, v]) => `${v} ${k}`).join(" and ")} files.
        <code> results/plato75/manifest.csv</code> records each instance&apos;s source, the SHA-256 of the file used, conversions and structure.
      </p>
      <ul>
        <li><strong>Not redistributed.</strong> The instance files and PLATO&apos;s pages and logs belong to their authors; the repository lists their URLs and checksums (<a href={blob("results/plato75/SOURCES.md")}>SOURCES.md</a>).</li>
        <li><strong>prob_2_4_0 and prob_2_4_1</strong> exist only as MATLAB generators; they were generated with PLATO&apos;s scripts in MATLAB R2015b (<code>bench/plato75/gen/</code>).</li>
        <li><strong>hamming_8_3_4</strong> must be the official SeDuMi file: an SDPA conversion used by the earlier campaign has a sign error and is a different problem.</li>
      </ul>

      <H2 slug={S} id="scripts" />
      <table>
        <thead><tr><th>Step</th><th>Scripts</th></tr></thead>
        <tbody>
          <tr><td>Inputs</td><td><code>bench/plato75/make_manifest.py</code>: download, verify and describe the instances</td></tr>
          <tr><td>cuLoRADS</td><td><code>bench/plato75/culorads/*.sbatch</code>: the release, its container (pulled by digest) and smoke tests</td></tr>
          <tr><td>The runs</td><td><code>bench/plato75_current/paired.sbatch</code> recorded the cuLoRADS reference. The current cuSKY measurements use the same hardware models and are imported by <code>import_release.py</code></td></tr>
          <tr><td>Checks</td><td><code>bench/plato75_current/check_pair.sbatch</code>: <code>tools/dimacs_check.py</code> on every saved solution</td></tr>
          <tr><td>Analysis</td><td><code>bench/plato75_current/analyze_pairs.sh</code>: both solvers&apos; runs and checks, then <code>bench/plato75/analyze.py</code> and <code>plato_page_compare.py</code>; the scoring rules are in <code>scoring.py</code>, tested by <code>test_scoring.py</code></td></tr>
          <tr><td>CPU BRISK comparison</td><td><code>bench/plato75_current/brisk_pair.sbatch</code> records the CPU BRISK runs. The website matches their measurements with cuSKY by input hash and tolerance.</td></tr>
          <tr><td>This website&apos;s data</td><td><code>website/scripts/export-data.mjs</code> (<code>npm run data</code>), checked against the analysis</td></tr>
        </tbody>
      </table>
      <CodeBlock caption="recompute the analysis from the runs and checks" code={`bash bench/plato75_current/analyze_pairs.sh     # results/plato75_release/{analysis,err6_in_cone}
cd website && npm run data && npm run verify:data`} />
      <p>The step-by-step procedure, with the cluster paths to change, is in <a href={blob("bench/README.md")}>bench/README.md</a> and <a href={blob("results/plato75/README.md")}>results/plato75/README.md</a>.</p>

      <H2 slug={S} id="hardware" />
      <ul>
        <li><strong>cuLoRADS comparison</strong> {P75.hardware.gpu}; {P75.hardware.host}.</li>
        <li><strong>BRISK comparison</strong> {BRISK75.hardware.gpu}; {BRISK75.hardware.host}.</li>
      </ul>
      <p>cuSKY and cuLoRADS used one GPU per run. Each solver used 12 pinned AMD EPYC 9374F cores.</p>

      <H2 slug={S} id="configs" />
      <table>
        <thead><tr><th>Configuration</th><th>Solver</th><th>Tolerance</th><th>Options</th></tr></thead>
        <tbody>{Object.entries(P75.configs).map(([k, c]) => <tr key={k}><td><code>{k}</code></td><td>{c.solver}</td><td>{c.tolerance}</td><td><code>{c.options}</code></td></tr>)}</tbody>
      </table>
      <p>cuSKY ran with <code>{P75.solvers.cusky.environment}</code>; cuLoRADS ran its released Linux binary unchanged, in an Ubuntu 22.04 container. Each solver&apos;s own time limit was {P75.rules.solverTimeLimit.toLocaleString("en-US")} s.</p>

      <H2 slug={S} id="timing" />
      <ul>
        <li><strong>End-to-end time</strong> (primary): the solver process&apos;s wall time, measured outside the solver.</li>
        <li><strong>Reported time</strong>: the solver&apos;s own printed time, which PLATO lists. cuSKY&apos;s excludes reading the input; cuLoRADS&apos;s also excludes its start-up, the transfer to the GPU and the final evaluation.</li>
        <li><strong>Repeats</strong>: {P75.rules.cell}.</li>
      </ul>

      <H2 slug={S} id="scoring" />
      <p>
        The shifted geometric mean uses a shift of {P75.rules.shift} s; an unsolved result counts {P75.rules.penalty.toLocaleString("en-US")} s. The full rules are on the
        <Link href="/benchmarks/#methodology"> benchmark page</Link> and in <a href={blob("docs/BENCHMARK_PLATO75.md")}>BENCHMARK_PLATO75.md</a>.
      </p>

      <p>
        The structured Direct-IPM comparison (A: the path off; B: <code>CUSKY_STRUCT=1</code>; the same build, GPU and settings otherwise) is reproduced by
        {" "}<code>bench/structured_direct_ipm</code>: the queues, the runner that runs both arms of a cell back to back on one GPU, the checks and the analysis;
        see <a href={tree("results/plato75_refresh/structured")}>results/plato75_refresh/structured</a> (measured pairs, checker outputs and binary checksum).
      </p>

      <H2 slug={S} id="limitations" />
      <Callout kind="warn" title="Known limitations">
        <ul className="mt-1 list-disc space-y-1 pl-5">
          <li>One GPU model and host CPU model in the GPU comparison; PLATO ran cuLoRADS on a B200.</li>
          <li>cuLoRADS is a binary-only release and ran in a container; the container&apos;s start is excluded from its times.</li>
          <li>Runs of 60 s or more ran once; cuLoRADS is not deterministic.</li>
          <li>The 10,800 s penalty dominates the SGMs of the accuracy-qualified views; their solved counts are more informative.</li>
          <li>Objective references are BRISK runs, used as diagnostics only.</li>
          <li>The comparison solvers were cuLoRADS 1.1.0 and CPU BRISK 1.6.5.</li>
        </ul>
      </Callout>
      <p>The <a href={tree("results/plato75_release")}>cuSKY measurements</a> and <a href={blob("results/brisk75_paired/runs.json")}>CPU BRISK runs</a> supply the <a href={assetPath("/data/brisk75_runs.json")} download>per-instance comparison download</a>.</p>
    </>
  );
}
