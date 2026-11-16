# Third-party components and licensing

This document records the licensing check made before the repository was uploaded (2026-11-16). For each component it lists what the component is used for, its license, and whether this repository includes it.

## Included in this repository

| component | role | license | where |
|---|---|---|---|
| BRISK 1.6.5, Milan Korda (LAAS-CNRS), https://github.com/MilanKorda/brisk, tag 1.6.5 | the interior-point solver cuSKY is built on | Apache-2.0 (`third_party/brisk-1.6.5/LICENSE`; SPDX headers in its sources) | `third_party/brisk-1.6.5/`, unmodified, with its examples, tests and interfaces |
| AMD ordering, T. A. Davis, P. R. Amestoy, I. S. Duff | fill-reducing ordering inside BRISK | BSD 3-clause, as chosen by BRISK (`amd/LICENSE_AMD.txt`) | inside BRISK |
| SDPLIB and other example problems shipped with BRISK | BRISK's examples and tests | distributed by BRISK in its release | inside BRISK (`examples/`, `tests/`) |

**What Apache-2.0 requires, and how this repository meets it** (sections 4(a)–(d)):

* **(a) A copy of the license.** Both `LICENSE` and BRISK's own are included.
* **(b) Notices in modified files.** No modified BRISK file is distributed. The modifications are made at build time by cuSKY's hook scripts and are listed in `NOTICE`.
* **(c) Retained notices.** BRISK's copyright, license and attribution notices are kept unchanged in `third_party/brisk-1.6.5/`.
* **(d) NOTICE file.** BRISK 1.6.5 has none. cuSKY's `NOTICE` credits BRISK and AMD.

cuSKY's own code (`gpu/`, `tools/`, `bench/`, `docs/`, `build.sh`) is released under Apache-2.0 too (`LICENSE`, `NOTICE`), so the whole project is under one license.

## Required but not included

| component | role | license | how to obtain |
|---|---|---|---|
| NVIDIA CUDA Toolkit 12.9 (cuBLAS, cuSOLVER, runtime; nvcc) | GPU libraries and compiler | NVIDIA CUDA Toolkit EULA | NVIDIA, or a cluster module (`cuda/12.9.1-fasrc01` on FASRC) |
| OpenBLAS 0.3.34 | host BLAS and LAPACK | BSD 3-clause | a package manager, conda, or a source build |
| GCC 12.2 | C compiler | GPL-3.0 with the GCC Runtime Library Exception | a cluster module (`gcc/12.2.0-fasrc01`) |

## Used only by the benchmark tools, not included

| component | role | license | how to obtain |
|---|---|---|---|
| cuLoRADS 1.1.0, COPT-Public | the comparison solver | Apache-2.0 binary distribution; bundled Julia, CUDA and other runtime components keep their own licenses (its THIRD_PARTY_NOTICES.md) | https://github.com/COPT-Public/cuLoRADS, release v1.1.0, `cuLoRADS-1.1.0-linux-x86_64.tar.zst`, SHA-256 `6f055f8866d2c985db4d042862ca1e2f39bc23c5fa6adcf4012470bc6bf7496c` |
| Ubuntu 22.04 Docker Official Image | the container cuLoRADS runs in (it needs glibc ≥ 2.34) | Ubuntu's component licenses | `docker://ubuntu@sha256:45e9ddc6895604674618a409ca9f73d301da8fdb75fe330e8e9a27b3b219e4ad` (`bench/plato75/culorads/pull_sif.sbatch`) |
| Singularity/Apptainer | container runtime | BSD 3-clause | the cluster's installation |
| Python 3.11, NumPy, SciPy, h5py, Matplotlib (versions in `bench/plato75/requirements-bench.txt`) | checker, analysis, plots | PSF; BSD 3-clause; BSD 3-clause; BSD 3-clause; Matplotlib license (PSF-based) | `pip install -r bench/plato75/requirements-bench.txt` |
| MATLAB R2015b | regenerating prob_2_4_0 and prob_2_4_1 with PLATO's scripts | commercial | an institutional license |

## Data and third-party material, not included

| material | license | what the repository has instead |
|---|---|---|
| The 75 PLATO sparse-SDP instances (plato.asu.edu/ftp/sdp/, DIMACS SeDuMi files) | not stated; they belong to their authors and collections | source URLs, archive and file SHA-256 sums, and the conversion used (`results/plato75/manifest.csv`) |
| PLATO's page, solver logs and generator scripts | not stated (© H. D. Mittelmann and the scripts' authors) | URLs and SHA-256 sums (`results/plato75/SOURCES.md`, `source_sha256.txt`). The page-dependent test skips when the page is absent |
| Solution files (X, Z, y) and Schur-complement dumps | ours, but up to 100 MB each | the independent checks' results (`results/plato75/checks_final/`); the files themselves are kept on the cluster |

## Branding

No Harvard or Harvard Computational Robotics Group logo is included. The group is named in text, with a link to https://computationalrobotics.seas.harvard.edu. A logo can be added once an authorized asset is available.
