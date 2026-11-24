import type { Metadata } from "next";
import GroupLogo from "@/components/GroupLogo";
import { MoreLink, PageHeader, SectionTitle } from "@/components/ui";
import { ExternalIcon, GitHubIcon } from "@/components/Icons";
import { AUTHORS, BRISK, CULORADS, GROUP, PROJECT, REPO, blob } from "@/lib/site";

export const metadata: Metadata = { title: "About and team" };

const initials = (n: string) => n.split(" ").map((p) => p[0]).join("");

export default function About() {
  return (
    <>
      <PageHeader eyebrow="About" title="The cuSKY project"
        lead={<>cuSKY is a research project at the {GROUP.school}, {GROUP.affiliation}. It accelerates the interior-point method of BRISK, by {BRISK.author}, on NVIDIA GPUs.</>} />
      <div className="container-page space-y-20 py-14">
        <section aria-labelledby="team" className="space-y-8">
          <SectionTitle id="team" eyebrow="Team" title="Authors" lead="In the order of the project's citation." />
          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="authors">
            {AUTHORS.map((a, i) => (
              <li key={a.name} className="card flex flex-col p-5">
                <div className="flex items-center gap-3">
                  <span aria-hidden className="grid h-12 w-12 shrink-0 place-items-center rounded-full border border-line bg-surface-2 font-serif text-lg font-semibold text-crimson">{initials(a.name)}</span>
                  <span className="font-mono text-xs text-ink-3">{String(i + 1).padStart(2, "0")}</span>
                </div>
                <p className="mt-4 font-serif text-xl font-semibold text-ink" data-testid="author-name">{a.name}</p>
                {a.position && <p className="mt-1 text-sm text-ink-2">{a.position}</p>}
                {a.link && <a href={a.link.href} className="mt-auto inline-flex items-center gap-1.5 pt-4 text-sm font-medium text-crimson-ink hover:underline">{a.link.label} <ExternalIcon size={14} /></a>}
              </li>
            ))}
          </ol>
          <p className="text-xs text-ink-3">Positions and links as listed on the group&apos;s website (read on 2026-11-16).</p>
        </section>

        <section aria-labelledby="affiliation" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="affiliation" eyebrow="Affiliation" title="Harvard SEAS" />
          <div className="space-y-5 text-[1.02rem] leading-relaxed text-ink-2">
            <div className="max-w-full overflow-hidden"><GroupLogo height={40} /></div>
            <p>{GROUP.school}<br />{GROUP.affiliation}<br />{GROUP.address}</p>
            <MoreLink href={GROUP.url}>The research group&apos;s website</MoreLink>
          </div>
        </section>

        <section aria-labelledby="project" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="project" eyebrow="Project" title="Status, license and contact" />
          <dl className="grid gap-x-8 gap-y-5 text-[0.98rem] sm:grid-cols-[10rem_1fr]">
            <dt className="font-semibold text-ink">Status</dt><dd className="text-ink-2">{PROJECT.status}</dd>
            <dt className="font-semibold text-ink">Repository</dt><dd className="text-ink-2"><a className="link inline-flex items-center gap-1.5" href={REPO.url}><GitHubIcon size={14} /> ComputationalRobotics/cuSKY</a>, private; access by invitation of its owner.</dd>
            <dt className="font-semibold text-ink">License</dt><dd className="text-ink-2">{PROJECT.license} (<a className="link" href={blob("LICENSE")}>LICENSE</a>, <a className="link" href={blob("NOTICE")}>NOTICE</a>). BRISK is Apache-2.0; its AMD ordering is BSD 3-clause.</dd>
            <dt className="font-semibold text-ink">Contact</dt><dd className="text-ink-2">Through the <a className="link" href={GROUP.url}>{GROUP.linkLabel.toLowerCase()}</a>; collaborators with access can use the repository&apos;s issue tracker.</dd>
          </dl>
        </section>

        <section aria-labelledby="acknowledgments" className="grid gap-10 lg:grid-cols-[0.8fr_1.2fr]">
          <SectionTitle id="acknowledgments" eyebrow="Acknowledgments" title="With thanks" />
          <ul className="space-y-3 text-[0.98rem] leading-relaxed text-ink-2">
            <li><strong className="text-ink">BRISK.</strong> cuSKY is built on <a className="link" href={BRISK.repo}>BRISK {BRISK.version}</a> by {BRISK.author} ({BRISK.affiliation}); please cite BRISK too when you use cuSKY. BRISK includes the AMD ordering of T. A. Davis, P. R. Amestoy and I. S. Duff.</li>
            <li><strong className="text-ink">Benchmark.</strong> The benchmark is H. D. Mittelmann&apos;s PLATO sparse-SDP page.</li>
            <li><strong className="text-ink">Comparison solver.</strong> <a className="link" href={CULORADS.repo}>{CULORADS.name}</a> is by COPT-Public.</li>
            <li><strong className="text-ink">Software.</strong> NVIDIA CUDA (cuBLAS, cuSOLVER), OpenBLAS and GCC; the tools use Python, NumPy, SciPy, h5py and Matplotlib. <a className="link" href={blob("docs/THIRD_PARTY.md")}>THIRD_PARTY.md</a> lists every component and its license.</li>
            <li><strong className="text-ink">Compute.</strong> The computations ran on the FASRC Cannon cluster, supported by the FAS Division of Science Research Computing Group at Harvard University.</li>
          </ul>
        </section>
      </div>
    </>
  );
}
