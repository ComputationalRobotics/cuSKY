import CodeBlock from "@/components/CodeBlock";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { blob } from "@/lib/site";

const S = "configuration";
type R = [string, string];
const T = ({ rows }: { rows: R[] }) => (
  <table>
    <thead><tr><th>Variable</th><th>Meaning and default</th></tr></thead>
    <tbody>{rows.map(([a, b]) => <tr key={a}><td><code>{a}</code></td><td>{b}</td></tr>)}</tbody>
  </table>
);

export default function Configuration() {
  return (
    <>
      <p>cuSKY takes BRISK&apos;s command-line options unchanged. Its GPU layer reads its own settings from the environment, documented here from the repository&apos;s <a href={blob("docs/CONFIGURATION.md")}>CONFIGURATION.md</a>. The defaults leave every opt-in path off: the binary then runs BRISK&apos;s algorithm with only the dense Schur complement on the GPU.</p>

      <H2 slug={S} id="benchmark" />
      <p>The GPU comparison preset uses the following configuration. The ordinary-settings timing leaves these environment switches at their defaults.</p>
      <CodeBlock caption="the benchmark configuration" code={`CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 \\
CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 CUSKY_DIRECT_ONLY=1 \\
OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1 \\
bin/cusky problem.dat-s -mixed 0 -threads 12 -v`} />

      <H2 slug={S} id="stage2" />
      <T rows={[
        ["CUSKY_GPU=0", "BRISK's CPU code everywhere; the log is then identical to BRISK's, apart from times"],
        ["CUSKY_GPU_MINM", "the smallest Schur order sent to the GPU (default 1,000)"],
        ["CUSKY_GPU_SOFTM", "below this order the Schur complement stays on the CPU unless the GPU assembly takes it (the campaigns: 3,000)"],
        ["CUSKY_DEVICE", "the CUDA device (default 0)"],
        ["CUSKY_MV=cpu", "products with M on the host"],
        ["CUSKY_PIN=0", "do not page-lock the host copy of M"],
        ["CUSKY_VERBOSE=1", "a device summary at exit (2: one line per factorization)"],
      ]} />

      <H2 slug={S} id="stage3" />
      <T rows={[
        ["CUSKY_GPUASM=1", "assemble M on the GPU when BRISK's estimate of an assembly's work reaches CUSKY_GPUASM_MINFLOPS (default 2e10; the campaigns: 5e10). Covers sparse SDP blocks, dense constraints, LP blocks and free-variable modes 2 and 3. =2 always assembles on the GPU"],
        ["CUSKY_GPUASM_LARGEN, CUSKY_GPUASM_LARGEDIV", "with a block of order at least LARGEN (4,096), the threshold is divided by LARGEDIV (5)"],
        ["CUSKY_GPUASM_NOHOST=1", "a device-assembled M stays on the device only (no host copy); not with free variables or CUSKY_MV=cpu"],
        ["CUSKY_ASM_LIGHTSM", "light-route staging (24 KB)"],
        ["CUSKY_ASM_HEAVYMAXN", "the largest block order of the heavy route (2,048)"],
        ["CUSKY_ASM_HBYTES", "heavy batch memory (4 GB)"],
        ["CUSKY_ASM_IL", "interleaved gather (on)"],
        ["CUSKY_ASM_LPMAX", "LP pair cap (2e8)"],
        ["CUSKY_ASM_GBYTES", "dense-constraint chunk (2 GB)"],
        ["CUSKY_ASM_BIGHEAVY", "product-entry cap for many-row constraints in large blocks (64 · 4096²)"],
        ["CUSKY_ASM_KERNEL, CUSKY_ASM_LIGHTNR, CUSKY_ASM_HB", "kernel variant (3 = light/heavy split), the light constraints' row limit (16), heavy batch size (64)"],
      ]} />

      <H2 slug={S} id="stage4" />
      <T rows={[
        ["CUSKY_DENSE=1", "BRISK's large dense kernels on the GPU from block order CUSKY_DENSE_MINN (default 1,000; the campaigns: 1,024): products, triangular solves, Cholesky, inverse, tridiagonalization, eigensolver and the pattern product"],
        ["CUSKY_DENSE_LZ=0", "keep the Lanczos operator of the step-length computation on the CPU"],
        ["CUSKY_DN_COLDFLOPS", "until another part has started CUDA, dense calls stay on the CPU until their total work reaches this (default 6e10 flops), so small problems never start CUDA"],
        ["CUSKY_ZSP=1", "the sparse-Z products (Z⁻¹ F_p R) on the GPU from order CUSKY_ZSP_MINN (1,024); CUSKY_ZSP_LDPAD=1 pads the leading dimension"],
        ["CUSKY_DENSE_PINNED=0, CUSKY_DENSE_CHUNK", "pageable instead of pinned transfers; the chunk size (64 MB)"],
      ]} />

      <H2 slug={S} id="structured" />
      <p>The structured Newton path (build d10 and later) is off unless <code>CUSKY_STRUCT=1</code>; off, the solve is the general Direct IPM, bit for bit.</p>
      <T rows={[
        ["CUSKY_STRUCT=1", "detect chain structure on the Schur complement's pattern (printed as cuSKY structure: ...), try the structured order, raise the pattern cap when a chain is found, and factor large sparse Schur complements on the GPU"],
        ["CUSKY_STRUCT_ORDER=0, CUSKY_STRUCT_ORDER_FACTOR", "do not try the structured order; it is taken only when its symbolic flops are below FACTOR (1.0) times BRISK's own order's"],
        ["CUSKY_SPGPU=0|1", "the GPU factorization, solves and products of the sparse Schur factor (default: as CUSKY_STRUCT)"],
        ["CUSKY_SPGPU_MINFLOPS, CUSKY_SPGPU_MINSN", "the factors the GPU takes: at least 1e11 flops, and 1e8 flops per supernode; smaller factors stay on BRISK's 12-core CPU factorization"],
        ["CUSKY_ADJCAP", "the Schur pattern's adjacency cap: BRISK's 2e8, raised with the memory (at most 2e9) only when a chain is found; a number forces it"],
        ["CUSKY_SPGPU_SOLVE=0, CUSKY_SPGPU_MV=0, CUSKY_SPGPU_LAZY=0", "triangular solves, products with M, or the factor's host copy after every factorization, on the CPU as before"],
        ["CUSKY_SPGPU_REGISTER=0, CUSKY_SPGPU_PINNED=0, CUSKY_SPGPU_SKIPCOPY=0, CUSKY_SPGPU_NB2", "transfer and blocking options: page-locking of the assembled values, the pinned staging buffer, the host copy of the values, the strip width (256)"],
        ["CUSKY_SPGPU_CHECK=1, CUSKY_SPGPU_VERIFY=1, CUSKY_SPGPU_MVCHECK=1, CUSKY_SPGPU_RECHECK=0", "tests: a residual probe of each GPU factor; the CPU factor computed too and compared entry by entry; the CPU's products compared; no CPU re-check of a solve that missed its target"],
      ]} />

      <H2 slug={S} id="host" />
      <T rows={[
        ["CUSKY_SORT=0", "restore BRISK's qsort in presolve (cuSKY's counting sort is bit-identical and faster)"],
        ["CUSKY_MFTRY_GPU=1", "a policy change, off by default and reported separately: BRISK's rule for trying the matrix-free method first prices the factored method's m³/3 at CUSKY_MFTRY_RATE (default 1e13 flop/s) when the Schur complement would be factored on the GPU"],
      ]} />
      <Callout kind="warn" title="A policy option">CUSKY_MFTRY_GPU changes which method BRISK tries first. It was not part of either campaign&apos;s configuration; its measurements are reported separately in the repository.</Callout>

      <H2 slug={S} id="diagnostics" />
      <T rows={[
        ["CUSKY_INJECT_NOMEM, CUSKY_INJECT_FACTFAIL, CUSKY_INJECT_FLOATFAIL", "force the CPU fallback (no device room) or failed factorizations"],
        ["CUSKY_DN_INJECT=k, CUSKY_ASM_INJECT=k", "the k-th device operation of the dense offload, or the k-th block assembly, fails"],
        ["CUSKY_ASM_TIMING=1", "GPU time per route and block at every assembly"],
        ["CUSKY_ASM_PROBE=1,8,16 or all", "at those assemblies, also assemble on the GPU and compare with BRISK's M"],
        ["CUSKY_PROF_DENSE=1, CUSKY_ZSP_TIMING=1, CUSKY_ZSP_PROBE=k", "timers per size class; sparse-Z timing; compute the first k sparse-Z products both ways and compare"],
        ["CUSKY_DUMP_DIR, CUSKY_DUMP_CALLS, CUSKY_DUMP_MAXM", "dump real Schur complements"],
      ]} />
    </>
  );
}
