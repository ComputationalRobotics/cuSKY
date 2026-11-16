"use client";
import { useEffect, useState } from "react";
import { MoonIcon, SunIcon } from "./Icons";

const KEY = "cusky-theme";
function effective(): "light" | "dark" {
  const t = document.documentElement.getAttribute("data-theme");
  if (t === "light" || t === "dark") return t;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function ThemeToggle() {
  const [theme, setTheme] = useState<"light" | "dark" | null>(null);
  useEffect(() => {
    setTheme(effective());
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const on = () => setTheme(effective());
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      onClick={() => {
        document.documentElement.setAttribute("data-theme", next);
        try { localStorage.setItem(KEY, next); } catch { /* storage unavailable: the choice lasts for this page */ }
        setTheme(next);
        window.dispatchEvent(new CustomEvent("cusky-theme", { detail: next }));
      }}
      className="grid h-9 w-9 place-items-center rounded-lg text-ink-2 transition hover:bg-surface-2 hover:text-ink"
      aria-label={theme ? `Switch to the ${next} theme` : "Switch theme"}
      title={theme ? `Switch to the ${next} theme` : "Switch theme"}
      data-testid="theme-toggle"
    >
      {theme === "dark" ? <SunIcon /> : <MoonIcon />}
    </button>
  );
}

// runs before the first paint (layout.tsx), so a stored choice never flashes the other theme
export const THEME_INIT = `(function(){try{var t=localStorage.getItem('${KEY}');if(t==='light'||t==='dark')document.documentElement.setAttribute('data-theme',t);}catch(e){}})();`;
