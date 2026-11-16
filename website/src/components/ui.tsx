import type { ReactNode } from "react";
import Link from "next/link";
import { AlertIcon, ArrowRight, InfoIcon, LockIcon } from "./Icons";

export function PageHeader({ eyebrow, title, lead, children }: { eyebrow: string; title: ReactNode; lead?: ReactNode; children?: ReactNode }) {
  return (
    <div className="border-b border-line bg-surface/60">
      <div className="container-page py-14 sm:py-20">
        <p className="eyebrow">{eyebrow}</p>
        <h1 className="mt-4 max-w-4xl font-serif text-[2.35rem] font-semibold leading-[1.08] sm:text-[3.1rem]">{title}</h1>
        {lead && <div className="mt-5 max-w-3xl text-[1.08rem] leading-relaxed text-ink-2">{lead}</div>}
        {children}
      </div>
    </div>
  );
}

export function SectionTitle({ id, eyebrow, title, lead }: { id?: string; eyebrow?: string; title: ReactNode; lead?: ReactNode }) {
  return (
    <div className="max-w-3xl">
      {eyebrow && <p className="eyebrow">{eyebrow}</p>}
      <h2 id={id} className="mt-3 scroll-mt-28 font-serif text-[1.85rem] font-semibold leading-tight sm:text-[2.15rem]">{title}</h2>
      {lead && <div className="mt-3 text-[1.02rem] leading-relaxed text-ink-2">{lead}</div>}
    </div>
  );
}

export function Callout({ kind = "info", title, children }: { kind?: "info" | "warn" | "private"; title?: string; children: ReactNode }) {
  const Icon = kind === "warn" ? AlertIcon : kind === "private" ? LockIcon : InfoIcon;
  const tone = kind === "warn" ? "border-warn/40 bg-warn/[0.06]" : kind === "private" ? "border-ink-3/30 bg-surface-2/70" : "border-crimson/25 bg-crimson/[0.04]";
  return (
    <div className={`not-prose flex gap-3 rounded-xl border px-4 py-3.5 text-[0.95rem] leading-relaxed text-ink-2 ${tone}`} role="note">
      <Icon className={`mt-0.5 shrink-0 ${kind === "warn" ? "text-warn" : kind === "private" ? "text-ink-2" : "text-crimson"}`} />
      <div>{title && <p className="mb-0.5 font-semibold text-ink">{title}</p>}{children}</div>
    </div>
  );
}

export function Stat({ value, label, note, accent = false }: { value: ReactNode; label: ReactNode; note?: ReactNode; accent?: boolean }) {
  return (
    <div className="card p-5">
      <p className={`pnum font-sans text-[2rem] font-semibold leading-none tracking-tight ${accent ? "text-crimson" : "text-ink"}`}>{value}</p>
      <p className="mt-2.5 text-sm font-medium text-ink">{label}</p>
      {note && <p className="mt-1 text-xs leading-relaxed text-ink-3">{note}</p>}
    </div>
  );
}

export function MoreLink({ href, children }: { href: string; children: ReactNode }) {
  const ext = href.startsWith("http");
  const cls = "group inline-flex items-center gap-1.5 text-sm font-medium text-crimson-ink";
  const inner = (<>{children}<ArrowRight size={15} className="transition group-hover:translate-x-0.5" /></>);
  return ext ? <a href={href} className={cls}>{inner}</a> : <Link href={href} className={cls}>{inner}</Link>;
}

export function Swatch({ series }: { series: "cusky" | "culorads" | "brisk" }) {
  const c = series === "cusky" ? "bg-s-cusky" : series === "culorads" ? "bg-s-culorads" : "bg-s-brisk";
  return <span className={`inline-block h-2.5 w-2.5 shrink-0 rounded-[3px] ${c}`} aria-hidden />;
}
