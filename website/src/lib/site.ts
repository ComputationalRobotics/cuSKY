// Facts used across the site, in one place. Sources: the repository's README.md, NOTICE and CITATION.cff, and the
// group website (computationalrobotics.seas.harvard.edu, read 2026-11-16) for the authors' listed positions and links.

// The repository was created as yukuan-wei/cuSKY and transferred to ComputationalRobotics/cuSKY (GitHub's notice on the
// push of 2026-11-16: "This repository moved. Please use the new location"); the old URL redirects.
export const REPO = {
  url: "https://github.com/ComputationalRobotics/cuSKY",
  ssh: "git@github.com:ComputationalRobotics/cuSKY.git",
  https: "https://github.com/ComputationalRobotics/cuSKY.git",
  visibility: "private" as const,
  // the commit verified on GitHub on 2026-11-16 (git ls-remote = local HEAD; a fresh clone matched its tree)
  verifiedCommit: "d557558484f7328d0e597584f62f5d5466aa3159",
  verifiedOn: "2026-11-16",
};

// (2026-11-23: the group's name is not shown on the site; the affiliation is the school and the university, and the
// group's website is linked as "research group website")
export const GROUP = {
  affiliation: "Harvard University",
  linkLabel: "Research group website",
  school: "Harvard John A. Paulson School of Engineering and Applied Sciences",
  url: "https://computationalrobotics.seas.harvard.edu/",
  seas: "https://seas.harvard.edu/",
  address: "150 Western Ave, Allston, MA 02134", // the group website's footer
  logo: { src: "/brand/computational-robotics-logo.jpg", width: 2286, height: 299, alt: "Computational Robotics logo" },
};

export type Author = { name: string; position?: string; link?: { href: string; label: string } };
// The order is fixed: Yukuan Wei, Shucheng Kang, Haoran Sun, Heng Yang. Positions and links appear only where the group
// website lists them.
export const AUTHORS: Author[] = [
  { name: "Yukuan Wei", position: "PhD student, Applied Mathematics", link: { href: "https://scholar.google.com/citations?user=7dWZUEUAAAAJ&hl=en", label: "Google Scholar" } },
  { name: "Shucheng Kang", position: "PhD student, Electrical and Computer Engineering", link: { href: "https://shuchengkang.github.io/", label: "Website" } },
  { name: "Haoran Sun" },
  { name: "Heng Yang", position: "Assistant Professor", link: { href: "https://hankyang.seas.harvard.edu/", label: "Website" } },
];
export const AUTHOR_LINE = AUTHORS.map((a) => a.name).join(", ");

export const PROJECT = {
  name: "cuSKY",
  subtitle: "GPU-Accelerated Interior-Point Optimization for Semidefinite Programming",
  summary:
    "cuSKY runs the primal–dual interior-point method of BRISK 1.6.5 with its heaviest linear algebra on an NVIDIA GPU: the Schur complement's assembly and Cholesky factorization, the large dense block operations and the step-length computation. BRISK's presolve, iterations, stopping rules and postsolve are unchanged, and every GPU path can hand its work back to the CPU.",
  status: "Research software. No release and no publication yet.",
  license: "Apache License 2.0",
};

export const BRISK = {
  name: "BRISK",
  version: "1.6.5",
  author: "Milan Korda",
  affiliation: "LAAS-CNRS, Toulouse",
  repo: "https://github.com/MilanKorda/brisk",
  website: "https://homepages.laas.fr/mkorda/brisk/",
  title: "BRISK: an interior-point solver for conic programming",
};

export const CULORADS = { name: "cuLoRADS", version: "1.1.0", repo: "https://github.com/COPT-Public/cuLoRADS" };
export const PLATO = { name: "Mittelmann's sparse-SDP benchmark (PLATO)", url: "https://plato.asu.edu/ftp/sparse_sdp.html", node3: "https://plato.asu.edu/dimacs/node3.html" };

export const blob = (path: string) => `${REPO.url}/blob/main/${path}`;
export const tree = (path: string) => `${REPO.url}/tree/main/${path}`;

export const NAV = [
  { href: "/features/", label: "Features" },
  { href: "/benchmarks/", label: "Benchmarks" },
  { href: "/docs/", label: "Docs" },
  { href: "/download/", label: "Get started" },
  { href: "/research/", label: "Research" },
  { href: "/about/", label: "About" },
];
export const NAV_MORE = [
  { href: "/faq/", label: "FAQ" },
  { href: "/changelog/", label: "Changelog" },
];
