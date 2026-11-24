// The Harvard Computational Robotics Group's logo, as published on the group website (logo.png there; a JPEG,
// 2286 x 299). It is shown unaltered, at its own proportions, on a white plate (the image has a white background), and
// links to the group website.
import { GROUP } from "@/lib/site";

export default function GroupLogo({ height = 28, className = "" }: { height?: number; className?: string }) {
  const width = Math.round((height * GROUP.logo.width) / GROUP.logo.height);
  return (
    <a href={GROUP.url} className={`inline-block rounded-md bg-white px-3 py-2 ring-1 ring-line transition hover:ring-ink-3/50 ${className}`}
      aria-label="Computational Robotics logo (opens the research group website)" data-testid="group-logo">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={GROUP.logo.src} alt={GROUP.logo.alt} width={width} height={height} style={{ width, height }} className="block max-w-none" />
    </a>
  );
}
