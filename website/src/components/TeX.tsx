import katex from "katex";

/** KaTeX, rendered when the page is built (no client-side math code). */
export default function TeX({ tex, display = false, className = "" }: { tex: string; display?: boolean; className?: string }) {
  const html = katex.renderToString(tex, { displayMode: display, throwOnError: true, strict: "warn", output: "htmlAndMathml" });
  return display ? <div className={className} dangerouslySetInnerHTML={{ __html: html }} />
    : <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;
}
