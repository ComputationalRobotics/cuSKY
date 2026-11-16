"use client";
import { useId, useRef, useState, type ReactNode } from "react";

/** Accessible tabs (WAI-ARIA tabs pattern: arrow keys move between tabs). */
export default function Tabs({ tabs, label }: { tabs: { id: string; label: string; content: ReactNode }[]; label: string }) {
  const [cur, setCur] = useState(0);
  const uid = useId();
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const move = (i: number) => { const n = (i + tabs.length) % tabs.length; setCur(n); refs.current[n]?.focus(); };
  return (
    <div>
      <div role="tablist" aria-label={label} className="flex flex-wrap gap-1 rounded-lg border border-line bg-surface-2/60 p-1">
        {tabs.map((t, i) => (
          <button key={t.id} ref={(el) => { refs.current[i] = el; }} role="tab" type="button" id={`${uid}-t-${t.id}`}
            aria-selected={cur === i} aria-controls={`${uid}-p-${t.id}`} tabIndex={cur === i ? 0 : -1} data-testid={`tab-${t.id}`}
            onClick={() => setCur(i)}
            onKeyDown={(e) => { if (e.key === "ArrowRight") move(i + 1); else if (e.key === "ArrowLeft") move(i - 1); }}
            className={`rounded-md px-3 py-1.5 text-sm transition ${cur === i ? "bg-surface font-medium text-ink shadow-card" : "text-ink-2 hover:text-ink"}`}>
            {t.label}
          </button>
        ))}
      </div>
      {tabs.map((t, i) => (
        <div key={t.id} role="tabpanel" id={`${uid}-p-${t.id}`} aria-labelledby={`${uid}-t-${t.id}`} hidden={cur !== i} className="mt-4">
          {t.content}
        </div>
      ))}
    </div>
  );
}
