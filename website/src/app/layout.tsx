import type { Metadata, Viewport } from "next";
import "@fontsource-variable/inter";
import "@fontsource-variable/source-serif-4";
import "@fontsource-variable/source-serif-4/wght-italic.css";
import "@fontsource-variable/jetbrains-mono";
import "katex/dist/katex.min.css";
import "./globals.css";
import SiteHeader from "@/components/SiteHeader";
import SiteFooter from "@/components/SiteFooter";
import { THEME_INIT } from "@/components/ThemeToggle";
import { PROJECT } from "@/lib/site";

export const metadata: Metadata = {
  title: { default: `${PROJECT.name}: ${PROJECT.subtitle}`, template: `%s · ${PROJECT.name}` },
  description: PROJECT.summary,
  robots: { index: false, follow: false }, // a local preview: not for indexing
  icons: { icon: "/favicon.svg" },
};
export const viewport: Viewport = {
  themeColor: [{ media: "(prefers-color-scheme: light)", color: "#faf8f5" }, { media: "(prefers-color-scheme: dark)", color: "#0b111b" }],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className="min-h-screen">
        <SiteHeader />
        <main id="main">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
