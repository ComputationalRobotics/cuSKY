# The cuSKY website (local preview)

The research website of cuSKY. It is a static Next.js site, built from the repository's validated benchmark results.

The static export is written to `out/`. The local preview server binds to 127.0.0.1.

## Current benchmark results

<!-- cusky-default-times -->

| cuSKY settings | Default SDP tolerance | End-to-end SGM₁₀ | At target |
|---|---:|---:|---:|
| Previous direct IPM | 1e-4 | **6.21 s** | 75/75 |
| Release direct IPM | 1e-4 | **6.18 s** | 75/75 |

<!-- /cusky-default-times -->

Both builds are measured using end-to-end shifted geometric means with a 10-second shift across all 75 PLATO instances on an NVIDIA H200 and 12 AMD EPYC 9374F cores. The checker verified the returned solutions against the original inputs. [Measurements and configurations](../results/plato75_release/README.md)

## Pages

| path | content |
|---|---|
| `/` | overview, results at a glance, the two benchmark campaigns, what runs on the GPU, quick start, citation |
| `/features/` | scope, the architecture diagram, GPU components and dispatch, FP64, fallback, presolve and postsolve, formats and feature matrix |
| `/benchmarks/` | the interactive dashboard, methodology, more results, data downloads |
| `/docs/` | introduction, installation, usage, configuration reference, numerical accuracy, reproducibility |
| `/download/` | release status, install, quick start, example inputs, real example logs, checksums |
| `/research/` | the problem, the algorithm, motivation, results, limitations, publications, citation, acknowledgments |
| `/about/` | authors in order, affiliation, status, license, contact, acknowledgments |
| `/faq/`, `/changelog/` | questions and answers; the project's history |

## The dashboard

The dashboard compares solvers for two separate experiments:

* **75 instances:** cuSKY against cuLoRADS 1.1.0. Choose an accuracy (PLATO-style, 1e-4, 1e-6 or 1e-8) and a time measure.
* **75 instances:** cuSKY against CPU BRISK 1.6.5 at 1e-4, 1e-6 and 1e-8. Each run uses 12 pinned AMD EPYC 9374F cores, with an NVIDIA H200 for cuSKY.

You can search instances and filter them by family and status. Every chart and the table follow the same selection:

* SGM₁₀ and totals;
* outcomes;
* per-instance runtimes;
* speed-ups;
* the performance profile;
* accuracy against runtime;
* GPU memory;
* families.

Sort the table by any column. The CSV and JSON buttons export the current selection.

## Data

The pages use `data/plato75.json`, `data/brisk75.json` and `data/structured75.json`. `npm run data` (`scripts/export-data.mjs`) writes them from:

* `results/plato75_release/analysis/plato75_analysis.json`;
* `results/plato75_release/analysis/plato75_runs.csv`;
* `results/plato75_release/analysis/plato_page_compare.csv`;
* `results/plato75_release/err6_in_cone/`;
* `results/plato75_release/checks/{S4,S6,S8D}/` (verification outputs);
* `results/brisk75_paired/{summary,runs}.json` for CPU BRISK and `results/plato75_release/runs_parsed.json` for cuSKY. The BRISK view joins the runs by input and tolerance and uses the independent check on each saved solution;
* `results/plato75_refresh/structured/` for the previous structured comparison. The release comparison comes from `results/plato75_release/{comparison.json,release-comparison.csv}`.

The export stops if its numbers disagree with the analysis:

* The cells of views B_sum to D_sum are derived from the runs by the protocol's rule. The same derivation must reproduce the analysis's B–D cells (450 cells) and its sum-view summaries.
* Each BRISK comparison cell, total and shifted geometric mean must match the independently checked run records.

`npm run verify:data` (`scripts/verify-data.mjs`) recomputes the shown statistics independently from the sources for every instance and accuracy.

The downloads in `public/data/` are written by the same export and listed with their SHA-256 sums.

The example logs in `content/examples/` were produced by job 64533612 on an NVIDIA H200 with 12 AMD EPYC 9374F cores. The job output records the executable SHA-256.

## Install, build, run

Node.js 20 is needed. On FASRC it is in a conda environment:

```sh
/n/sw/Miniforge3-24.11.3-0/bin/mamba create -p ~/cusky-web-env -c conda-forge nodejs=20   # once
export PATH=$HOME/cusky-web-env/bin:$PATH
cd website
npm ci                  # the exact dependency versions of package-lock.json
npm run data            # regenerate data/ from the results (optional: data/ is committed)
npm run build           # static site in out/; checks the types
npm run serve           # http://localhost:3000, bound to 127.0.0.1
npm run dev             # or the development server, also on 127.0.0.1:3000
```

Run builds on a compute node, not on a login node, for example `srun -p test -c 8 --mem=16G -t 00:30:00 npm run build`.

## Opening the preview from your computer

From the `website/` directory where you ran `npm run build`, submit `sbatch serve.sbatch`. It serves that checkout's `out/` on the compute node's loopback interface for two days. The file `preview-<job>.out` in the submission directory records the served directory and the node, shown below as `<node>`. On your own computer, run:

```sh
ssh -t -L 3000:localhost:3000 yukuanwei@login.rc.fas.harvard.edu ssh -N -L 3000:localhost:3000 <node>
```

Then open http://localhost:3000.

The first hop asks for your password and verification code; the second uses the cluster's own login to the node, which is allowed while your job runs there. Stop the server with `scancel <job>`.

To preview the current H200 results on your computer, copy the built site from the cluster and start a local server:

```sh
rsync -ac yukuanwei@login.rc.fas.harvard.edu:/n/home00/yukuanwei/cuSKY-release/website/out/ ./cusky-site-release/ &&
  (cd ./cusky-site-release && python3 -m http.server 3002 --bind 127.0.0.1)
```

Open <http://127.0.0.1:3002/> after the server starts. The homepage compares both solvers’ default scores. The benchmark dashboard compares the previous and release direct solvers at three tolerances.

## Tests

`npm run test:e2e` (`scripts/e2e.mjs`) checks the built site in headless Chromium, through Playwright:

* screenshots of every page, light and dark, at 1440, 834 and 390 px (`test-results/screens/`);
* JavaScript errors and failed requests;
* horizontal overflow;
* internal links and anchors;
* every control: navigation, search, theme toggle, mobile menu, tabs, tooltips, copy buttons, the dashboard's selectors, filters, sorting and exports;
* the dashboard's numbers against the data files;
* the GitHub links;
* the logo;
* the author order.

The latest run writes its results to `test-results/report.md`. The first run needs `npx playwright install chromium`.

## Assets and third-party code

| asset | source | terms |
|---|---|---|
| `public/brand/computational-robotics-logo.jpg` | the group's logo, from computationalrobotics.seas.harvard.edu (`logo.png` there, a JPEG; SHA-256 de990fbd…5a15f2a) | shown unaltered on a white plate, linked to the group website. Confirm its use with the group before any publication |
| fonts | Inter, Source Serif 4 and JetBrains Mono (`@fontsource-variable`, SIL Open Font License) | served from the site itself: no requests to font services |
| libraries | Next.js, React, Recharts, KaTeX, Tailwind CSS (MIT); Playwright for tests (Apache-2.0) | `package.json` |
| palette | the chart colors | validated for color-vision deficiencies and contrast in both themes (`src/app/globals.css`) |

The cuSKY mark is original: a lower-triangular cell grid, the stored half of a Schur complement.
