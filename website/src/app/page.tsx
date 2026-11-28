import Link from "next/link";
import { AUTHORS, BRISK, CULORADS, GROUP, PROJECT, REPO, blob } from "@/lib/site";
import { HEAD, P75 } from "@/lib/data";
import { ratio, sci, secs, tenth } from "@/lib/format";
import { BIBTEX_CUSKY } from "@/lib/cite";
import GroupLogo from "@/components/GroupLogo";
import CodeBlock from "@/components/CodeBlock";
import Tabs from "@/components/Tabs";
import { Callout, MoreLink, SectionTitle, Stat, Swatch } from "@/components/ui";
import { ArrowRight, GitHubIcon, LockIcon } from "@/components/Icons";
import { Mark } from "@/components/Wordmark";

const A = HEAD.A;
const solved = (v: "B" | "C" | "D", s: "cusky" | "culorads") => P75.views[v].solved[s];
const rep = A.reported, repTop = rep.culoradsFaster[0];
// cuLoRADS's view-A DIMACS errors on the instances where its reported time is the faster
const repErrs = rep.culoradsFaster.map((r) => P75.instances.find((i) => i.instance === r.instance)!.cells.A.culorads.err ?? NaN).filter(Number.isFinite);
const repErrRange = `${sci(Math.min(...repErrs), 0)} to ${sci(Math.max(...repErrs), 0)}`;

const GPU_PARTS = [
  { t: "Schur complement factorization", d: "cuSOLVER's Cholesky and solves on the dense m × m Schur complement, in FP64, from order 1,000.", v: "on by default" },
  { t: "Schur complement assembly", d: "Shared-memory gathers for light constraints, batched GEMMs for heavy ones; M can stay on the device.", v: "CUSKY_GPUASM=1" },
  { t: "Dense block algebra", d: "BRISK's large dense kernels on the n × n blocks: products, triangular solves, Cholesky, inverse, eigensolver.", v: "CUSKY_DENSE=1" },
  { t: "Sparse-Z products", d: "Z⁻¹F R for blocks whose Z BRISK keeps as a sparse factor, by one DGEMM with a device copy of Z⁻¹.", v: "CUSKY_ZSP=1" },
  { t: "Step lengths", d: "The Lanczos operator of BRISK's step-length computation, on the device.", v: "with CUSKY_DENSE=1" },
];

export default function Home() {
  return (
    <>
      {/* hero */}
      <section className="relative overflow-hidden border-b border-line">
        <div aria-hidden className="pointer-events-none absolute inset-0 bg-[radial-gradient(60rem_30rem_at_85%_-10%,rgb(var(--crimson)/0.07),transparent_60%),radial-gradient(40rem_24rem_at_-10%_110%,rgb(var(--s-culorads)/0.05),transparent_60%)]" />
        <div className="container-page relative grid gap-12 py-16 sm:py-24 lg:grid-cols-[1.15fr_0.85fr] lg:items-center">
          <div className="animate-rise">
            <p className="eyebrow">Harvard SEAS · Research software</p>
            <h1 className="mt-6 flex items-center gap-4 font-serif text-[3.6rem] font-semibold leading-none tracking-tight sm:text-[5.2rem]">
              <Mark size={64} className="hidden shrink-0 sm:block" />
              <span><span className="text-crimson">cu</span>SKY</span>
            </h1>
            <p className="mt-5 max-w-2xl font-serif text-[1.45rem] leading-snug text-ink sm:text-[1.7rem]">{PROJECT.subtitle}</p>
            <p className="mt-5 max-w-2xl text-[1.04rem] leading-relaxed text-ink-2">{PROJECT.summary}</p>
            <div className="mt-6 text-[0.95rem] text-ink-2">
              <p className="font-medium text-ink" data-testid="author-line">{AUTHORS.map((a) => a.name).join(" · ")}</p>
              <p className="mt-1">{GROUP.school}, {GROUP.affiliation}</p>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <a href={REPO.url} className="btn-primary" data-testid="hero-github"><GitHubIcon size={16} /> View source on GitHub</a>
              <Link href="/benchmarks/" className="btn-ghost">Benchmarks <ArrowRight size={15} /></Link>
              <Link href="/download/" className="btn-ghost">Get started</Link>
              <Link href="/docs/" className="btn-ghost">Documentation</Link>
            </div>
            <p className="mt-4 inline-flex items-start gap-2 text-xs leading-relaxed text-ink-3">
              <LockIcon size={14} className="mt-px shrink-0" /> The repository is private: viewing it needs an invitation. {PROJECT.status}
            </p>
          </div>

          {/* at a glance: the 75-instance comparison */}
          <aside className="card animate-rise p-6 [animation-delay:120ms]" aria-label="Results at a glance">
            <p className="eyebrow">At a glance · 75 PLATO instances · H200</p>
            <p className="mt-2 text-sm text-ink-2">cuSKY against {CULORADS.name} {CULORADS.version}, a GPU solver on PLATO&apos;s sparse-SDP page, at 1e-4 for cuSKY and 1e-5 for cuLoRADS.</p>
            <dl className="mt-5 space-y-4">
              <div className="flex items-end justify-between gap-4 border-b border-line pb-4">
                <dt className="text-sm text-ink-2">Time to solve at the cuSKY default (1e-4)<br /><span className="text-xs text-ink-3">Ordinary solver settings, end-to-end SGM₁₀ · {P75.ordinary["1e-4"].fixed.ok}/75 at target</span></dt>
                <dd className="shrink-0 text-right text-[1.02rem]">{secs(P75.ordinary["1e-4"].fixed.raw_sgm)}</dd>
              </div>
              <div className="flex items-end justify-between gap-4 border-b border-line pb-4">
                <dt className="text-sm text-ink-2">Shifted geometric mean, end to end<br /><span className="text-xs text-ink-3">Direct-IPM benchmark preset, default tolerances</span></dt>
                <dd className="shrink-0 text-right">
                  <span className="flex items-center justify-end gap-2 text-[1.02rem] text-ink"><Swatch series="cusky" /> {secs(A.sgm.cusky)}</span>
                  <span className="flex items-center justify-end gap-2 text-[1.02rem] text-ink-2"><Swatch series="culorads" /> {secs(A.sgm.culorads)}</span>
                </dd>
              </div>
              <div className="flex items-end justify-between gap-4 border-b border-line pb-4">
                <dt className="text-sm text-ink-2">Solved to 1e-4 / 1e-6 / 1e-8<br /><span className="text-xs text-ink-3">DIMACS error, recomputed independently</span></dt>
                <dd className="shrink-0 text-right text-[1.02rem]">
                  <span className="flex items-center justify-end gap-2 text-ink"><Swatch series="cusky" /> {solved("B", "cusky")} / {solved("C", "cusky")} / {solved("D", "cusky")}</span>
                  <span className="flex items-center justify-end gap-2 text-ink-2"><Swatch series="culorads" /> {solved("B", "culorads")} / {solved("C", "culorads")} / {solved("D", "culorads")}</span>
                </dd>
              </div>
              <div className="flex items-end justify-between gap-4">
                <dt className="text-sm text-ink-2">Failures and time-outs at the default tolerances</dt>
                <dd className="shrink-0 text-right text-[1.02rem]">
                  <span className="flex items-center justify-end gap-2 text-ink"><Swatch series="cusky" /> {HEAD.failsAtDefaults.cusky}</span>
                  <span className="flex items-center justify-end gap-2 text-ink-2"><Swatch series="culorads" /> {HEAD.failsAtDefaults.culoradsF} + {HEAD.failsAtDefaults.culoradsT} time-out</span>
                </dd>
              </div>
            </dl>
            <p className="mt-5 text-xs leading-relaxed text-ink-3">
              <Swatch series="cusky" /> cuSKY <span className="mx-1.5">·</span> <Swatch series="culorads" /> {CULORADS.name} {CULORADS.version}. NVIDIA H200 · AMD EPYC 9374F.{" "}
              <Link className="link" href="/benchmarks/">All views and caveats</Link>
            </p>
          </aside>
        </div>
      </section>

      {/* affiliation */}
      <section className="border-b border-line bg-surface">
        <div className="container-page flex flex-col items-start gap-6 py-8 md:flex-row md:items-center md:justify-between">
          <div className="max-w-full overflow-hidden"><GroupLogo height={34} /></div>
          <p className="max-w-2xl text-sm leading-relaxed text-ink-2">
            cuSKY is a research project at the {GROUP.school}, {GROUP.affiliation} (<a className="link" href={GROUP.url}>research group website</a>).
            It is built on <a className="link" href={BRISK.repo}>BRISK {BRISK.version}</a>, {BRISK.author}&apos;s interior-point solver.
          </p>
        </div>
      </section>

      {/* results */}
      <section className="container-page py-20" aria-labelledby="results">
        <SectionTitle id="results" eyebrow="Measured results" title="Two comparisons on the 75 PLATO instances"
          lead="Both comparisons used 12 AMD EPYC 9374F cores per solver. cuSKY and cuLoRADS used an NVIDIA H200 GPU, and BRISK ran on the CPU." />
        <div className="mt-10 grid gap-8 lg:grid-cols-2">
          <div className="space-y-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="font-sans text-base font-semibold">75 PLATO instances · cuSKY vs {CULORADS.name} {CULORADS.version}</h3>
              <span className="chip">H200 · 12 pinned CPU cores</span>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Stat accent value={ratio(A.sgmRatio)} label="lower SGM₁₀, PLATO-style" note={`${secs(A.sgm.cusky)} against ${secs(A.sgm.culorads)} end to end, cuSKY at 1e-4 and cuLoRADS at 1e-5.`} />
              <Stat value={`${solved("C", "cusky")} vs ${solved("C", "culorads")}`} label="instances solved to 1e-6" note="DIMACS error ≤ 1e-6, each solver set to that tolerance." />
              <Stat value={`${solved("B", "cusky")} · ${solved("C", "cusky")} · ${solved("D", "cusky")}`} label="cuSKY solved at 1e-4 · 1e-6 · 1e-8" note={`cuLoRADS: ${solved("B", "culorads")} · ${solved("C", "culorads")} · ${solved("D", "culorads")}, of 75.`} />
              <Stat value={`${rep.culoradsFaster.length} of ${rep.bothSolved}`} label="faster for cuLoRADS by the solvers' own times"
                note={`Of the instances both solve at the default tolerances, up to ${ratio(repTop.ratio)} (${repTop.instance}), at DIMACS errors of ${repErrRange}. End to end it is faster on ${A.fasterCount.culorads}.`} />
            </div>
          </div>
          <div className="space-y-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="font-sans text-base font-semibold">75 PLATO instances · cuSKY vs BRISK {BRISK.version}</h3>
              <span className="chip">Paired CPU and GPU runs</span>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Stat accent value={ratio(HEAD.h4.sum.brisk / HEAD.h4.sum.cusky)} label="total runtime speed-up at 1e-4" note={`${tenth(HEAD.h4.sum.brisk)} s → ${tenth(HEAD.h4.sum.cusky)} s over the 75 instances, at cuSKY's default tolerance.`} />
              <Stat value={ratio(HEAD.h4.sgm.brisk / HEAD.h4.sgm.cusky)} label="improvement in SGM₁₀ at 1e-4" note={`${HEAD.h4.sgm.brisk.toFixed(2)} s → ${HEAD.h4.sgm.cusky.toFixed(2)} s.`} />
              <Stat value={`${ratio(HEAD.h6.sum.brisk / HEAD.h6.sum.cusky)} · ${ratio(HEAD.h6.sgm.brisk / HEAD.h6.sgm.cusky)}`} label="total · SGM₁₀ at 1e-6" note={`${tenth(HEAD.h6.sum.brisk)} s → ${tenth(HEAD.h6.sum.cusky)} s; ${HEAD.h6.sgm.brisk.toFixed(2)} s → ${HEAD.h6.sgm.cusky.toFixed(2)} s.`} />
              <Stat value={`${HEAD.h4.sameStatus} of 75`} label="same final status as BRISK at 1e-4" note="Both solvers ran on the same 12 AMD EPYC 9374F cores for each instance." />
            </div>
          </div>
        </div>
        <div className="mt-8 flex flex-wrap items-center gap-x-8 gap-y-3">
          <MoreLink href="/benchmarks/">Open the interactive dashboard</MoreLink>
          <MoreLink href={blob("results/plato75_refresh/README.md")}>Read the results on GitHub</MoreLink>
        </div>
      </section>

      {/* what runs on the GPU */}
      <section className="border-y border-line bg-surface">
        <div className="container-page py-20">
          <SectionTitle eyebrow="What runs on the GPU" title="BRISK's algorithm, with its heaviest kernels on the device"
            lead="cuSKY keeps BRISK's presolve, iterations, stopping rules and postsolve. The GPU paths replace kernels inside that control flow; small problems stay on the CPU, and every path can hand its work back." />
          <ol className="mt-10 grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-5">
            {GPU_PARTS.map((g, i) => (
              <li key={g.t} className="bg-surface p-5">
                <p className="font-mono text-xs text-crimson">{String(i + 1).padStart(2, "0")}</p>
                <h3 className="mt-3 font-sans text-[0.98rem] font-semibold text-ink">{g.t}</h3>
                <p className="mt-2 text-sm leading-relaxed text-ink-2">{g.d}</p>
                <p className="mt-3 font-mono text-[0.72rem] text-ink-3">{g.v}</p>
              </li>
            ))}
          </ol>
          <div className="mt-8"><MoreLink href="/features/">Features and the architecture diagram</MoreLink></div>
        </div>
      </section>

      {/* get started */}
      <section className="container-page grid gap-12 py-20 lg:grid-cols-[0.8fr_1.2fr]">
        <div>
          <SectionTitle eyebrow="Get started" title="Build from source"
            lead={<>cuSKY builds with GCC 12.2, CUDA 12.9 and OpenBLAS on Linux, for NVIDIA GPUs of compute capability 8.0 or 9.0. A fresh clone was built and validated with these commands on an H200 node.</>} />
          <div className="mt-6"><Callout kind="private" title="Private repository">Cloning needs access to ComputationalRobotics/cuSKY on GitHub. There is no binary release.</Callout></div>
          <div className="mt-6 flex flex-wrap gap-x-8 gap-y-3"><MoreLink href="/download/">Getting started</MoreLink><MoreLink href="/docs/installation/">Installation guide</MoreLink></div>
        </div>
        <Tabs label="Quick start" tabs={[
          { id: "build", label: "Clone and build", content: <CodeBlock caption="on a GPU compute node" code={`git clone ${REPO.ssh}\ncd cuSKY\nbash tools/prepare_sources.sh            # brisk/ = BRISK 1.6.5 + cuSKY's hooks\nBUILD_TAG=v1 bash build.sh all           # bin/cusky, bin/brisk-ref, bin/test_backend\nbin/test_backend unit                    # GPU unit tests against LAPACK`} /> },
          { id: "run", label: "Run", content: <CodeBlock caption="solve a bundled example" code={`export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1\nbin/cusky third_party/brisk-1.6.5/examples/theta3.dat-s -mixed 0 -threads 12 -v`} /> },
          { id: "verify", label: "Verify", content: <CodeBlock caption="independent DIMACS check" code={`bin/cusky problem.dat-s -mixed 0 -x sol.X -y sol.y\npython3 tools/dimacs_check.py problem.dat-s --brisk sol --out check.json`} /> },
        ]} />
      </section>

      {/* cite */}
      <section className="border-t border-line bg-surface">
        <div className="container-page grid gap-10 py-20 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle eyebrow="Cite" title="Citing cuSKY"
            lead={<>There is no cuSKY paper yet. If you use the software, cite it as below, and cite <Link className="link" href="/research/#cite">BRISK</Link>, on which it is built.</>} />
          <CodeBlock caption="BibTeX" lang="bibtex" code={BIBTEX_CUSKY} />
        </div>
      </section>
    </>
  );
}
