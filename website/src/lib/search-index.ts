import { DOCS, docHref } from "./docs";

export type SearchEntry = { title: string; href: string; group: string; text: string };

const PAGES: SearchEntry[] = [
  { title: "Home", href: "/", group: "Pages", text: "cuSKY overview GPU semidefinite programming results authors" },
  { title: "Features and architecture", href: "/features/", group: "Pages", text: "GPU Schur assembly factorization dense block algebra sparse-Z dispatch fallback architecture diagram presolve postsolve formats" },
  { title: "Algorithmic scope", href: "/features/#scope", group: "Features", text: "direct IPM not matrix-free MFIPM PCG preconditioners hybrid future" },
  { title: "Architecture diagram", href: "/features/#architecture", group: "Features", text: "pipeline CPU GPU data movement Newton direction iteration" },
  { title: "Benchmark dashboard", href: "/benchmarks/", group: "Pages", text: "SGM cuLoRADS BRISK 75 instances 73 instances charts table export CSV JSON" },
  { title: "Benchmark methodology", href: "/benchmarks/#methodology", group: "Benchmarks", text: "shifted geometric mean shift penalty 10800 timeout DIMACS tolerance accuracy-qualified hardware" },
  { title: "Downloads: CSV and JSON", href: "/benchmarks/#downloads", group: "Benchmarks", text: "export data csv json sha256" },
  { title: "Get started", href: "/download/", group: "Pages", text: "download clone build quick start example output release" },
  { title: "Example output", href: "/download/#example", group: "Get started", text: "theta3 control1 log expected output" },
  { title: "Research and citation", href: "/research/", group: "Pages", text: "SDP formulation direct IPM motivation GPU publications BibTeX cite BRISK" },
  { title: "Cite cuSKY", href: "/research/#cite", group: "Research", text: "BibTeX citation software CITATION.cff" },
  { title: "About and team", href: "/about/", group: "Pages", text: "authors Yukuan Wei Shucheng Kang Haoran Sun Heng Yang Harvard Computational Robotics Group acknowledgments" },
  { title: "FAQ", href: "/faq/", group: "Pages", text: "questions private repository release GPU memory deterministic normalization" },
  { title: "Changelog", href: "/changelog/", group: "Pages", text: "history stages campaigns repository" },
  { title: "Documentation", href: "/docs/", group: "Pages", text: "documentation index" },
];

export const SEARCH_INDEX: SearchEntry[] = [
  ...PAGES,
  ...DOCS.flatMap((d) => [
    { title: d.title, href: docHref(d.slug), group: "Docs", text: d.summary },
    ...d.sections.map((s) => ({ title: s.title, href: docHref(d.slug, s.id), group: `Docs · ${d.title}`, text: s.keywords ?? "" })),
  ]),
];

export function search(q: string, max = 12): SearchEntry[] {
  const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
  if (!terms.length) return [];
  const scored = SEARCH_INDEX.map((e) => {
    const t = e.title.toLowerCase(), x = `${e.text} ${e.group}`.toLowerCase();
    let s = 0;
    for (const term of terms) {
      if (t.startsWith(term)) s += 6; else if (t.includes(term)) s += 4; else if (x.includes(term)) s += 1.5; else return { e, s: -1 };
    }
    return { e, s };
  }).filter((r) => r.s > 0);
  scored.sort((a, b) => b.s - a.s);
  return scored.slice(0, max).map((r) => r.e);
}
