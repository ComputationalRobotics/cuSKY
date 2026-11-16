import type { Config } from "tailwindcss";

// Colors are CSS variables (src/app/globals.css) holding RGB triplets, so that the light and dark themes switch in one
// place and opacity modifiers work (bg-ink/5).
const v = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  darkMode: ["class", '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        bg: v("bg"), surface: v("surface"), "surface-2": v("surface-2"), line: v("line"),
        ink: v("ink"), "ink-2": v("ink-2"), "ink-3": v("ink-3"),
        crimson: v("crimson"), "crimson-ink": v("crimson-ink"), navy: v("navy"),
        "s-cusky": v("s-cusky"), "s-culorads": v("s-culorads"), "s-brisk": v("s-brisk"),
        ok: v("ok"), warn: v("warn"), bad: v("bad"),
      },
      fontFamily: {
        sans: ['"Inter Variable"', "ui-sans-serif", "system-ui", "sans-serif"],
        serif: ['"Source Serif 4 Variable"', "ui-serif", "Georgia", "serif"],
        mono: ['"JetBrains Mono Variable"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
      maxWidth: { page: "76rem", prose: "44rem" },
      boxShadow: {
        card: "0 1px 0 rgb(var(--line) / 0.6), 0 1px 3px rgb(var(--shadow) / 0.06), 0 8px 24px -12px rgb(var(--shadow) / 0.12)",
        lift: "0 1px 0 rgb(var(--line) / 0.6), 0 12px 32px -12px rgb(var(--shadow) / 0.22)",
      },
      keyframes: { rise: { from: { opacity: "0", transform: "translateY(6px)" }, to: { opacity: "1", transform: "none" } } },
      animation: { rise: "rise 480ms cubic-bezier(.2,.7,.2,1) both" },
    },
  },
  plugins: [],
};
export default config;
