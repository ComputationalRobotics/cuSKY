import type { Metadata } from "next";
import { PageHeader } from "@/components/ui";
import { REPO, blob } from "@/lib/site";

export const metadata: Metadata = { title: "Changelog" };

export default function Changelog() {
  const ENTRIES: { date: string; title: string; items: string[] }[] = [
    { date: "2026-11-28", title: "H200 tolerance measurements", items: [
      "The benchmark dashboard uses 1e-4 for the current cuSKY SDP default. It includes ordinary-settings measurements and three matched tolerances against CPU BRISK on all 75 inputs.",
    ] },
    { date: "2026-11-24", title: "The DIMACS error and the d11 measurements", items: [
      "The 75-instance experiment used cuSKY build d11, BRISK's direct interior-point method (CUSKY_DIRECT_ONLY=1): solved 75 / 73 / 69 of 75 at 1e-4 / 1e-6 / 1e-8.",
      "The checker's default and this site's only accuracy measure is the DIMACS error: the largest of the six DIMACS errors, normalized by 1 + Σ|b_i| and 1 + Σ|C_ij|, the measure cuSKY prints and stops on. Every view, count and time on the site is judged by it.",
    ] },
    { date: "2026-11-23", title: "Structured Direct IPM and a corrected checker", items: [
      "An optional, automatically detected Newton path (CUSKY_STRUCT=1, build d11). It detects chains of blocks in a sparse Schur complement, takes the structured elimination order where it costs fewer flops, and factors large sparse Schur complements on the GPU (multifrontal, BRISK's pivot rule). Every solve is validated against the full matrix, with a CPU fallback. Off, the solver is unchanged.",
      "The 75 instances solved at 1e-4, 1e-6 and 1e-8 with the path off and on (the benchmarks page).",
      "The DIMACS checker computes the objectives and residuals exactly (rounded once). Rechecking every earlier solution changed no verdict under the DIMACS error.",
    ] },
    { date: "2026-11-16", title: "This website (local preview)", items: ["A research website for local review, built from the validated results; not deployed."] },
    { date: "2026-11-16", title: "Repository and audit", items: [
      `The private repository yukuan-wei/cuSKY (now ComputationalRobotics/cuSKY), verified at commit ${REPO.verifiedCommit.slice(0, 12)}.`,
      "An audit of the DIMACS computation against both solvers' printed errors: the checker reproduces cuSKY's on all 225 campaign solutions.",
      "A fresh clone built, passed the GPU unit tests and reproduced the campaign's logs on four instances; build.sh now links the unit tests with the CUDA library path.",
    ] },
    { date: "2026-11-15/16", title: "75-instance comparison with cuLoRADS 1.1.0", items: [
      "All 75 PLATO sparse-SDP instances on H200 nodes, four accuracy views, every solution checked independently.",
    ] },
    { date: "2026-11-13/14", title: "Final 73-instance campaign against BRISK 1.6.5", items: [
      "Total time was 4.18× lower and SGM₁₀ was 1.65× lower at 1e-8. At 1e-6 the factors were 3.66× and 1.60×.",
      "The build of this campaign (b33); it identifies itself as cuSKY 0.1 in its logs. There is no release.",
    ] },
    { date: "2026-11-13", title: "Stage 5 and round 2", items: [
      "Short instances: a cold-start rule keeps small dense work on the CPU until CUDA is worth starting.",
      "Failure handling of the newer GPU paths, tested by fault injection.",
      "The sparse-Z products on the GPU, large blocks, the end phase, a faster sort in presolve, and the matrix-free policy option.",
    ] },
    { date: "2026-11-12", title: "Stage 4 and the first H200 campaigns", items: [
      "BRISK's large dense block kernels on the GPU (CUSKY_DENSE).",
      "The GPU assembly extended to LP blocks, dense constraints and free variables.",
      "The first H200 PLATO campaign, with an independent check of every solution.",
    ] },
    { date: "2026-11-11", title: "Stages 1 to 3", items: [
      "BRISK 1.6.5 as the reference, and the feasibility study.",
      "The dense Schur complement on the GPU: cuSOLVER Cholesky and solves in FP64, with CPU fallback.",
      "A first GPU assembly of the Schur complement, measured in place.",
    ] },
  ];
  return (
    <>
      <PageHeader eyebrow="Changelog" title="Project history"
        lead={<>From the repository&apos;s records (<a className="link" href={blob("docs/RESULTS.md")}>RESULTS.md</a>, <a className="link" href={blob("docs/RESULTS_PLATO75.md")}>RESULTS_PLATO75.md</a> and the commit history). There are no releases yet.</>} />
      <div className="container-page py-14">
        <ol className="relative mx-auto max-w-3xl border-l border-line pl-8">
          {ENTRIES.map((e) => (
            <li key={e.date + e.title} className="mb-12 last:mb-0">
              <span aria-hidden className="absolute -left-[5px] mt-2 h-2.5 w-2.5 rounded-full border-2 border-bg bg-crimson" />
              <p className="font-mono text-xs text-ink-3">{e.date}</p>
              <h2 className="mt-1 font-serif text-2xl font-semibold">{e.title}</h2>
              <ul className="mt-3 list-disc space-y-1.5 pl-5 text-[0.98rem] leading-relaxed text-ink-2 marker:text-ink-3">{e.items.map((t) => <li key={t}>{t}</li>)}</ul>
            </li>
          ))}
        </ol>
      </div>
    </>
  );
}
