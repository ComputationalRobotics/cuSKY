// Citations. cuSKY's entry is the README's (CITATION.cff in the repository); BRISK's follows BRISK's own CITATION.cff
// (title, author, version, URLs; it gives no year, so none is added).
export const BIBTEX_CUSKY = `@software{cusky,
  author = {Wei, Yukuan and Kang, Shucheng and Sun, Haoran and Yang, Heng},
  title  = {{cuSKY}: a {GPU}-accelerated semidefinite programming solver},
  url    = {https://github.com/yukuan-wei/cuSKY},
  year   = {2026},
  note   = {Built on BRISK 1.6.5 by Milan Korda}
}`;

export const BIBTEX_BRISK = `@software{brisk,
  author  = {Korda, Milan},
  title   = {{BRISK}: an interior-point solver for conic programming},
  version = {1.6.5},
  url     = {https://homepages.laas.fr/mkorda/brisk/},
  note    = {Source code: https://github.com/MilanKorda/brisk}
}`;

export const CFF_NOTE = "There is no cuSKY paper or release yet. Cite the software, and BRISK, on which it is built.";
