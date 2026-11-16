"use client";
import { useState } from "react";
import { CheckIcon, CopyIcon } from "./Icons";

export async function copyText(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch { /* fall through to the textarea route */ }
  try {
    const ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  } catch { return false; }
}

export default function CopyButton({ text, label = "Copy", className = "" }: { text: string; label?: string; className?: string }) {
  const [state, setState] = useState<"idle" | "ok" | "fail">("idle");
  return (
    <button type="button" data-testid="copy-button" data-copy={text}
      onClick={async () => { const ok = await copyText(text); setState(ok ? "ok" : "fail"); setTimeout(() => setState("idle"), 1800); }}
      className={`inline-flex items-center gap-1.5 rounded-md border border-line bg-surface px-2 py-1 text-xs text-ink-2 transition hover:text-ink ${className}`}
      aria-label={state === "ok" ? "Copied" : `${label} to the clipboard`}>
      {state === "ok" ? <CheckIcon size={14} className="text-ok" /> : <CopyIcon size={14} />}
      <span aria-live="polite">{state === "ok" ? "Copied" : state === "fail" ? "Select and copy" : label}</span>
    </button>
  );
}
