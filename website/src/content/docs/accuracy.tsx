import Link from "next/link";
import CodeBlock from "@/components/CodeBlock";
import TeX from "@/components/TeX";
import { H2 } from "@/components/DocsShell";
import { PLATO, blob, tree } from "@/lib/site";

const S = "accuracy";

export default function Accuracy() {
  return (
    <>
      <H2 slug={S} id="dimacs" />
      <p>
        The accuracy of an approximate solution (X, y, Z) is measured by six relative errors, defined for the 7th DIMACS Implementation Challenge and used by
        <a href={PLATO.url}> PLATO</a>. With the dual slack taken as Z = C − A*(y), as the definition prescribes for codes that do not return their own Z:
      </p>
      <TeX display tex={String.raw`\begin{aligned}
\mathrm{err}_1 &= \frac{\lVert \mathcal{A}(X) - b\rVert_2}{1+\lVert b\rVert_1}, &
\mathrm{err}_2 &= \frac{\max\{0,\,-\lambda_{\min}(X)\}}{1+\lVert b\rVert_1}, &
\mathrm{err}_3 &= \frac{\lVert \mathcal{A}^{*}(y)+Z-C\rVert_F}{1+\lVert C\rVert_1},\\[4pt]
\mathrm{err}_4 &= \frac{\max\{0,\,-\lambda_{\min}(Z)\}}{1+\lVert C\rVert_1}, &
\mathrm{err}_5 &= \frac{\langle C,X\rangle - b^{\top}y}{1+\lvert\langle C,X\rangle\rvert+\lvert b^{\top}y\rvert}, &
\mathrm{err}_6 &= \frac{\langle X,Z\rangle}{1+\lvert\langle C,X\rangle\rvert+\lvert b^{\top}y\rvert}.
\end{aligned}`} />
      <p>
        Here ‖b‖₁ = Σ<sub>i</sub> |b<sub>i</sub>| and ‖C‖₁ = Σ<sub>ij</sub> |C<sub>ij</sub>|, the sum of the absolute entries of the full symmetric matrices
        (LP blocks as vectors), and ‖·‖<sub>F</sub> is the Frobenius norm. λ<sub>min</sub> is the smallest eigenvalue over all semidefinite blocks and the smallest LP component.
        With Z = C − A*(y), err3 is zero. err5 is signed; a negative gap is no better than a positive one, so the <strong>DIMACS error</strong> of a solution is
        {" "}<TeX tex={String.raw`\max_j\lvert\mathrm{err}_j\rvert`} />. It is the measure cuSKY prints and stops on, and the one cuLoRADS prints.
        The definition introduces err6 only for X and Z in the cone; the benchmarks count it always, as BRISK&apos;s own test does.
      </p>

      <H2 slug={S} id="feasibility" />
      <ul>
        <li><strong>Primal feasibility:</strong> err1 measures the equations A(X) = b, err2 how far X is from positive semidefinite.</li>
        <li><strong>Dual feasibility:</strong> err3 measures A*(y) + Z = C, err4 how far Z is from positive semidefinite.</li>
        <li><strong>Objective gap:</strong> err5 compares the primal and dual objectives.</li>
        <li><strong>Complementarity:</strong> err6 measures ⟨X, Z⟩, which is zero at an optimal pair.</li>
      </ul>
      <p>A solver can be accurate on one side only: a primal objective close to the optimum says nothing about the dual&apos;s feasibility, and the six errors judge both.</p>

      <H2 slug={S} id="checker" />
      <p>
        <code>tools/dimacs_check.py</code> recomputes the six errors from the original problem file with NumPy and SciPy, without solver code. It reads SDPA and
        SeDuMi inputs, BRISK&apos;s and cuSKY&apos;s X and y files, and cuLoRADS&apos;s saved low-rank factors (X = UUᵀ), and reports the six errors and the DIMACS error,
        the objectives, eigenvalue ranges and the rounding scale of each computation.
      </p>
      <CodeBlock caption="check a cuSKY solution" code={`bin/cusky problem.dat-s -mixed 0 -x sol.X -y sol.y
python3 tools/dimacs_check.py problem.dat-s --brisk sol --out check.json`} />
      <p>
        <strong>Revision of 2026-11-23.</strong> Earlier, the checker summed ⟨C,X⟩, each A<sub>i</sub>(X) − b<sub>i</sub> and the entries of C − A*(y) as running sums in input order.
        On dense constraints with cancellation, that rounding exceeded the quantity being measured. The revision computes ⟨C,X⟩, every A<sub>i</sub>(X) − b<sub>i</sub> and b′y exactly,
        rounded once: each product is split exactly (TwoProduct) and the terms are added with <code>math.fsum</code>. It accumulates C − A*(y) in extended precision, with an a-posteriori error bound.
        Rechecking all 789 PLATO75 solutions of the cuSKY and cuLoRADS campaigns changed no verdict under the DIMACS error
        (<a href={tree("results/dimacs_checker_fix_2026-11-23")}>results/dimacs_checker_fix_2026-11-23</a>).
        The numbers on this site come from the revised checker.
      </p>
      <p>
        An audit on 2026-11-16 compared the checker with both solvers&apos; printed errors on every campaign run: its values reproduce cuSKY&apos;s on all 225 solutions,
        and cuLoRADS&apos;s wherever cuLoRADS computes the same quantity (<a href={tree("results/plato75/dimacs_audit")}>results/plato75/dimacs_audit</a>).
      </p>

      <H2 slug={S} id="convention" />
      <p>
        The primary convention, used for every solver and every result on this site, reconstructs the dual slack from the original data and the returned y:
        Z := C − A*(y). Then err3 = 0 by construction, and dual feasibility is judged by err4, the most negative eigenvalue of that Z.
        This is not a test of the solver&apos;s own internal slack, which may differ after presolve and postsolve.
        A split free variable&apos;s reconstructed slack c<sub>f</sub> − A<sub>f</sub>′y must be 0, and its size counts in err4.
      </p>

      <H2 slug={S} id="stability" />
      <ul>
        <li><strong>FP64.</strong> With <code>-mixed 0</code> every factorization is in double precision, and the CUDA kernels are compiled without fused multiply–adds.</li>
        <li><strong>Deterministic.</strong> Repeated runs reach the same iterates, so a result can be reproduced exactly on the same kind of node.</li>
        <li><strong>Small errors, large solutions.</strong> The DIMACS errors are relative to the data, not to the solution. When ‖Z‖ or ‖y‖ is very large, a small error does not bound the objective&apos;s error; diamond_patch and swissroll are such cases (<a href={blob("docs/RESULTS_PLATO75.md")}>the report</a>, section 5). Objective agreement with a reference is therefore reported separately, and no objective bound is claimed as certified.</li>
      </ul>
      <p>The benchmark views built on these errors are on the <Link href="/benchmarks/#methodology">benchmark page</Link>.</p>
    </>
  );
}
