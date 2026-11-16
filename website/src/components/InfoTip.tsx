"use client";
import { useId, useState, type ReactNode } from "react";
import { InfoIcon } from "./Icons";

/** A small (i) button that shows an explanation on hover, keyboard focus or tap. */
export default function InfoTip({ children, label = "More information" }: { children: ReactNode; label?: string }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <span className="relative inline-flex align-middle" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" aria-label={label} aria-describedby={open ? id : undefined} aria-expanded={open}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onClick={() => setOpen((o) => !o)}
        onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
        className="grid h-6 w-6 place-items-center rounded-full text-ink-3 hover:text-ink" data-testid="infotip">
        <InfoIcon size={15} />
      </button>
      {open && (
        <span role="tooltip" id={id}
          className="absolute bottom-[calc(100%+6px)] left-1/2 z-40 w-72 -translate-x-1/2 rounded-lg border border-line bg-surface p-3 text-left text-xs font-normal normal-case leading-relaxed tracking-normal text-ink-2 shadow-lift">
          {children}
        </span>
      )}
    </span>
  );
}
