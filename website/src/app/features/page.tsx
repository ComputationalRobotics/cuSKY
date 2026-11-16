import type { Metadata } from "next";
import Link from "next/link";
import ArchitectureDiagram from "@/components/ArchitectureDiagram";
import { Callout, MoreLink, PageHeader, SectionTitle } from "@/components/ui";
import { BRISK, blob } from "@/lib/site";
import { P75 } from "@/lib/data";

export const metadata: Metadata = { title: "Features and architecture" };

const COMPONENTS = [
  { part: "Schur complement factorization and solves", gpu: "cuSOLVER Xpotrf / Xpotrs and cuBLAS symv / trsv on the dense m × m matrix M", when: "on by default from order CUSKY_GPU_MINM = 1,000; below CUSKY_GPU_SOFTM (the benchmarks: 3,000) only when the GPU assembly built M" },
  { part: "Schur complement assembly", gpu: "shared-memory gathers for light constraints, batched GEMM row products for heavy ones; dense constraints, LP blocks, free variables; M can stay on the device only (CUSKY_GPUASM_NOHOST=1)", when: "CUSKY_GPUASM=1, when BRISK's own estimate of the assembly's work reaches CUSKY_GPUASM_MINFLOPS (2e10; the benchmarks: 5e10), divided by 5 for blocks of order ≥ 4,096" },
  { part: "Dense block algebra", gpu: "BRISK's large dense kernels on the n × n blocks: products, triangular solves, Cholesky, inverse, tridiagonalization, the eigensolver and the pattern product", when: "CUSKY_DENSE=1, from block order CUSKY_DENSE_MINN = 1,000 (the benchmarks: 1,024)" },
  { part: "Sparse-Z products", gpu: "(Z⁻¹ F_p R)′ for blocks whose Z BRISK keeps as a sparse Cholesky factor: a kernel that reproduces BRISK's sums, then one DGEMM with a device copy of Z⁻¹", when: "CUSKY_ZSP=1, from order CUSKY_ZSP_MINN = 1,024" },
  { part: "Step lengths", gpu: "the Lanczos operator L⁻¹ D L⁻ᵀ of BRISK's step-length computation", when: "with CUSKY_DENSE=1 (CUSKY_DENSE_LZ=0 keeps it on the CPU)" },
];

const MATRIX: [string, string, string][] = [
  ["Semidefinite programs: several PSD blocks, LP blocks, free variables", "Supported", "BRISK's method; the GPU paths serve the semidefinite part"],
  ["Linear, quadratic and second-order cone programs without PSD blocks", "BRISK's CPU code", "no GPU path"],
  ["SDPA sparse (.dat-s) and SeDuMi MAT-files", "Supported", "both used in the 75-instance benchmark"],
  ["CBF, MPS and QPS files", "Read by BRISK", "not part of the benchmarks"],
  ["Command line (bin/cusky)", "Supported", "the interface built and tested"],
  ["BRISK's Python, Julia, MATLAB and C interfaces", "Not built for cuSKY", "they call libbrisk, which cuSKY's build does not produce"],
  ["FP64 factorizations (-mixed 0)", "Supported", "the setting the GPU paths were validated with"],
  ["BRISK's single-precision Schur factor (-mixed -1/1)", "BRISK's option", "not validated with the GPU paths"],
  ["High precision (-prec), bounds and certificates (-bound, -certify)", "BRISK's code", "not tested with cuSKY"],
  ["Matrix-free IPM, first-order engine, low-rank and Burer–Monteiro methods", "BRISK's CPU code", "no GPU path; CUSKY_MFTRY_GPU only changes when BRISK tries the matrix-free method first"],
  ["One GPU per solve", "Supported", "CUSKY_DEVICE selects it; no multi-GPU"],
  ["Deterministic results", "Yes", "repeated runs reached the same iterations, status and objective (the 75-instance campaign's audit)"],
];

export default function Features() {
  const fmt = P75.instances.reduce<Record<string, number>>((a, i) => ((a[i.format] = (a[i.format] ?? 0) + 1), a), {});
  return (
    <>
      <PageHeader eyebrow="Features" title="BRISK's interior-point method, with its heaviest linear algebra on the GPU"
        lead={<>cuSKY is the primal–dual interior-point method of <a className="link" href={BRISK.repo}>BRISK {BRISK.version}</a> with
          the dense Schur complement, its assembly, the large dense block operations and the step-length computation on an NVIDIA GPU.
          BRISK&apos;s presolve, iterations, step and regularization policies, stopping rules and postsolve are unchanged.</>} />

      <div className="container-page space-y-24 py-16">
        <section aria-labelledby="scope" className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr]">
          <SectionTitle id="scope" eyebrow="Algorithmic scope" title="What cuSKY is, and what it is not yet" />
          <div className="space-y-5 text-[1.02rem] leading-relaxed text-ink-2">
            <Callout title="Scope">
              cuSKY currently implements GPU acceleration for BRISK&apos;s Direct SDP interior-point method. It is not yet a newly developed GPU matrix-free IPM solver.
            </Callout>
            <p>
              Each iteration forms the Schur complement M (m × m, m the number of constraints) and factors it; this direct
              approach is accurate and robust, and its cost grows as m³. cuSKY moves that work, and the dense block algebra around
              it, to the GPU in FP64.
            </p>
            <p className="font-medium text-ink">Future research directions, not implemented:</p>
            <ul className="list-disc space-y-1.5 pl-5 marker:text-ink-3">
              <li>a GPU matrix-free interior-point method, avoiding M for problems with very large m;</li>
              <li>preconditioned conjugate gradients (PCG) for the Newton system on the GPU;</li>
              <li>better preconditioners for the matrix-free method;</li>
              <li>hybrid methods that switch between the matrix-free and the factored Schur complement.</li>
            </ul>
          </div>
        </section>

        <section aria-labelledby="architecture" className="space-y-8">
          <SectionTitle id="architecture" eyebrow="Architecture" title="The computation pipeline"
            lead="The CPU runs BRISK's control flow. Inside each iteration, the GPU takes the kernels whose work is large enough; the rest stays on the CPU." />
          <ArchitectureDiagram />
          <ol className="grid gap-4 text-sm leading-relaxed text-ink-2 md:grid-cols-2 lg:grid-cols-3">
            {[
              ["Input and presolve (CPU)", "The problem is read and reduced by BRISK's presolve: symmetry, facial reduction, chordal decomposition, dependent rows, free variables, the dual form."],
              ["Schur assembly (GPU or CPU)", "M is assembled on the GPU when BRISK's work estimate is large; then it can stay in device memory."],
              ["Schur factorization (GPU)", "M is factored by cuSOLVER in FP64; the right-hand side goes to the device and Δy comes back."],
              ["Newton direction (GPU and CPU)", "ΔX and ΔZ follow from Δy through BRISK's block algebra, its large dense kernels on the GPU."],
              ["Step and update (GPU and CPU)", "Step lengths use a Lanczos process whose operator runs on the device; the iterate is updated and BRISK's stopping rules are checked on the CPU."],
              ["Postsolve and output (CPU)", "Presolve is undone, the six DIMACS errors are measured on the problem as read, and X, y, Z and the status are returned."],
            ].map(([t, d], i) => (
              <li key={t} className="card p-5"><p className="font-mono text-xs text-crimson">{String(i + 1).padStart(2, "0")}</p><p className="mt-2 font-semibold text-ink">{t}</p><p className="mt-1">{d}</p></li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="gpu" className="space-y-8">
          <SectionTitle id="gpu" eyebrow="GPU components" title="What runs on the GPU, and when" />
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead><tr className="border-b border-line text-ink"><th className="px-5 py-3 font-semibold">Part of each iteration</th><th className="px-5 py-3 font-semibold">On the GPU</th><th className="px-5 py-3 font-semibold">Enabled by</th></tr></thead>
              <tbody className="text-ink-2">
                {COMPONENTS.map((c) => (
                  <tr key={c.part} className="border-b border-line/70 last:border-0 align-top"><td className="px-5 py-4 font-medium text-ink">{c.part}</td><td className="px-5 py-4">{c.gpu}</td><td className="px-5 py-4">{c.when}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-ink-3">Every switch and default: <Link className="link" href="/docs/configuration/">the configuration reference</Link>.</p>
        </section>

        <section aria-labelledby="dispatch" className="grid gap-10 lg:grid-cols-2">
          <div className="space-y-4">
            <SectionTitle id="dispatch" eyebrow="Dispatch" title="CPU or GPU, decided per kernel" />
            <p className="leading-relaxed text-ink-2">Size and work thresholds keep small problems on the CPU, where they are faster. Until another part has started CUDA, a cold-start rule leaves small dense calls to BRISK until their total work reaches CUSKY_DN_COLDFLOPS (6e10 flops), so problems that cannot profit never pay CUDA&apos;s start-up (about 0.65 s on an H200 node).</p>
            <p className="leading-relaxed text-ink-2">The GPU assembly follows BRISK&apos;s own cost estimate of the assembly, and its routes (light gathers, heavy batched products, dense constraints, LP blocks) have their own limits.</p>
          </div>
          <div className="space-y-4">
            <SectionTitle id="fp64" eyebrow="Numerics" title="FP64 throughout the GPU paths" />
            <p className="leading-relaxed text-ink-2"><code className="font-mono text-[0.9em]">-mixed 0</code> makes every factorization FP64; BRISK&apos;s default would pick FP32 factors from Schur order 1,000. The GPU paths were validated with FP64 factors, and the CUDA kernels are compiled without fused multiply–adds (<code className="font-mono text-[0.9em]">-fmad=false</code>).</p>
            <p className="leading-relaxed text-ink-2">cuSKY is deterministic. In the 75-instance campaign every repeated run of a configuration, including the 1e-8 runs repeated next to another solver, reached the same iteration count, status and objective (to 10 digits). A fresh clone&apos;s build reproduced the campaign&apos;s logs line for line on four instances, times aside.</p>
          </div>
        </section>

        <section aria-labelledby="fallback" className="grid gap-10 lg:grid-cols-[0.9fr_1.1fr]">
          <SectionTitle id="fallback" eyebrow="Failure handling" title="Every GPU path can hand its work back"
            lead="Each GPU path either completes or returns the work to BRISK's CPU code with a message in the log. Fault-injection switches exercise these paths." />
          <ul className="space-y-3 text-[0.98rem] leading-relaxed text-ink-2">
            {[
              ["No room on the device", "the Schur complement is factored by BRISK on the CPU."],
              ["A failed factorization", "BRISK's own regularization ladder continues, exactly as on the CPU."],
              ["A device error in the GPU assembly", "BRISK assembles that M and every later one."],
              ["A device error in the Lanczos operator", "BRISK's CPU operator is used for the rest of the run."],
              ["A device that is broken for good", "the run stops at the backend's next call with a clear message."],
            ].map(([a, b]) => (<li key={a} className="card px-5 py-3.5"><span className="font-semibold text-ink">{a}:</span> {b}</li>))}
          </ul>
        </section>

        <section aria-labelledby="prepost" className="grid gap-10 lg:grid-cols-2">
          <div className="space-y-4">
            <SectionTitle id="prepost" eyebrow="Presolve" title="BRISK's presolve, one sort faster" />
            <p className="leading-relaxed text-ink-2">The presolve is BRISK&apos;s: symmetry reduction, facial reduction, chordal decomposition, dependent rows, free-variable elimination and the dual form. cuSKY changes one routine: rebuilt constraint matrices are sorted by a stable two-pass counting sort instead of qsort, with bit-identical results (biomedP&apos;s facial reduction spent about 10 s in the qsort). <code className="font-mono text-[0.9em]">CUSKY_SORT=0</code> restores qsort.</p>
          </div>
          <div className="space-y-4">
            <SectionTitle eyebrow="Postsolve" title="Measured on the problem as read" />
            <p className="leading-relaxed text-ink-2">The postsolve is BRISK&apos;s: it undoes the presolve and measures the six DIMACS errors on the original data, which set the status. With <code className="font-mono text-[0.9em]">CUSKY_DENSE=1</code> its large direct LAPACK and BLAS calls (the Cholesky ladders of its eigenvalue tests, the recovery&apos;s solves, products and rank-k updates) are offered to the GPU from order CUSKY_DENSE_MINN, outside parallel regions.</p>
          </div>
        </section>

        <section aria-labelledby="formats" className="space-y-8">
          <SectionTitle id="formats" eyebrow="Formats and features" title="What cuSKY reads and supports"
            lead={<>cuSKY reads what BRISK reads: SDPA sparse files, SeDuMi MAT-files, CBF, MPS and QPS. The 75 benchmark instances came as {Object.entries(fmt).map(([k, v]) => `${v} ${k}`).join(" and ")} inputs.</>} />
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[720px] text-left text-sm">
              <thead><tr className="border-b border-line text-ink"><th className="px-5 py-3 font-semibold">Capability</th><th className="px-5 py-3 font-semibold">In cuSKY</th><th className="px-5 py-3 font-semibold">Notes</th></tr></thead>
              <tbody className="text-ink-2">
                {MATRIX.map(([a, b, c]) => (
                  <tr key={a} className="border-b border-line/70 last:border-0 align-top"><td className="px-5 py-3 text-ink">{a}</td><td className="whitespace-nowrap px-5 py-3 font-medium text-ink">{b}</td><td className="px-5 py-3">{c}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex flex-wrap gap-x-8 gap-y-3"><MoreLink href="/docs/usage/">Usage guide</MoreLink><MoreLink href={blob("docs/CONFIGURATION.md")}>CONFIGURATION.md on GitHub</MoreLink></div>
        </section>
      </div>
    </>
  );
}
