import Link from "next/link";
import CodeBlock from "@/components/CodeBlock";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { H73, P75 } from "@/lib/data";
import { PLATO, blob, tree } from "@/lib/site";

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
          <tr><td>The campaign</td><td><code>bench/plato75/campaign.sbatch</code>: parallel single-GPU jobs claiming instances from <code>queue.txt</code>; the configurations and limits are in <code>campaign.conf</code></td></tr>
          <tr><td>Checks</td><td><code>parse_runs.py</code>, then <code>check_all.sbatch</code>: <code>tools/dimacs_check.py</code> on every saved solution</td></tr>
          <tr><td>Analysis</td><td><code>analyze.py</code>, <code>plots.py</code>, <code>make_tables.py</code>, <code>report_facts.py</code>; the scoring rules are in <code>scoring.py</code>, tested by <code>test_scoring.py</code></td></tr>
          <tr><td>This website&apos;s data</td><td><code>website/scripts/export-data.mjs</code> (<code>npm run data</code>), checked against the analysis</td></tr>
        </tbody>
      </table>
      <CodeBlock caption="recompute the analysis from the checks" code={`export PLATO75_CHECKS=$HOME/cuSKY/results/plato75/checks_final
python3 bench/plato75/analyze.py
python3 bench/plato75/plots.py
python3 bench/plato75/make_tables.py      # also refreshes the appendix of docs/RESULTS_PLATO75.md
python3 bench/plato75/report_facts.py
python3 bench/plato75/plato_page_compare.py
cd website && npm run data && npm run verify:data`} />
      <p>The step-by-step procedure, with the cluster paths to change, is in <a href={blob("bench/README.md")}>bench/README.md</a> and <a href={blob("results/plato75/README.md")}>results/plato75/README.md</a>.</p>

      <H2 slug={S} id="hardware" />
      <ul>
        <li><strong>75-instance comparison ({P75.dates}):</strong> {P75.hardware.gpu}; {P75.hardware.host}.</li>
        <li><strong>73-instance comparison ({H73.dates}):</strong> {H73.hardware.gpu}; {H73.hardware.host}.</li>
      </ul>
      <p>One run used one GPU at a time; both solvers in a comparison ran on the same GPUs and the same cores.</p>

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
        see <a href={tree("results/structured_direct_ipm")}>results/structured_direct_ipm</a> (its README gives every step and the build&apos;s checksum).
      </p>

      <H2 slug={S} id="limitations" />
      <Callout kind="warn" title="Known limitations">
        <ul className="mt-1 list-disc space-y-1 pl-5">
          <li>One GPU model and host type (H200, Sapphire Rapids); PLATO ran cuLoRADS on a B200.</li>
          <li>cuLoRADS is a binary-only release and ran in a container; the container&apos;s start is excluded from its times.</li>
          <li>Runs of 60 s or more ran once; cuLoRADS is not deterministic.</li>
          <li>The 10,800 s penalty dominates the SGMs of the accuracy-qualified views; their solved counts are more informative.</li>
          <li>Objective references are BRISK runs, used as diagnostics only.</li>
          <li>Only cuSKY and cuLoRADS were compared; PLATO&apos;s other codes were not run.</li>
        </ul>
      </Callout>
      <p>The raw results: <a href={tree("results/plato75")}>results/plato75</a> (private repository).</p>
    </>
  );
}
