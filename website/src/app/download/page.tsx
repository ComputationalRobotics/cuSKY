import type { Metadata } from "next";
import Link from "next/link";
import fs from "node:fs";
import path from "node:path";
import CodeBlock from "@/components/CodeBlock";
import Tabs from "@/components/Tabs";
import { Callout, MoreLink, PageHeader, SectionTitle } from "@/components/ui";
import { GitHubIcon, LockIcon } from "@/components/Icons";
import { EXAMPLE_JOB, exampleLog } from "@/lib/examples";
import { REPO, blob } from "@/lib/site";

export const metadata: Metadata = { title: "Get started" };

const EXAMPLES = [
  ["theta1.dat-s", "Lovász theta number (SDPLIB)"], ["theta3.dat-s", "Lovász theta number, m = 1,106"], ["control1.dat-s", "control (SDPLIB), m = 21"],
  ["arch0.dat-s", "truss topology (SDPLIB)"], ["truss1.dat-s", "truss design (SDPLIB)"], ["mcp250-1.dat-s", "max-cut relaxation (SDPLIB)"],
  ["band120.dat-s", "BRISK example"], ["pop_wood_20.dat-s", "polynomial optimization"], ["hidden_symmetry23.dat-s", "a problem with hidden symmetry"],
  ["soc_small.cbf", "second-order cone, CBF"], ["soc_small.mat", "second-order cone, SeDuMi"], ["afiro.mps", "linear program, MPS"], ["hs21.qps", "quadratic program, QPS"],
];

export default function Download() {
  const sums = fs.readFileSync(path.join(process.cwd(), "public/data/SHA256SUMS"), "utf8").trim();
  return (
    <>
      <PageHeader eyebrow="Get started" title="Download and build cuSKY"
        lead="cuSKY is distributed as source code. It builds on Linux with GCC, CUDA and OpenBLAS, for NVIDIA GPUs of compute capability 8.0 or 9.0.">
        <div className="mt-8 flex flex-wrap items-center gap-3">
          <a href={REPO.url} className="btn-primary" data-testid="download-github"><GitHubIcon size={16} /> View on GitHub</a>
          <Link href="/docs/installation/" className="btn-ghost">Installation guide</Link>
          <span className="chip"><LockIcon size={13} /> private repository</span>
        </div>
      </PageHeader>

      <div className="container-page space-y-20 py-14">
        <section aria-labelledby="releases" className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="releases" eyebrow="Releases" title="Release coming soon" />
          <div className="space-y-4">
            <div className="card flex items-start gap-4 p-5" data-testid="release-status">
              <span className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full bg-warn" aria-hidden />
              <div className="text-sm leading-relaxed text-ink-2">
                <p className="font-semibold text-ink">No release yet</p>
                <p className="mt-1">There is no tagged release, binary package or installer. The source is in the private GitHub repository; its verified state is commit <code className="font-mono text-xs">{REPO.verifiedCommit.slice(0, 12)}</code> ({REPO.verifiedOn}).</p>
              </div>
            </div>
            <Callout kind="private" title="Access">Viewing or cloning <a className="link" href={REPO.url}>ComputationalRobotics/cuSKY</a> needs an invitation from the repository&apos;s owner. The links to files on this site open on GitHub and need the same access.</Callout>
          </div>
        </section>

        <section aria-labelledby="install" className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
          <div className="space-y-4">
            <SectionTitle id="install" eyebrow="Install" title="Clone, build, test" lead="Choose where you build. The commands are the ones a fresh clone was validated with." />
            <table className="w-full text-sm">
              <tbody className="text-ink-2">
                {[["GPU", "NVIDIA, compute capability 8.0 or 9.0 (A100, H200 tested)"], ["Host", "Linux x86-64"], ["Compiler", "GCC 12.2"], ["CUDA", "12.9 (nvcc, cuBLAS, cuSOLVER)"], ["BLAS", "OpenBLAS 0.3.34"], ["Checker", "Python 3.11, NumPy, SciPy"]].map(([a, b]) => (
                  <tr key={a} className="border-b border-line/70"><td className="py-2 pr-4 font-medium text-ink">{a}</td><td className="py-2">{b}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <Tabs label="Where you build" tabs={[
            { id: "fasrc", label: "FASRC Cannon", content: (
              <div className="space-y-3">
                <CodeBlock caption="Harvard's Cannon cluster (the default modules)" code={`git clone ${REPO.ssh}
cd cuSKY
bash tools/prepare_sources.sh
srun -p test -c 16 --mem=16G -t 00:30:00 env BUILD_TAG=v1 bash build.sh all
srun -p gpu_test --gres=gpu:1 -c 8 -t 00:15:00 bin/test_backend unit`} />
                <p className="text-sm text-ink-3">build.sh loads <code className="font-mono">gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01</code>; set <code className="font-mono">OPENBLAS_LIB</code> to your OpenBLAS.</p>
              </div>) },
            { id: "linux", label: "Another Linux machine", content: (
              <div className="space-y-3">
                <CodeBlock caption="GCC, nvcc and OpenBLAS installed" code={`git clone ${REPO.ssh}
cd cuSKY
bash tools/prepare_sources.sh
CUSKY_MODULES="" OPENBLAS_LIB=/path/to/openblas/lib BUILD_TAG=v1 bash build.sh all
bin/test_backend unit`} />
                <p className="text-sm text-ink-3">With a GCC other than 12.2, add <code className="font-mono">CUSKY_GCC_CHECK=0</code>. Build on the machine that will run cuSKY (<code className="font-mono">-march=native</code>).</p>
              </div>) },
          ]} />
        </section>

        <section aria-labelledby="quickstart" className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="quickstart" eyebrow="Quick start" title="Solve and check a problem" lead="Run a bundled example, then write a solution and check it independently." />
          <div className="space-y-4">
            <CodeBlock caption="solve" code={`export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1
bin/cusky third_party/brisk-1.6.5/examples/theta3.dat-s -mixed 0 -threads 12 -v`} />
            <CodeBlock caption="write the solution and check it" code={`bin/cusky problem.dat-s -mixed 0 -x sol.X -y sol.y
python3 tools/dimacs_check.py problem.dat-s --brisk sol --out check.json`} />
          </div>
        </section>

        <section aria-labelledby="inputs" className="space-y-6">
          <SectionTitle id="inputs" eyebrow="Example inputs" title="Problems that come with the source" lead="BRISK's examples, in third_party/brisk-1.6.5/examples/ of the repository." />
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {EXAMPLES.map(([f, d]) => (
              <li key={f} className="card flex items-center justify-between gap-3 px-4 py-3">
                <span><span className="block font-mono text-sm text-ink">{f}</span><span className="text-xs text-ink-3">{d}</span></span>
                <a className="text-xs font-medium text-crimson-ink hover:underline" href={blob(`third_party/brisk-1.6.5/examples/${f}`)}>GitHub</a>
              </li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="example" className="space-y-6">
          <SectionTitle id="example" eyebrow="Expected output" title="Real runs, complete logs"
            lead={<>Recorded on {EXAMPLE_JOB.node} on {EXAMPLE_JOB.date} with {EXAMPLE_JOB.binary}, 12 threads and <code className="font-mono text-[0.9em]">CUSKY_VERBOSE=1</code>. With the default environment, theta3 (m = 1,106) factors its Schur complement on the GPU; with the benchmark configuration it stays below the 3,000 threshold and runs on the CPU without starting CUDA, which is faster for a problem this small. control1 (m = 21) runs on the CPU either way.</>} />
          <Tabs label="Example logs" tabs={[
            { id: "theta3-default", label: "theta3 · default", content: <CodeBlock caption="bin/cusky theta3.dat-s -mixed 0 -threads 12 -v" lang="text" code={exampleLog("theta3.default")} maxHeight={520} /> },
            { id: "theta3-bench", label: "theta3 · benchmark configuration", content: <CodeBlock caption="the benchmark environment + -mixed 0 -threads 12 -v" lang="text" code={exampleLog("theta3.benchmark")} maxHeight={520} /> },
            { id: "control1", label: "control1 · default", content: <CodeBlock caption="bin/cusky control1.dat-s -mixed 0 -threads 12 -v" lang="text" code={exampleLog("control1.default")} maxHeight={520} /> },
          ]} />
        </section>

        <section aria-labelledby="checksums" className="grid gap-8 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="checksums" eyebrow="Checksums" title="What can be verified" lead="There are no binaries to checksum. The benchmark data files offered on this site have SHA-256 sums, and the repository records the checksum of every third-party input." />
          <div className="space-y-4">
            <CodeBlock caption="public/data/SHA256SUMS" lang="text" code={sums} />
            <div className="flex flex-wrap gap-x-8 gap-y-3"><MoreLink href="/benchmarks/#downloads">The data files</MoreLink><MoreLink href={blob("results/plato75/SOURCES.md")}>Sources and their checksums</MoreLink><MoreLink href="/changelog/">Changelog</MoreLink></div>
          </div>
        </section>
      </div>
    </>
  );
}
