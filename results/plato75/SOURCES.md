# Third-party sources of the 75-instance comparison

The comparison used the following third-party material, archived on 2026-11-14 in `results/plato75/source/` on the cluster. It is not redistributed in this repository because its license is not stated or does not cover redistribution.

[source_sha256.txt](source_sha256.txt) lists the SHA-256 of every archived file. To check a fresh download against it, place the files at the same relative paths under `results/plato75/source/` and run `sha256sum -c source_sha256.txt` in `results/plato75/`. Pages that have changed since the archive will not match; the archived versions are the ones the analysis used.

| archived file(s) | source | used by |
|---|---|---|
| `sparse_sdp_2026-11-14.html`, `.txt` | https://plato.asu.edu/ftp/sparse_sdp.html (page dated 9 Nov 2026; the `.txt` is its text dump) | scoring rules (`bench/plato75/plato_rules_check.py`, `test_scoring.py`), PLATO's cuLoRADS times (`plato_page_compare.py`), the manifest |
| `dimacs_node3_2026-11-14.html` | https://plato.asu.edu/dimacs/node3.html | the definition of the DIMACS errors (`tools/dimacs_check.py`) |
| `ftp_sdp_listing_2026-11-14.html`, `ftp_sdp_README_2026-11-14.txt` | https://plato.asu.edu/ftp/sdp/ (the README URL returned 404) | the instance list (`make_manifest.py`) |
| `sparse_logs_listing_2026-11-14.html`, `plato_logs/` | https://plato.asu.edu/ftp/sparse_logs/ (per solver: BRISK, COPT, COPTPUB, CULORADS, MOSEK and the listings) | instance identity: our objectives against PLATO's (`make_manifest.py`) |
| `generators/` | PLATO's MATLAB scripts for prob_2_4_0 and prob_2_4_1 (`prob_2_4_0.m`, `prob_2_4_1.m`, `genHardSDP.m`, `rungenHard.m`, `writesdpa.m`, from the PLATO and Wolkowicz SDP software pages) | regenerating the two instances (`results/plato75/generated/README.md`) |
| `culorads_meta/` | the cuLoRADS 1.1.0 release metadata from https://github.com/COPT-Public/cuLoRADS (README, NOTICE, OWNERSHIP, third-party notices, the archive's `.sha256`) | provenance of the cuLoRADS binary (`docs/BENCHMARK_PLATO75.md`, section 3) |

The benchmark inputs themselves are not redistributed either. `manifest.csv` and `manifest.json` give, for each of the 75 instances:

* the source URL;
* the SHA-256 of the downloaded archive and of the canonical input file;
* the conversion applied.
