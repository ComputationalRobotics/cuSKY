import type { Metadata } from "next";
import Link from "next/link";
import CodeBlock from "@/components/CodeBlock";
import TeX from "@/components/TeX";
import { Callout, MoreLink, PageHeader, SectionTitle } from "@/components/ui";
import { BIBTEX_BRISK, BIBTEX_CUSKY, CFF_NOTE } from "@/lib/cite";
import { HEAD, P75 } from "@/lib/data";
import { ratio, secs } from "@/lib/format";
import { AUTHOR_LINE, BRISK, GROUP, blob } from "@/lib/site";

export const metadata: Metadata = { title: "Research and citation" };

export default function Research() {
  const comps = P75.breakdown.components;
  const share = (k: string) => Math.round((comps[k]?.share ?? 0) * 100);
  const A = HEAD.A;
  return (
    <>
      <PageHeader eyebrow="Research" title="Interior-point methods for semidefinite programming, on the GPU"
        lead="The research behind cuSKY: why a direct interior-point method is worth accelerating, what moves to the GPU, how it was measured, and what remains open." />
      <div className="container-page space-y-20 py-14">
        <section aria-labelledby="formulation" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="formulation" eyebrow="The problem" title="Semidefinite programming" />
          <div className="doc max-w-none">
            <p>A semidefinite program optimizes a linear function of a symmetric matrix over an affine slice of the cone of positive semidefinite matrices:</p>
            <TeX display tex={String.raw`\min_{X\succeq 0}\ \langle C,X\rangle\ \ \text{s.t.}\ \ \langle A_i,X\rangle=b_i\ (i=1,\dots,m)\qquad\qquad \max_{y,\ Z\succeq 0}\ b^{\top}y\ \ \text{s.t.}\ \ \textstyle\sum_i y_iA_i+Z=C.`} />
            <p>SDPs give convex relaxations of combinatorial and polynomial problems (max-cut, stable sets, moment and sum-of-squares hierarchies), certify robustness and stability in control, and model structural design, quantum chemistry and embedding problems.</p>
          </div>
        </section>

        <section aria-labelledby="ipm" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="ipm" eyebrow="The algorithm" title="The direct interior-point method" />
          <div className="doc max-w-none">
            <p>Primal–dual interior-point methods follow the central path, where XZ = μI, toward μ = 0. Each iteration solves a Newton system; eliminating ΔX and ΔZ leaves the Schur complement system</p>
            <TeX display tex={String.raw`M\,\Delta y=r,\qquad M_{ij}=\langle A_i,\ X A_j Z^{-1}\rangle\ \ \text{(HKM direction)},`} />
            <p>dense and positive definite of order m. A <em>direct</em> method forms and factors M: robust, with few iterations (typically tens) and high accuracy, at a cost of about m³/3 operations per factorization and of dense O(n³) work on each n × n block. BRISK, by {BRISK.author}, implements this method with HKM or NT directions, Mehrotra&apos;s predictor–corrector and the homogeneous self-dual embedding, and with a presolve that exploits symmetry, chordal sparsity and facial reduction.</p>
          </div>
        </section>

        <section aria-labelledby="gpu" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="gpu" eyebrow="Motivation" title="Why the GPU" />
          <div className="doc max-w-none">
            <p>The work of a direct method concentrates in a few dense kernels, the ones GPUs execute well in double precision: the Cholesky factorization of M, the products that assemble it, and the dense block operations. cuSKY keeps BRISK&apos;s numerics and policies and moves those kernels:</p>
            <ul>
              <li><strong>GPU Schur assembly.</strong> Constraints are routed by their density: light ones through shared-memory gathers, heavy ones through batched GEMM row products, dense constraints and LP blocks by their own kernels. An assembled M can stay in device memory, avoiding the m × m transfer.</li>
              <li><strong>GPU factorization.</strong> cuSOLVER factors M in FP64 and solves with it; the right-hand side and Δy are the only per-solve transfers.</li>
              <li><strong>Dense block algebra.</strong> BRISK&apos;s products, triangular solves, inverses and eigensolvers on large blocks, and the Lanczos operator of the step length.</li>
            </ul>
            <p>Where cuSKY now spends its time on PLATO&apos;s instances, by its own timers: dense block algebra {share("dense")}%, step lengths {share("step")}%, the Schur complement&apos;s assembly {share("schur")}% and factorization and solves {share("chol_solve")}%, presolve {share("presolve")}%, BRISK&apos;s matrix-free first attempt {share("matrix_free_first")}%, and the rest in BRISK&apos;s other work, setup, postsolve, reading and start-up.</p>
          </div>
        </section>

        <section aria-labelledby="results" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="results" eyebrow="Results" title="Numerical performance" />
          <div className="doc max-w-none">
            <p>
              On all {P75.instances.length} instances of PLATO&apos;s sparse-SDP benchmark, on one H200 each, cuSKY&apos;s shifted geometric mean at the defaults was {secs(A.sgm.cusky)} end to end,
              against {secs(A.sgm.culorads)} for cuLoRADS 1.1.0 ({ratio(A.sgmRatio)}; {ratio(HEAD.A_sum.sgmRatio)} with the sum normalization). Solved to 1e-8 in the official normalization:
              {" "}{P75.views.D.solved.cusky} instances against {P75.views.D.solved.culorads}. Against BRISK 1.6.5 on the CPU, in the earlier 73-instance campaign, cuSKY cut the total time
              {" "}{ratio(HEAD.h8.sum.brisk / HEAD.h8.sum.cusky)} and the SGM₁₀ {ratio(HEAD.h8.sgm.brisk / HEAD.h8.sgm.cusky)} at 1e-8.
            </p>
            <p>The methodology, every view and the per-instance data are on the <Link href="/benchmarks/">benchmark page</Link>; the full report is <a href={blob("docs/RESULTS_PLATO75.md")}>RESULTS_PLATO75.md</a>.</p>
          </div>
        </section>

        <section aria-labelledby="limits" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="limits" eyebrow="Limitations and outlook" title="What remains open" />
          <div className="space-y-5">
            <ul className="doc max-w-none">
              <li><strong>Memory.</strong> M needs 8m² bytes in FP64: problems beyond m ≈ 130,000 do not fit one H200.</li>
              <li><strong>Low-rank problems with large blocks.</strong> When n ≥ 5,000 and the solution has low rank, O(n³) block operations dominate; low-rank methods solve their core faster.</li>
              <li><strong>CPU phases.</strong> Presolve, postsolve, setup and part of BRISK&apos;s remaining work run on the CPU, about a third of the time on PLATO.</li>
              <li><strong>Stopping test.</strong> cuSKY stops on BRISK&apos;s sum-normalized errors, which are more lenient than the official ones.</li>
              <li><strong>The structured Newton path.</strong> It applies only to sparse Schur complements, which few PLATO instances have; most use the dense path.
                It changes the order only where the detected chain&apos;s order costs fewer flops. It does not yet cover BRISK&apos;s other sparse systems, such as the
                signed system of free variables used in polishing, and its GPU factorization serves only large factors.</li>
            </ul>
            <Callout title="Future directions, not implemented">A GPU matrix-free interior-point method, PCG for the Newton system on the GPU, stronger preconditioners, and hybrid methods that switch between matrix-free and factored Schur complements.</Callout>
          </div>
        </section>

        <section aria-labelledby="publications" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="publications" eyebrow="Publications" title="Papers" />
          <div className="space-y-4 text-[1.02rem] leading-relaxed text-ink-2">
            <p className="card p-5" data-testid="no-publication">There is no cuSKY publication yet. This page will list it when one exists.</p>
            <p>The group&apos;s other research is on its <a className="link" href={GROUP.url}>research group website</a>.</p>
          </div>
        </section>

        <section aria-labelledby="cite" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="cite" eyebrow="Citation" title="How to cite"
            lead={<>{CFF_NOTE} The repository&apos;s <a className="link" href={blob("CITATION.cff")}>CITATION.cff</a> holds the same information.</>} />
          <div className="space-y-5">
            <div>
              <p className="mb-2 text-sm font-medium text-ink">cuSKY (software; {AUTHOR_LINE})</p>
              <CodeBlock caption="BibTeX" lang="bibtex" code={BIBTEX_CUSKY} />
            </div>
            <div>
              <p className="mb-2 text-sm font-medium text-ink">BRISK, on which cuSKY is built ({BRISK.author}, {BRISK.affiliation})</p>
              <CodeBlock caption="BibTeX" lang="bibtex" code={BIBTEX_BRISK} />
              <p className="mt-2 text-xs text-ink-3">From BRISK&apos;s own CITATION.cff ({BRISK.title}, version {BRISK.version}), which gives no year.</p>
            </div>
          </div>
        </section>

        <section aria-labelledby="ack" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="ack" eyebrow="Acknowledgments" title="Software cuSKY builds on" />
          <ul className="space-y-2 text-[0.98rem] leading-relaxed text-ink-2">
            <li><strong className="text-ink">BRISK {BRISK.version}</strong> by {BRISK.author}: the interior-point solver cuSKY accelerates (Apache License 2.0).</li>
            <li><strong className="text-ink">AMD</strong> by Timothy A. Davis, Patrick R. Amestoy and Iain S. Duff, included in BRISK (BSD 3-clause).</li>
            <li><strong className="text-ink">NVIDIA CUDA</strong>: cuBLAS, cuSOLVER and the runtime; <strong className="text-ink">OpenBLAS</strong>; <strong className="text-ink">GCC</strong>.</li>
            <li><strong className="text-ink">The benchmarks</strong> used cuLoRADS 1.1.0, Python, NumPy, SciPy, h5py and Matplotlib, and Mittelmann&apos;s PLATO benchmark instances. The computations ran on the FASRC Cannon cluster, supported by the FAS Division of Science Research Computing Group at Harvard University.</li>
          </ul>
          <div className="lg:col-start-2"><MoreLink href={blob("docs/THIRD_PARTY.md")}>Licenses: THIRD_PARTY.md</MoreLink></div>
        </section>
      </div>
    </>
  );
}
