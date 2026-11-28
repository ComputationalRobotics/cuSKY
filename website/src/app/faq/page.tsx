import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { PageHeader } from "@/components/ui";
import { HEAD, P75 } from "@/lib/data";
import { ratio, secs } from "@/lib/format";
import { BRISK, REPO } from "@/lib/site";

export const metadata: Metadata = { title: "FAQ" };

export default function FAQ() {
  const A = HEAD.A, rep = A.reported;
  const QA: { q: string; a: ReactNode }[] = [
    { q: "What is cuSKY?", a: <>A semidefinite programming solver: BRISK {BRISK.version}&apos;s primal–dual interior-point method with its Schur complement, dense block algebra and step-length computation on an NVIDIA GPU. See <Link className="link" href="/features/">Features</Link>.</> },
    { q: "Which algorithm does it run?", a: <>Presolve and a direct primal–dual interior-point method, with its heaviest kernels on the GPU in FP64.</> },
    { q: "Which problems benefit?", a: <>Problems whose Schur complement is large (m in the thousands to about 130,000 on one H200) or whose blocks are large and dense. Small problems stay on the CPU by design. Problems with very large blocks and low-rank solutions can favor low-rank methods.</> },
    { q: "What GPU do I need?", a: <>An NVIDIA GPU of compute capability 8.0 or 9.0 (tested on the A100 and the H200) with good FP64 throughput. The Schur complement needs 8m² bytes of device memory.</> },
    { q: "Can I download a binary?", a: <>Build cuSKY from source. See <Link className="link" href="/download/">Get started</Link>.</> },
    { q: "How do I get the source?", a: <>Clone <a className="link" href={REPO.source}>ComputationalRobotics/cuSKY</a> and follow the installation guide.</> },
    { q: "Is cuSKY faster than cuLoRADS?", a: <>On PLATO&apos;s 75 instances, the cuSKY direct solver has a lower shifted geometric mean in every view: {secs(A.sgm.cusky)} against {secs(A.sgm.culorads)} at the default tolerances ({ratio(A.sgmRatio)}), and it solves more instances to every accuracy. But on the solvers&apos; own reported times cuLoRADS is faster on {rep.culoradsFaster.length} of the {rep.bothSolved} instances both solve, up to {ratio(rep.culoradsFaster[0].ratio)}, at lower accuracy. The <Link className="link" href="/benchmarks/">dashboard</Link> shows both time measures.</> },
    { q: "How is accuracy measured?", a: <>By the DIMACS error: the largest of the six DIMACS errors, normalized by 1 + Σ|b<sub>i</sub>| and 1 + Σ|C<sub>ij</sub>|, the measure both solvers print. Every result here was recomputed independently from the original problem data. See <Link className="link" href="/docs/accuracy/">Numerical accuracy</Link>.</> },
    { q: "Why compare at several accuracies?", a: <>Speed means little without accuracy. The PLATO-style view uses the tested builds&apos; defaults (cuSKY 1e-4, cuLoRADS 1e-5) and flags inaccurate results; the views at 1e-4, 1e-6 and 1e-8 count a result only when it reaches the threshold. At 1e-8, cuSKY solved {P75.views.D.solved.cusky} instances and cuLoRADS {P75.views.D.solved.culorads}.</> },
    { q: "Are the results reproducible?", a: <>cuSKY is deterministic: repeated runs reach the same iterates. cuLoRADS is not, so each of its runs was checked on its own. The scripts, logs and checks are in the repository; see <Link className="link" href="/docs/reproducibility/">Reproducibility</Link>.</> },
    { q: "Does cuSKY return the same answers as BRISK?", a: <>It runs the same algorithm, with GPU kernels in FP64 that round differently. Across the 75 PLATO instances at the cuSKY default of 1e-4 it ended with the same status as BRISK on {HEAD.h4.sameStatus} of 75 instances.</> },
    { q: "How do I run it?", a: <>cuSKY is a command-line program, <code>bin/cusky</code>: it reads SDPA sparse and SeDuMi MAT files and writes the solution with <code>-x</code> and <code>-y</code>. See <Link className="link" href="/docs/usage/">Usage</Link>.</> },
    { q: "What is the license?", a: <>Apache License 2.0, like BRISK; BRISK&apos;s bundled AMD ordering is BSD 3-clause.</> },
    { q: "How do I cite cuSKY?", a: <>There is no paper yet; cite the software and BRISK. See <Link className="link" href="/research/#cite">Citation</Link>.</> },
    { q: "Where can I find the cuSKY website?", a: <>The lab hosts the <a className="link" href="https://computationalrobotics.seas.harvard.edu/cuSKY/">cuSKY project website</a> on its Harvard domain.</> },
  ];
  return (
    <>
      <PageHeader eyebrow="FAQ" title="Frequently asked questions" />
      <div className="container-page py-14">
        <div className="mx-auto max-w-3xl divide-y divide-line rounded-xl border border-line bg-surface">
          {QA.map((x, i) => (
            <details key={x.q} className="group px-5 py-1" open={i === 0} data-testid="faq-item">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 font-medium text-ink">
                {x.q}<span aria-hidden className="text-ink-3 transition group-open:rotate-45">+</span>
              </summary>
              <div className="pb-5 text-[0.98rem] leading-relaxed text-ink-2">{x.a}</div>
            </details>
          ))}
        </div>
      </div>
    </>
  );
}
