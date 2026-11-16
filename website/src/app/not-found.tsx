import Link from "next/link";

export default function NotFound() {
  return (
    <div className="container-page py-28 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-4 font-serif text-4xl font-semibold">This page does not exist</h1>
      <p className="mt-4 text-ink-2">It may have moved. The search (⌘K) finds every page and documentation section.</p>
      <div className="mt-8 flex justify-center gap-3"><Link href="/" className="btn-primary">Home</Link><Link href="/docs/" className="btn-ghost">Documentation</Link></div>
    </div>
  );
}
