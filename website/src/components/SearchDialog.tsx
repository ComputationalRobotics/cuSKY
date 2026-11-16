"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { search, SEARCH_INDEX } from "@/lib/search-index";
import { ArrowRight, SearchIcon } from "./Icons";

export default function SearchDialog() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const results = useMemo(() => (q.trim() ? search(q) : SEARCH_INDEX.filter((e) => e.group === "Pages").slice(0, 8)), [q]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = (e.target as HTMLElement)?.closest("input, textarea, select, [contenteditable]");
      if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !typing)) { e.preventDefault(); setOpen(true); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => { if (open) { setQ(""); setSel(0); setTimeout(() => input.current?.focus(), 0); } }, [open]);
  useEffect(() => setSel(0), [q]);

  const go = (href: string) => { setOpen(false); router.push(href); };

  return (
    <>
      <button type="button" onClick={() => setOpen(true)} data-testid="search-open"
        className="hidden h-9 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-sm text-ink-3 transition hover:border-ink-3/50 hover:text-ink-2 md:inline-flex"
        aria-label="Search the site">
        <SearchIcon size={16} /> <span className="pr-6">Search</span> <span className="kbd">⌘K</span>
      </button>
      <button type="button" onClick={() => setOpen(true)} className="grid h-9 w-9 place-items-center rounded-lg text-ink-2 hover:bg-surface-2 md:hidden" aria-label="Search the site">
        <SearchIcon />
      </button>
      {open && (
        <div className="fixed inset-0 z-[60] flex items-start justify-center bg-navy/40 px-4 pt-[12vh] backdrop-blur-[2px]" onMouseDown={() => setOpen(false)}>
          <div role="dialog" aria-modal="true" aria-label="Search" className="card w-full max-w-xl overflow-hidden" onMouseDown={(e) => e.stopPropagation()}>
            <div className="flex items-center gap-3 border-b border-line px-4">
              <SearchIcon className="text-ink-3" />
              <input ref={input} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search pages and documentation"
                className="h-12 w-full bg-transparent text-[0.95rem] text-ink outline-none placeholder:text-ink-3" aria-label="Search query"
                data-testid="search-input" role="combobox" aria-expanded="true" aria-controls="search-results"
                aria-activedescendant={results[sel] ? `sr-${sel}` : undefined}
                onKeyDown={(e) => {
                  if (e.key === "Escape") setOpen(false);
                  else if (e.key === "ArrowDown") { e.preventDefault(); setSel((s) => Math.min(s + 1, results.length - 1)); }
                  else if (e.key === "ArrowUp") { e.preventDefault(); setSel((s) => Math.max(s - 1, 0)); }
                  else if (e.key === "Enter" && results[sel]) go(results[sel].href);
                }} />
              <button type="button" onClick={() => setOpen(false)} className="kbd" aria-label="Close search">Esc</button>
            </div>
            <ul id="search-results" role="listbox" className="max-h-[52vh] overflow-y-auto p-2">
              {results.length === 0 && <li className="px-3 py-6 text-center text-sm text-ink-3">No matches for “{q}”.</li>}
              {results.map((r, i) => (
                <li key={r.href + r.title} id={`sr-${i}`} role="option" aria-selected={i === sel}>
                  <button type="button" onMouseEnter={() => setSel(i)} onClick={() => go(r.href)} data-testid="search-result"
                    className={`flex w-full items-center justify-between gap-3 rounded-lg px-3 py-2.5 text-left ${i === sel ? "bg-surface-2" : ""}`}>
                    <span>
                      <span className="block text-sm font-medium text-ink">{r.title}</span>
                      <span className="block text-xs text-ink-3">{r.group}</span>
                    </span>
                    <ArrowRight size={16} className="text-ink-3" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
