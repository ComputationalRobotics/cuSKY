"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { NAV, NAV_MORE, REPO } from "@/lib/site";
import { Wordmark } from "./Wordmark";
import ThemeToggle from "./ThemeToggle";
import SearchDialog from "./SearchDialog";
import { CloseIcon, GitHubIcon, MenuIcon } from "./Icons";

export default function SiteHeader() {
  const path = usePathname() || "/";
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));

  return (
    <header className="sticky top-0 z-50 border-b border-line/80 bg-bg/85 backdrop-blur supports-[backdrop-filter]:bg-bg/70">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <div className="container-page flex h-16 items-center gap-4">
        <Link href="/" className="shrink-0 rounded-md" aria-label="cuSKY home">
          <Wordmark />
        </Link>
        <nav aria-label="Main" className="ml-4 hidden items-center gap-0.5 lg:flex">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={`rounded-md px-3 py-2 text-[0.92rem] transition ${active(n.href) ? "font-medium text-ink" : "text-ink-2 hover:text-ink"}`}>
              {n.label}
              <span className={`mx-auto mt-0.5 block h-[2px] rounded-full bg-crimson transition-all ${active(n.href) ? "w-4" : "w-0"}`} />
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-1.5">
          <SearchDialog />
          <ThemeToggle />
          <a href={REPO.url} className="grid h-9 w-9 place-items-center rounded-lg text-ink-2 transition hover:bg-surface-2 hover:text-ink"
            aria-label="cuSKY on GitHub (private repository)" title="cuSKY on GitHub (private repository)" data-testid="nav-github">
            <GitHubIcon />
          </a>
          <button type="button" className="grid h-9 w-9 place-items-center rounded-lg text-ink-2 hover:bg-surface-2 lg:hidden"
            aria-expanded={open} aria-controls="mobile-nav" aria-label={open ? "Close the menu" : "Open the menu"} onClick={() => setOpen((o) => !o)}
            data-testid="menu-toggle">
            {open ? <CloseIcon /> : <MenuIcon />}
          </button>
        </div>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label="Mobile" className="border-t border-line bg-bg lg:hidden" data-testid="mobile-nav">
          <ul className="container-page grid gap-0.5 py-3">
            {[...NAV, ...NAV_MORE].map((n) => (
              <li key={n.href}>
                <Link href={n.href} aria-current={active(n.href) ? "page" : undefined}
                  className={`block rounded-lg px-3 py-2.5 text-[0.98rem] ${active(n.href) ? "bg-surface-2 font-medium text-ink" : "text-ink-2"}`}>
                  {n.label}
                </Link>
              </li>
            ))}
            <li>
              <a href={REPO.url} className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-ink-2"><GitHubIcon size={16} /> GitHub (private)</a>
            </li>
          </ul>
        </nav>
      )}
    </header>
  );
}
