import CodeBlock from "@/components/CodeBlock";
import Tabs from "@/components/Tabs";
import { H2 } from "@/components/DocsShell";
import { Callout } from "@/components/ui";
import { REPO, blob } from "@/lib/site";

const S = "installation";

export default function Installation() {
  return (
    <>
      <H2 slug={S} id="requirements" />
      <table>
        <thead><tr><th>Component</th><th>Requirement</th></tr></thead>
        <tbody>
          <tr><td>GPU</td><td>NVIDIA, compute capability 8.0 or 9.0 (the build targets <code>sm_80</code> and <code>sm_90</code>). Tested on the A100 (40 GB, also a MIG 3g.20gb slice) and the H200 (141 GB). FP64 throughput matters.</td></tr>
          <tr><td>GPU memory</td><td>The dense Schur complement needs 8m² bytes in FP64: 64 GB at m = 90,020 (theta123). Problems with m above about 130,000 do not fit one H200; the factorization then goes back to BRISK&apos;s CPU code.</td></tr>
          <tr><td>Host</td><td>Linux x86-64. The build uses <code>-march=native</code>, like BRISK&apos;s Makefile; tested on Intel Xeon Sapphire Rapids hosts.</td></tr>
          <tr><td>Compiler</td><td>GCC 12.2 (the build checks the version; <code>CUSKY_GCC_CHECK=0</code> accepts another).</td></tr>
          <tr><td>CUDA</td><td>CUDA 12.9: nvcc, cuBLAS, cuSOLVER and the runtime.</td></tr>
          <tr><td>BLAS / LAPACK</td><td>OpenBLAS 0.3.34 with pthreads.</td></tr>
          <tr><td>Checker and analysis</td><td>Python 3.11 with NumPy and SciPy (the analysis also uses h5py and Matplotlib; versions in <code>bench/plato75/requirements-bench.txt</code>).</td></tr>
        </tbody>
      </table>

      <H2 slug={S} id="access" />
      <Callout kind="private" title="The repository is private">
        Cloning <code>ComputationalRobotics/cuSKY</code> needs an invitation from its owner. There is no binary release or package, so cuSKY is built from source.
      </Callout>
      <Tabs label="Clone with" tabs={[
        { id: "ssh", label: "SSH", content: <CodeBlock caption="SSH (a key registered with GitHub)" code={`git clone ${REPO.ssh}`} /> },
        { id: "https", label: "HTTPS", content: <CodeBlock caption="HTTPS (a personal access token)" code={`git clone ${REPO.https}`} /> },
      ]} />

      <H2 slug={S} id="build" />
      <p>Build on a machine with the GPU toolkit, not on a cluster&apos;s login node: <code>-march=native</code> should match the machine that will run cuSKY.</p>
      <CodeBlock caption="from the repository's root" code={`bash tools/prepare_sources.sh            # brisk/ = the pristine BRISK 1.6.5 + cuSKY's hooks
BUILD_TAG=v1 bash build.sh all           # bin/cusky-v1, bin/brisk-ref-v1, bin/test_backend
bin/test_backend unit                    # GPU backend unit tests against LAPACK (needs a GPU)`} />
      <ul>
        <li><code>tools/prepare_sources.sh</code> copies the unmodified BRISK release from <code>third_party/brisk-1.6.5/</code> to <code>brisk/</code> and applies cuSKY&apos;s hook scripts, exact-text edits that stop if the upstream text differs.</li>
        <li><code>build.sh</code> takes <code>ref</code>, <code>cusky</code>, <code>test</code> or <code>all</code>. It builds <code>bin/cusky</code> (BRISK with the GPU layer), <code>bin/brisk-ref</code> (BRISK unchanged, as a reference) and <code>bin/test_backend</code>; tagged copies keep the <code>BUILD_TAG</code>. Logs go to <code>build/logs/</code>.</li>
        <li>A new <code>BUILD_TAG</code> gives a clean build directory; rebuilds with the same tag are incremental.</li>
      </ul>
      <p>On FASRC&apos;s Cannon cluster, wrap the build in a job, for example <code>srun -p test -c 16 --mem=16G -t 00:30:00 bash build.sh all</code>.</p>

      <H2 slug={S} id="site" />
      <p><code>build.sh</code> reads three site settings from the environment:</p>
      <table>
        <thead><tr><th>Variable</th><th>Meaning</th><th>Default</th></tr></thead>
        <tbody>
          <tr><td><code>CUSKY_MODULES</code></td><td>environment modules to load; empty skips loading (gcc and nvcc already on <code>PATH</code>)</td><td><code>gcc/12.2.0-fasrc01 cuda/12.9.1-fasrc01</code></td></tr>
          <tr><td><code>OPENBLAS_LIB</code></td><td>the directory of <code>libopenblas.so.0</code></td><td><code>$HOME/cuadmm-env/lib</code></td></tr>
          <tr><td><code>CUSKY_GCC_CHECK=0</code></td><td>accepts a GCC other than 12.2.0</td><td>the check is on</td></tr>
        </tbody>
      </table>
      <p>The benchmark scripts also contain paths of the cluster they ran on; <a href={blob("bench/README.md")}>bench/README.md</a> lists them.</p>

      <H2 slug={S} id="test" />
      <p>
        <code>bin/test_backend unit</code> checks the GPU backend against LAPACK and should report 0 failures. To check a whole build the way a user gets it,
        <code> bench/validate_clone.sbatch</code> clones the repository, builds it, runs the unit tests and solves four PLATO instances, comparing each log with
        the benchmark campaign&apos;s. Its run on 2026-11-16 passed: identical logs on all four instances (<a href={blob("results/validate_clone/README.md")}>results/validate_clone/</a>).
      </p>

      <H2 slug={S} id="troubleshooting" />
      <table>
        <thead><tr><th>Symptom</th><th>Cause and fix</th></tr></thead>
        <tbody>
          <tr><td><code>gcc 12.2.0 not found</code></td><td>Another GCC is first on <code>PATH</code>. Load GCC 12.2, or set <code>CUSKY_GCC_CHECK=0</code> to accept yours.</td></tr>
          <tr><td><code>nvcc not found</code></td><td>The CUDA toolkit is not loaded. Load it, or put nvcc on <code>PATH</code> and set <code>CUSKY_MODULES=&quot;&quot;</code>.</td></tr>
          <tr><td><code>libopenblas.so.0 not found in …</code></td><td>Set <code>OPENBLAS_LIB</code> to the directory that holds it.</td></tr>
          <tr><td><code>libcusolver.so.11: cannot open shared object file</code> from <code>bin/test_backend</code></td><td>A build from before 2026-11-16 linked the test program without the CUDA library path. Rebuild with the current <code>build.sh</code>, or load the CUDA module before running it.</td></tr>
          <tr><td>Illegal instruction on another machine</td><td>The build uses <code>-march=native</code>: build on the kind of machine that runs cuSKY.</td></tr>
          <tr><td><code>Stale file handle</code> while cloning on a network file system</td><td>A concurrent <code>git gc</code> was packing the source repository. Wait for it to finish and clone again.</td></tr>
        </tbody>
      </table>
    </>
  );
}
