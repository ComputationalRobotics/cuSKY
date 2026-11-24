import Link from "next/link";
import CodeBlock from "@/components/CodeBlock";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { blob } from "@/lib/site";
import { EXAMPLE_JOB, excerpt, exampleLog } from "@/lib/examples";

const S = "usage";

export default function Usage() {
  const log = exampleLog("theta3.default");
  return (
    <>
      <H2 slug={S} id="cli" />
      <p>cuSKY is called like BRISK: the problem file first, then options.</p>
      <CodeBlock caption="a bundled example" code={`export OMP_NUM_THREADS=12 OPENBLAS_NUM_THREADS=1
bin/cusky third_party/brisk-1.6.5/examples/theta3.dat-s -mixed 0 -threads 12 -v`} />
      <p>The configuration of the benchmarks, writing the solution for an independent check:</p>
      <CodeBlock caption="the benchmark configuration" code={`CUSKY_GPUASM=1 CUSKY_GPUASM_MINFLOPS=5e10 CUSKY_GPUASM_NOHOST=1 CUSKY_DENSE=1 CUSKY_DENSE_MINN=1024 \\
CUSKY_ZSP=1 CUSKY_GPU_SOFTM=3000 bin/cusky problem.dat-s -mixed 0 -threads 12 -v -x sol.X -y sol.y`} />

      <H2 slug={S} id="formats" />
      <table>
        <thead><tr><th>Format</th><th>Files</th><th>Notes</th></tr></thead>
        <tbody>
          <tr><td>SDPA sparse</td><td><code>.dat-s</code></td><td>C = −F₀, Aᵢ = Fᵢ, b = the file&apos;s c vector; negative block sizes are LP blocks</td></tr>
          <tr><td>SeDuMi MAT-file</td><td><code>.mat</code></td><td>A (or Aᵗ), b, c and K: free variables, LP, second-order and semidefinite cones</td></tr>
          <tr><td>Conic Benchmark Format</td><td><code>.cbf</code></td><td>read by BRISK</td></tr>
          <tr><td>MPS, QPS</td><td><code>.mps</code>, <code>.qps</code></td><td>linear and quadratic programs, solved by BRISK&apos;s own code</td></tr>
        </tbody>
      </table>
      <p>The GPU paths serve the semidefinite part; linear, quadratic and second-order cone programs without semidefinite blocks run BRISK&apos;s CPU code.</p>

      <H2 slug={S} id="options" />
      <p>All options are BRISK&apos;s; <a href={blob("third_party/brisk-1.6.5/OPTIONS.md")}>OPTIONS.md</a> documents every one. The ones most runs need:</p>
      <table>
        <thead><tr><th>Option</th><th>Meaning</th><th>Default</th></tr></thead>
        <tbody>
          <tr><td><code>-acc low|default|high</code></td><td>tolerance 1e-6, 1e-8 or 1e-10</td><td><code>default</code></td></tr>
          <tr><td><code>-tol t</code></td><td>the tolerance itself (overrides <code>-acc</code>); the benchmarks used <code>-tol 1e-4</code></td><td>1e-8</td></tr>
          <tr><td><code>-maxit k</code></td><td>iteration limit</td><td>100</td></tr>
          <tr><td><code>-timelimit s</code></td><td>wall-clock limit in seconds</td><td>none</td></tr>
          <tr><td><code>-threads k</code></td><td>OpenMP threads (a positive k forces k); otherwise <code>OMP_NUM_THREADS</code>, else all cores</td><td>automatic</td></tr>
          <tr><td><code>-v</code>, <code>-q</code></td><td>verbose, quiet</td><td></td></tr>
          <tr><td><code>-x f</code>, <code>-y f</code>, <code>-z f</code></td><td>write X (lines <code>block i j value</code>, upper triangle), y (one value per line) or Z = C − Aᵀy of the original problem</td><td></td></tr>
          <tr><td><code>-mixed k</code></td><td>single-precision Schur factor with PCG: −1 automatic (m ≥ 1,000), 0 off, 1 on</td><td>−1</td></tr>
        </tbody>
      </table>
      <p>An unknown option or a bad value is an error, never silently ignored.</p>

      <H2 slug={S} id="precision" />
      <p>
        Use <code>-mixed 0</code>. It makes every factorization FP64, the setting the GPU paths were validated with; BRISK&apos;s automatic default would pick
        FP32 factors from Schur order 1,000. BRISK&apos;s high-precision solver (<code>-prec dd</code>, <code>qd</code> or a number of digits) runs its own
        arithmetic on the CPU and has not been tested with cuSKY.
      </p>

      <H2 slug={S} id="gpu" />
      <p>cuSKY&apos;s GPU layer reads its settings from the environment. With none set, only the dense Schur complement runs on the GPU (from order 1,000):</p>
      <table>
        <thead><tr><th>Variable</th><th>Effect</th></tr></thead>
        <tbody>
          <tr><td><code>CUSKY_GPU=0</code></td><td>BRISK&apos;s CPU code everywhere; the log is then BRISK&apos;s, apart from times</td></tr>
          <tr><td><code>CUSKY_DEVICE=k</code></td><td>the CUDA device to use (default 0)</td></tr>
          <tr><td><code>CUSKY_GPU_SOFTM=k</code></td><td>below this order the Schur complement stays on the CPU unless the GPU assembly takes it (the benchmarks: 3,000)</td></tr>
          <tr><td><code>CUSKY_GPUASM=1</code></td><td>assemble the Schur complement on the GPU when BRISK&apos;s work estimate is large enough</td></tr>
          <tr><td><code>CUSKY_DENSE=1</code></td><td>BRISK&apos;s large dense block kernels on the GPU (and the step-length operator)</td></tr>
          <tr><td><code>CUSKY_ZSP=1</code></td><td>the sparse-Z products on the GPU</td></tr>
          <tr><td><code>CUSKY_VERBOSE=1</code></td><td>a device summary at exit (<code>2</code>: one line per factorization)</td></tr>
          <tr><td><code>CUSKY_STRUCT=1</code></td><td>the structured Newton path (build d11 and later): structure detection on a sparse Schur complement, the structured order when it costs fewer flops, and the GPU factorization of large sparse factors; off by default</td></tr>
        </tbody>
      </table>
      <p>Every variable, threshold and default is in the <Link href="/docs/configuration/">configuration reference</Link>.</p>

      <H2 slug={S} id="fallback" />
      <ul>
        <li><strong>No room on the device:</strong> the Schur complement is factored by BRISK on the CPU.</li>
        <li><strong>A failed factorization:</strong> BRISK&apos;s own regularization ladder continues, as on the CPU.</li>
        <li><strong>A device error in the assembly:</strong> BRISK assembles that M and every later one.</li>
        <li><strong>A device error in the Lanczos operator:</strong> BRISK&apos;s CPU operator for the rest of the run.</li>
        <li><strong>A device broken for good:</strong> the run stops at the backend&apos;s next call with a clear message.</li>
        <li><strong>The structured path:</strong> any failure of the GPU sparse factorization (device error, memory, a non-positive pivot) hands the same values to BRISK&apos;s CPU factorization; the log counts every such decision.</li>
      </ul>
      <p>To force the CPU, set <code>CUSKY_GPU=0</code>. The injection switches that test these paths are listed in the configuration reference.</p>

      <H2 slug={S} id="output" />
      <p>
        The log shows the presolve, one line per iteration, the status and the six DIMACS errors measured on the problem as read, and a summary.
        This is theta3 (m = 1,106, one block of order 150) with the default environment, on {EXAMPLE_JOB.node} ({EXAMPLE_JOB.date}):
      </p>
      <CodeBlock caption="bin/cusky theta3.dat-s -mixed 0 -threads 12 -v (excerpt)" lang="text"
        code={excerpt(log, /^BRISK 1\.6\.5 interior-point SDP solver/, /^Solved to DIMACS error/)} />
      <p>With <code>CUSKY_VERBOSE=1</code>, cuSKY adds a device summary:</p>
      <CodeBlock caption="the device summary" lang="text" code={log.split("\n").filter((l) => l.startsWith("cuSKY summary")).join("\n")} />
      <p>The complete logs, with the benchmark configuration too, are on the <Link href="/download/#example">Get started</Link> page.</p>

      <H2 slug={S} id="status" />
      <table>
        <thead><tr><th>Exit code</th><th>Status</th></tr></thead>
        <tbody>
          <tr><td>0</td><td>OPTIMAL: the largest error reached the tolerance</td></tr>
          <tr><td>10</td><td>SOLVED TO REDUCED ACCURACY: the largest error is at most 1e-6 (with <code>-prec</code>: the precision limit was reached first)</td></tr>
          <tr><td>11, 12</td><td>primal infeasible, dual infeasible</td></tr>
          <tr><td>13</td><td>iteration limit</td></tr>
          <tr><td>14</td><td>numerical difficulties</td></tr>
          <tr><td>15</td><td>time limit</td></tr>
          <tr><td>1, 2</td><td>usage error, input error</td></tr>
        </tbody>
      </table>
      <Callout kind="warn" title="Which errors the status uses">
        The status compares the largest of err1, err2, err4, |err5| and |err6| with the tolerance, in BRISK&apos;s normalization (sums of absolute values).
        The 7th DIMACS Challenge normalizes by the largest absolute value, which can be stricter by orders of magnitude. See <Link href="/docs/accuracy/#normalization">Numerical accuracy</Link>.
      </Callout>
    </>
  );
}
