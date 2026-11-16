import CopyButton from "./CopyButton";

/** A code block with a caption and a copy button. `copy` overrides what is copied (e.g. without comments). */
export default function CodeBlock({ code, caption, copy, lang = "sh", wrap = false, maxHeight }: {
  code: string; caption?: string; copy?: string; lang?: string; wrap?: boolean; maxHeight?: number;
}) {
  return (
    <figure className="not-prose overflow-hidden rounded-xl border border-line bg-surface-2/70" data-lang={lang}>
      <figcaption className="flex items-center justify-between gap-3 border-b border-line px-4 py-2">
        <span className="truncate font-mono text-[0.75rem] text-ink-3">{caption ?? lang}</span>
        <CopyButton text={copy ?? code} />
      </figcaption>
      <pre className={`overflow-x-auto px-4 py-3.5 text-[0.82rem] leading-relaxed text-ink ${wrap ? "whitespace-pre-wrap break-words" : ""}`}
        style={maxHeight ? { maxHeight, overflowY: "auto" } : undefined} tabIndex={0}>
        <code>{code}</code>
      </pre>
    </figure>
  );
}
