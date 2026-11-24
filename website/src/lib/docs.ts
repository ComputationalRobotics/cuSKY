// The documentation's structure: pages, their sections (anchor ids) and search keywords. The sidebar, the on-page
// table of contents, previous/next links and the site search all read this list.
export type DocSection = { id: string; title: string; keywords?: string };
export type DocPage = { slug: string; title: string; summary: string; sections: DocSection[] };

export const DOCS: DocPage[] = [
  {
    slug: "introduction", title: "Introduction", summary: "What cuSKY solves, semidefinite programming, and the algorithm in brief.",
    sections: [
      { id: "what", title: "What cuSKY is", keywords: "BRISK GPU interior point direct IPM scope" },
      { id: "sdp", title: "Semidefinite programming", keywords: "primal dual SDP formulation PSD cone LP block free variables" },
      { id: "uses", title: "Typical problems", keywords: "max-cut theta Lovasz relaxation moment SOS quantum chemistry structural design" },
      { id: "algorithm", title: "The algorithm in brief", keywords: "Schur complement HKM NT Mehrotra predictor corrector Newton" },
      { id: "scope", title: "Scope and status", keywords: "not matrix-free MFIPM future release publication" },
    ],
  },
  {
    slug: "installation", title: "Installation", summary: "Requirements, building from source, and troubleshooting.",
    sections: [
      { id: "requirements", title: "Requirements", keywords: "GPU A100 H200 compute capability CUDA 12.9 GCC 12.2 OpenBLAS Linux" },
      { id: "access", title: "Getting the source", keywords: "git clone private repository access SSH" },
      { id: "build", title: "Building", keywords: "prepare_sources build.sh BUILD_TAG nvcc make" },
      { id: "site", title: "Site settings", keywords: "CUSKY_MODULES OPENBLAS_LIB CUSKY_GCC_CHECK modules FASRC" },
      { id: "test", title: "Testing the build", keywords: "test_backend unit tests validate clone" },
      { id: "troubleshooting", title: "Troubleshooting", keywords: "libcusolver not found rpath gcc version nvcc login node" },
    ],
  },
  {
    slug: "usage", title: "Usage", summary: "The command line, input formats, options, GPU settings, output and statuses.",
    sections: [
      { id: "cli", title: "Command line", keywords: "bin/cusky run example theta3" },
      { id: "formats", title: "Input formats", keywords: "SDPA dat-s SeDuMi mat CBF MPS QPS" },
      { id: "options", title: "Solver options", keywords: "tol acc low high maxit timelimit threads verbose quiet x y z output files" },
      { id: "precision", title: "Precision", keywords: "mixed 0 FP64 FP32 single double prec dd qd" },
      { id: "gpu", title: "GPU execution settings", keywords: "CUSKY_GPU CUSKY_GPUASM CUSKY_DENSE CUSKY_ZSP CUSKY_GPU_SOFTM CUSKY_DEVICE environment variables" },
      { id: "fallback", title: "Fallback", keywords: "CPU fallback device memory error injection" },
      { id: "output", title: "Output", keywords: "log summary DIMACS errors device summary CUSKY_VERBOSE" },
      { id: "status", title: "Statuses and exit codes", keywords: "OPTIMAL reduced accuracy numerical difficulties time limit infeasible exit code" },
    ],
  },
  {
    slug: "configuration", title: "Configuration reference", summary: "Every environment variable of the GPU layer, with its default.",
    sections: [
      { id: "benchmark", title: "The benchmark configuration", keywords: "CAND_ENV campaign configuration" },
      { id: "stage2", title: "Schur complement on the GPU", keywords: "CUSKY_GPU_MINM CUSKY_GPU_SOFTM CUSKY_MV CUSKY_PIN CUSKY_DEVICE" },
      { id: "stage3", title: "GPU assembly", keywords: "CUSKY_GPUASM MINFLOPS NOHOST LARGEN routing limits" },
      { id: "stage4", title: "Dense block algebra", keywords: "CUSKY_DENSE MINN COLDFLOPS ZSP LZ pinned chunk" },
      { id: "structured", title: "Structured Newton path", keywords: "CUSKY_STRUCT CUSKY_SPGPU sparse Schur multifrontal structure detection chain interface border order ADJCAP" },
      { id: "host", title: "Host-side switches", keywords: "CUSKY_SORT CUSKY_MFTRY_GPU policy" },
      { id: "diagnostics", title: "Testing and diagnostics", keywords: "inject dump timing probe" },
    ],
  },
  {
    slug: "accuracy", title: "Numerical accuracy", summary: "The DIMACS errors, their normalizations, and what a small error shows.",
    sections: [
      { id: "dimacs", title: "The six DIMACS errors", keywords: "err1 err2 err3 err4 err5 err6 node3 definition" },
      { id: "normalization", title: "Two normalizations", keywords: "max sum 1-norm node3 BRISK cuLoRADS lenient" },
      { id: "feasibility", title: "Feasibility, gap and complementarity", keywords: "primal dual infeasibility objective gap complementarity" },
      { id: "checker", title: "The independent checker", keywords: "dimacs_check.py verify solution numpy scipy exact sums revision" },
      { id: "convention", title: "The dual slack convention", keywords: "reconstructed Z C - A*(y) native Z err3 free variables" },
      { id: "stability", title: "Numerical stability", keywords: "FP64 mixed precision large norm objective error certification" },
    ],
  },
  {
    slug: "reproducibility", title: "Reproducibility", summary: "Datasets, scripts, hardware, configurations, timing and scoring.",
    sections: [
      { id: "datasets", title: "Benchmark datasets", keywords: "PLATO 75 instances manifest SHA-256 prob_2_4 hamming" },
      { id: "scripts", title: "Reproduction scripts", keywords: "campaign.sbatch check_all analyze.py plots make_tables" },
      { id: "hardware", title: "Hardware", keywords: "H200 Xeon 8480CL 12 cores NUMA" },
      { id: "configs", title: "Solver configurations", keywords: "S8 S4 S6 L5 L4 L6 L8 phase2Tol" },
      { id: "timing", title: "Timing", keywords: "end-to-end wall time reported time container start" },
      { id: "scoring", title: "Scoring and SGM", keywords: "shifted geometric mean shift 10 penalty 10800 median run" },
      { id: "limitations", title: "Known limitations", keywords: "limitations memory one GPU model" },
    ],
  },
];

export const docHref = (slug: string, id?: string) => `/docs/${slug}/${id ? `#${id}` : ""}`;
