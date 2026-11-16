import Link from "next/link";
import type { ReactNode } from "react";
import { DOCS, docHref } from "@/lib/docs";
import { REPO } from "@/lib/site";
import { ArrowRight, GitHubIcon } from "./Icons";

export default function DocsShell({ slug, children }: { slug: string; children: ReactNode }) {
  const i = DOCS.findIndex((d) => d.slug === slug);
  const page = DOCS[i], prev = DOCS[i - 1], next = DOCS[i + 1];
  return (
    <div className="container-page grid gap-10 py-12 lg:grid-cols-[14rem_minmax(0,1fr)] xl:grid-cols-[14rem_minmax(0,1fr)_13rem]">
      <nav aria-label="Documentation" className="lg:sticky lg:top-24 lg:h-[calc(100vh-7rem)] lg:overflow-y-auto">
        <p className="eyebrow mb-3">Documentation</p>
        <ul className="space-y-0.5 text-sm">
          <li><Link href="/docs/" className="block rounded-md px-2.5 py-1.5 text-ink-2 hover:bg-surface-2 hover:text-ink">Overview</Link></li>
          {DOCS.map((d) => (
            <li key={d.slug}>
              <Link href={docHref(d.slug)} aria-current={d.slug === slug ? "page" : undefined}
                className={`block rounded-md px-2.5 py-1.5 ${d.slug === slug ? "bg-surface-2 font-medium text-ink" : "text-ink-2 hover:bg-surface-2 hover:text-ink"}`}>
                {d.title}
              </Link>
            </li>
          ))}
        </ul>
        <a href={REPO.url} className="mt-6 inline-flex items-center gap-2 px-2.5 text-xs text-ink-3 hover:text-ink"><GitHubIcon size={14} /> Source on GitHub (private)</a>
      </nav>

      <article className="min-w-0">
        <p className="eyebrow">Documentation</p>
        <h1 className="mt-3 font-serif text-[2.4rem] font-semibold leading-tight">{page.title}</h1>
        <p className="mt-3 max-w-prose text-[1.05rem] text-ink-2">{page.summary}</p>
        <div className="doc mt-10">{children}</div>
        <div className="mt-16 grid gap-4 border-t border-line pt-8 sm:grid-cols-2">
          {prev ? (
            <Link href={docHref(prev.slug)} className="card group p-4 hover:shadow-lift"><span className="text-xs text-ink-3">Previous</span><span className="mt-1 block font-medium text-ink">{prev.title}</span></Link>
          ) : <span />}
          {next && (
            <Link href={docHref(next.slug)} className="card group p-4 text-right hover:shadow-lift"><span className="text-xs text-ink-3">Next</span><span className="mt-1 flex items-center justify-end gap-1.5 font-medium text-ink">{next.title} <ArrowRight size={15} /></span></Link>
          )}
        </div>
      </article>

      <aside aria-label="On this page" className="hidden xl:block">
        <div className="sticky top-24">
          <p className="eyebrow mb-3">On this page</p>
          <ul className="space-y-1.5 border-l border-line text-sm">
            {page.sections.map((s) => (
              <li key={s.id}><a href={`#${s.id}`} className="-ml-px block border-l border-transparent pl-3 text-ink-3 hover:border-crimson hover:text-ink">{s.title}</a></li>
            ))}
          </ul>
        </div>
      </aside>
    </div>
  );
}

/** A doc section heading whose id and title come from the docs registry. */
export function H2({ slug, id }: { slug: string; id: string }) {
  const s = DOCS.find((d) => d.slug === slug)!.sections.find((x) => x.id === id);
  if (!s) throw new Error(`docs: no section ${slug}#${id} in the registry`);
  return <h2 id={id}><a href={`#${id}`} className="anchor">{s.title}</a></h2>;
}
