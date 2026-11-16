// The cuSKY wordmark: an original mark (a lower triangle of cells, the stored half of a symmetric Schur complement,
// with its diagonal in crimson) and the name set in the serif.
export function Mark({ size = 26, className = "" }: { size?: number; className?: string }) {
  const cells: [number, number][] = [];
  for (let i = 0; i < 4; i++) for (let j = 0; j <= i; j++) cells.push([i, j]);
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden focusable={false} className={className}>
      <rect x="0.75" y="0.75" width="30.5" height="30.5" rx="7" className="fill-surface stroke-line" strokeWidth="1.5" />
      {cells.map(([i, j]) => (
        <rect key={`${i}-${j}`} x={6 + j * 5.25} y={6 + i * 5.25} width="4.25" height="4.25" rx="1.1"
          className={i === j ? "fill-crimson" : "fill-ink/70"} />
      ))}
    </svg>
  );
}

export function Wordmark({ size = 26, withText = true }: { size?: number; withText?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <Mark size={size} />
      {withText && (
        <span className="font-serif text-[1.32rem] font-semibold leading-none tracking-tight text-ink">
          <span className="text-crimson">cu</span>SKY
        </span>
      )}
    </span>
  );
}
