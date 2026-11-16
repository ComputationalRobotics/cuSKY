import type { Metadata } from "next";
import { notFound } from "next/navigation";
import DocsShell from "@/components/DocsShell";
import { DOCS } from "@/lib/docs";
import Introduction from "@/content/docs/introduction";
import Installation from "@/content/docs/installation";
import Usage from "@/content/docs/usage";
import Configuration from "@/content/docs/configuration";
import Accuracy from "@/content/docs/accuracy";
import Reproducibility from "@/content/docs/reproducibility";

const PAGES: Record<string, () => JSX.Element> = {
  introduction: Introduction, installation: Installation, usage: Usage, configuration: Configuration, accuracy: Accuracy, reproducibility: Reproducibility,
};

export const dynamicParams = false;
export function generateStaticParams() {
  return DOCS.map((d) => ({ slug: d.slug }));
}
export function generateMetadata({ params }: { params: { slug: string } }): Metadata {
  const d = DOCS.find((x) => x.slug === params.slug);
  return { title: d ? `${d.title} · Docs` : "Docs", description: d?.summary };
}

export default function DocPage({ params }: { params: { slug: string } }) {
  const Content = PAGES[params.slug];
  if (!Content) notFound();
  return <DocsShell slug={params.slug}><Content /></DocsShell>;
}
