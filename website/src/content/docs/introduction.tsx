import Link from "next/link";
import TeX from "@/components/TeX";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { BRISK, blob } from "@/lib/site";
import { P75 } from "@/lib/data";

const S = "introduction";

export default function Introduction() {
  const fams = Array.from(new Set(P75.instances.map((i) => i.family))).sort();
  return (
    <>
      <H2 slug={S} id="what" />
      <p>
        cuSKY is a solver for semidefinite programs (SDPs). It runs the primal–dual interior-point method of <a href={BRISK.repo}>BRISK {BRISK.version}</a>,
        written by {BRISK.author} ({BRISK.affiliation}), and moves its heaviest linear algebra to an NVIDIA GPU: the assembly and Cholesky factorization of
        the Schur complement, the large dense operations on the semidefinite blocks, and the step-length computation.
      </p>
      <p>
        Everything else is BRISK&apos;s and unchanged: reading the problem, the presolve, the iteration and its policies, the stopping rules and the postsolve.
        cuSKY is built as a command-line program, <code>bin/cusky</code>, which takes BRISK&apos;s options and reads the same files. Its source is
        released under the Apache License 2.0, like BRISK.
      </p>

      <H2 slug={S} id="sdp" />
      <p>An SDP minimizes a linear function of a symmetric matrix variable subject to linear equations and positive semidefiniteness. cuSKY solves the pair</p>
      <TeX display tex={String.raw`\begin{aligned}
\text{(P)}\quad &\min_{X}\ \langle C, X\rangle &&\text{s.t.}\ \ \langle A_i, X\rangle = b_i,\ \ i=1,\dots,m,\qquad X\succeq 0,\\
\text{(D)}\quad &\max_{y,\,Z}\ b^{\top} y &&\text{s.t.}\ \ \textstyle\sum_{i=1}^{m} y_i A_i + Z = C,\qquad Z\succeq 0,
\end{aligned}`} />
      <p>
        where <TeX tex={String.raw`\langle C, X\rangle = \operatorname{tr}(CX)`} />. X may have several semidefinite blocks, diagonal (LP) blocks of
        nonnegative variables, and free variables. At an optimal pair the duality gap <TeX tex={String.raw`\langle C,X\rangle - b^{\top}y = \langle X, Z\rangle`} /> is zero.
      </p>

      <H2 slug={S} id="uses" />
      <p>SDPs arise as convex relaxations and as models in their own right. The {P75.instances.length} instances of the benchmark cuSKY was measured on come from these families:</p>
      <ul>{fams.map((f) => <li key={f}>{f} ({P75.instances.filter((i) => i.family === f).length})</li>)}</ul>
      <p>They range from m = {Math.min(...P75.instances.map((i) => i.m)).toLocaleString("en-US")} to {Math.max(...P75.instances.map((i) => i.m)).toLocaleString("en-US")} constraints and blocks of order up to {Math.max(...P75.instances.map((i) => i.nMax)).toLocaleString("en-US")}.</p>

      <H2 slug={S} id="algorithm" />
      <p>
        BRISK&apos;s method is primal–dual path-following with Mehrotra&apos;s predictor–corrector, in two variants, the homogeneous self-dual embedding and the
        infeasible start, each the other&apos;s fallback. Each iteration computes a Newton direction toward the central path. With the HKM direction, Δy solves
      </p>
      <TeX display tex={String.raw`M\,\Delta y = r,\qquad M_{ij} = \langle A_i,\ X A_j Z^{-1}\rangle,\quad i,j=1,\dots,m,`} />
      <p>
        a dense, symmetric positive definite system of order m, the Schur complement. Forming M can cost as much as m² inner products, and factoring it costs about m³/3 operations;
        ΔZ and ΔX follow with dense block operations of order n³. On large problems these steps dominate, and they are the ones cuSKY runs on the GPU.
        The step lengths keep X and Z positive definite, and BRISK&apos;s stopping rules end the iteration when the errors reach the tolerance (1e-8 by default).
      </p>
      <p>The <Link href="/features/#architecture">architecture diagram</Link> shows where each step runs.</p>

      <H2 slug={S} id="scope" />
      <Callout title="Scope">
        cuSKY currently implements GPU acceleration for BRISK&apos;s Direct SDP interior-point method. It is not yet a newly developed GPU matrix-free IPM solver.
      </Callout>
      <p>
        cuSKY is research software under development. There is no release and no publication yet, and the repository is private. The measurements on this
        site are documented in the repository&apos;s <a href={blob("docs/RESULTS_PLATO75.md")}>RESULTS_PLATO75.md</a> and <a href={blob("docs/RESULTS.md")}>RESULTS.md</a>.
      </p>
    </>
  );
}
