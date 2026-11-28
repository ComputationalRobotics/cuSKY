import type { Metadata } from "next";
import Link from "next/link";
import { PageHeader } from "@/components/ui";
import { DOCS, docHref } from "@/lib/docs";
import { REPO, blob } from "@/lib/site";
import { ArrowRight, DocIcon, GitHubIcon } from "@/components/Icons";

export const metadata: Metadata = { title: "Documentation" };

const REPO_DOCS = [
  ["README.md", "the project, requirements, building and running"],
  ["docs/CONFIGURATION.md", "every switch of the GPU layer"],
  ["docs/BENCHMARK_PLATO75.md", "the 75-instance benchmark's protocol"],
  ["results/plato75_refresh/README.md", "cuLoRADS results and sources for all 75 instances"],
  ["results/brisk75_paired/README.md", "CPU BRISK results and sources for the same 75 instances"],
  ["docs/RESULTS.md", "the development stages and the historical campaign"],
  ["docs/THIRD_PARTY.md", "third-party software and licenses"],
  ["third_party/brisk-1.6.5/OPTIONS.md", "BRISK's options"],
  ["third_party/brisk-1.6.5/SOLVER.md", "BRISK's methods and exit codes"],
];

export default function DocsIndex() {
  return (
    <>
      <PageHeader eyebrow="Documentation" title="Using cuSKY"
        lead="How to build cuSKY, run it, read its output and check its answers, and how the benchmarks were made. Commands and options are taken from the source and its tested scripts." />
      <div className="container-page grid gap-12 py-14 lg:grid-cols-[1.4fr_0.6fr]">
        <ol className="grid gap-4 sm:grid-cols-2">
          {DOCS.map((d, i) => (
            <li key={d.slug}>
              <Link href={docHref(d.slug)} className="card group flex h-full flex-col p-5 transition hover:shadow-lift">
                <span className="font-mono text-xs text-crimson">{String(i + 1).padStart(2, "0")}</span>
                <span className="mt-2 font-serif text-xl font-semibold text-ink">{d.title}</span>
                <span className="mt-2 flex-1 text-sm leading-relaxed text-ink-2">{d.summary}</span>
                <span className="mt-4 flex flex-wrap gap-x-3 gap-y-1 text-xs text-ink-3">{d.sections.slice(0, 4).map((s) => <span key={s.id}>{s.title}</span>)}</span>
                <span className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-crimson-ink">Read <ArrowRight size={14} className="transition group-hover:translate-x-0.5" /></span>
              </Link>
            </li>
          ))}
        </ol>
        <aside className="space-y-4">
          <div className="card p-5">
            <p className="flex items-center gap-2 font-semibold text-ink"><GitHubIcon size={16} /> In the repository</p>
            <p className="mt-1 text-xs text-ink-3">Private: links need access to {REPO.url.replace("https://", "")}.</p>
            <ul className="mt-4 space-y-2.5 text-sm">
              {REPO_DOCS.map(([f, d]) => (
                <li key={f}><a href={blob(f)} className="inline-flex items-start gap-2 text-ink-2 hover:text-ink"><DocIcon size={15} className="mt-0.5 shrink-0 text-ink-3" /><span><span className="font-mono text-[0.8rem] text-ink">{f}</span><br /><span className="text-xs text-ink-3">{d}</span></span></a></li>
              ))}
            </ul>
          </div>
        </aside>
      </div>
    </>
  );
}
