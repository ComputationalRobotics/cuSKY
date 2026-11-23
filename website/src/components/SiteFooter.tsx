import Link from "next/link";
import { AUTHOR_LINE, BRISK, GROUP, NAV, NAV_MORE, PROJECT, REPO, blob } from "@/lib/site";
import GroupLogo from "./GroupLogo";
import { Wordmark } from "./Wordmark";
import { GitHubIcon } from "./Icons";

export default function SiteFooter() {
  return (
    <footer className="border-t border-line bg-surface">
      <div className="container-page grid gap-10 py-14 md:grid-cols-[1.4fr_1fr_1fr]">
        <div className="space-y-5">
          <Wordmark />
          <p className="max-w-md text-sm leading-relaxed text-ink-2">{PROJECT.subtitle}. {AUTHOR_LINE}.</p>
          <div className="max-w-full overflow-hidden"><GroupLogo height={26} /></div>
          <p className="text-sm text-ink-3">
            {GROUP.name}
            <br />
            {GROUP.school}
            <br />
            {GROUP.address}
          </p>
        </div>
        <div>
          <h2 className="eyebrow mb-4">Project</h2>
          <ul className="space-y-2 text-sm">
            {[...NAV, ...NAV_MORE].map((n) => (
              <li key={n.href}><Link className="text-ink-2 hover:text-ink" href={n.href}>{n.label}</Link></li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="eyebrow mb-4">Links</h2>
          <ul className="space-y-2 text-sm">
            <li>
              <a className="inline-flex items-start gap-1.5 text-ink-2 hover:text-ink" href={REPO.url} data-testid="footer-github">
                <GitHubIcon size={14} className="mt-[3px] shrink-0" />
                <span>ComputationalRobotics/<wbr />cuSKY <span className="text-ink-3">(private)</span></span>
              </a>
            </li>
            <li><a className="text-ink-2 hover:text-ink" href={GROUP.url}>Harvard Computational Robotics Group</a></li>
            <li><a className="text-ink-2 hover:text-ink" href={GROUP.seas}>Harvard SEAS</a></li>
            <li><a className="text-ink-2 hover:text-ink" href={BRISK.repo}>BRISK by {BRISK.author}</a></li>
            <li><a className="text-ink-2 hover:text-ink" href={blob("LICENSE")}>License: {PROJECT.license}</a></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-line">
        <div className="container-page flex flex-col gap-2 py-5 text-xs text-ink-3 sm:flex-row sm:items-center sm:justify-between">
          <p>© 2026 {AUTHOR_LINE}. cuSKY is built on BRISK {BRISK.version} by {BRISK.author} (Apache License 2.0).</p>
          <p className="inline-flex items-center gap-2">
            <span className="h-1.5 w-1.5 rounded-full bg-warn" aria-hidden /> Local preview: not published.
          </p>
        </div>
      </div>
    </footer>
  );
}
