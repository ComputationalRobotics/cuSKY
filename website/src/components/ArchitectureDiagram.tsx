// The computation pipeline of one cuSKY solve: BRISK's control flow on the host, with the GPU taking the heavy kernels
// of each interior-point iteration when they are large enough. Facts: README.md ("What runs on the GPU"),
// docs/CONFIGURATION.md and tools/apply_*_hooks.py.

type Box = { x: number; y: number; w: number; h: number; title: string; lines: string[]; gpu?: boolean; id: string };

const BOXES: Box[] = [
  { id: "input", x: 24, y: 64, w: 150, h: 92, title: "Input", lines: ["SDPA .dat-s, SeDuMi .mat,", "CBF, MPS, QPS"] },
  { id: "presolve", x: 24, y: 196, w: 150, h: 118, title: "Presolve", lines: ["symmetry, facial", "reduction, chordal,", "dependent rows", "(BRISK, CPU)"] },
  { id: "iterate", x: 236, y: 64, w: 196, h: 92, title: "Iterate and policies", lines: ["X, y, Z; predictor–", "corrector, regularization"] },
  { id: "check", x: 640, y: 64, w: 196, h: 92, title: "Convergence check", lines: ["BRISK's stopping rules,", "tolerance 1e-8 by default"] },
  { id: "asm", x: 236, y: 300, w: 182, h: 118, gpu: true, title: "Schur assembly", lines: ["M (m × m) from the", "constraint data, with", "the sparse-Z products"] },
  { id: "chol", x: 436, y: 300, w: 160, h: 118, gpu: true, title: "Cholesky of M", lines: ["cuSOLVER Xpotrf,", "FP64 (-mixed 0)"] },
  { id: "newton", x: 614, y: 300, w: 196, h: 118, gpu: true, title: "Newton direction", lines: ["Xpotrs solves for Δy;", "ΔX and ΔZ with the", "dense block algebra"] },
  { id: "step", x: 828, y: 300, w: 172, h: 118, gpu: true, title: "Step lengths", lines: ["Lanczos operator", "L⁻¹ D L⁻ᵀ on the", "device"] },
  { id: "postsolve", x: 896, y: 64, w: 180, h: 118, title: "Postsolve", lines: ["undo presolve; six", "DIMACS errors on the", "problem as read"] },
  { id: "output", x: 896, y: 196, w: 180, h: 92, title: "Output", lines: ["status, log summary;", "X, y, Z (-x, -y, -z)"] },
];

function BoxEl({ b }: { b: Box }) {
  return (
    <g>
      <rect x={b.x} y={b.y} width={b.w} height={b.h} rx={10} strokeWidth={1.25}
        className={b.gpu ? "fill-crimson/[0.07] stroke-crimson/60" : "fill-surface stroke-line"} />
      <text x={b.x + 14} y={b.y + 26} className="fill-ink font-sans text-[14px] font-semibold">{b.title}</text>
      {b.lines.map((l, i) => (
        <text key={i} x={b.x + 14} y={b.y + 48 + i * 18} className="fill-ink-2 font-sans text-[12.5px]">{l}</text>
      ))}
    </g>
  );
}

function Arrow({ d, label, lx, ly, gpu = false }: { d: string; label?: string; lx?: number; ly?: number; gpu?: boolean }) {
  return (
    <g>
      <path d={d} fill="none" strokeWidth={1.4} className={gpu ? "stroke-crimson" : "stroke-ink-3"} markerEnd={gpu ? "url(#ah-c)" : "url(#ah)"} />
      {label && <text x={lx} y={ly} className="fill-ink-3 font-mono text-[11px]">{label}</text>}
    </g>
  );
}

export default function ArchitectureDiagram() {
  return (
    <figure className="card overflow-hidden" aria-labelledby="arch-cap">
      <div className="overflow-x-auto">
        <svg viewBox="0 0 1100 480" className="min-w-[860px]" role="img" aria-labelledby="arch-title arch-desc">
          <title id="arch-title">cuSKY's computation pipeline</title>
          <desc id="arch-desc">
            The input is read and presolved on the CPU. Each interior-point iteration assembles the Schur complement, factors it,
            computes the Newton direction and the step lengths, on the GPU when the work is large enough, and checks convergence
            on the CPU. Postsolve and output run on the CPU.
          </desc>
          <defs>
            <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0 0 10 5 0 10z" className="fill-ink-3" />
            </marker>
            <marker id="ah-c" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0 0 10 5 0 10z" className="fill-crimson" />
            </marker>
          </defs>
          {/* lanes */}
          <rect x="8" y="10" width="1084" height="268" rx="14" className="fill-surface-2/50" />
          <rect x="216" y="282" width="876" height="188" rx="14" className="fill-crimson/[0.035]" />
          <text x="24" y="38" className="fill-ink-3 font-mono text-[11px] uppercase tracking-[0.14em]">Host · CPU (BRISK&apos;s control flow)</text>
          <text x="236" y="458" className="fill-crimson font-mono text-[11px] uppercase tracking-[0.14em]">Device · NVIDIA GPU (when the work is large enough)</text>
          {/* the iteration loop frame */}
          <rect x="216" y="48" width="660" height="124" rx="12" fill="none" strokeWidth={1} className="stroke-line" />
          <text x="452" y="108" className="fill-ink-3 font-sans text-[12.5px] italic">one interior-point iteration</text>
          <text x="452" y="126" className="fill-ink-3 font-sans text-[12.5px] italic">repeats until converged</text>
          {BOXES.map((b) => <BoxEl key={b.id} b={b} />)}
          {/* flow */}
          <Arrow d="M99 156 V192" />
          <Arrow d="M174 255 H205 V110 H232" />
          <Arrow d="M327 156 V296" gpu label="data, X, Z⁻¹ →" lx={334} ly={232} />
          <Arrow d="M418 359 H432" gpu />
          <Arrow d="M596 359 H610" gpu />
          <Arrow d="M810 359 H824" gpu />
          <Arrow d="M852 300 V250 H738 V160" label="← Δy, steps" lx={760} ly={242} />
          <Arrow d="M640 82 H436" label="not converged" lx={480} ly={74} />
          <Arrow d="M836 110 H892" />
          <Arrow d="M986 182 V192" />
        </svg>
      </div>
      <figcaption id="arch-cap" className="border-t border-line px-5 py-4 text-sm leading-relaxed text-ink-2">
        <strong className="text-ink">Data movement.</strong> When the assembly runs on the GPU with <code className="font-mono text-[0.85em]">CUSKY_GPUASM_NOHOST=1</code>,
        the m × m Schur complement stays in device memory; otherwise it is copied to the device for the factorization. The
        right-hand side goes to the device and Δy comes back (m numbers per solve). Dense block operands move per call
        through pinned host memory. Each crimson step hands its work back to BRISK&apos;s CPU code when it is too small or
        when the device fails.
      </figcaption>
    </figure>
  );
}
