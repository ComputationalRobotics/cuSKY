// Number formatting shared by the pages and charts.

export const SHIFT = 10;

export function sgm(ts: number[], shift = SHIFT): number | null {
  if (!ts.length) return null;
  let s = 0;
  for (const t of ts) s += Math.log(t + shift);
  return Math.exp(s / ts.length) - shift;
}

/** seconds with sensible precision: 0.42 s, 9.32 s, 272 s, 5,524 s */
export function secs(x: number | null | undefined, unit = true): string {
  if (x == null || !Number.isFinite(x)) return "—";
  const a = Math.abs(x);
  const s = a >= 1000 ? Math.round(x).toLocaleString("en-US") : a >= 100 ? x.toFixed(0) : a >= 10 ? x.toFixed(1) : a >= 1 ? x.toFixed(2) : x.toFixed(2);
  return unit ? `${s} s` : s;
}
/** a 3-significant-digit number with thousands separators */
export function sig(x: number | null | undefined, d = 3): string {
  if (x == null || !Number.isFinite(x)) return "—";
  if (Math.abs(x) >= 1000) return Math.round(x).toLocaleString("en-US");
  return Number(x.toPrecision(d)).toString();
}
export function ratio(x: number | null | undefined): string {
  if (x == null || !Number.isFinite(x)) return "—";
  return (x >= 100 ? Math.round(x).toLocaleString("en-US") : x >= 10 ? x.toFixed(1) : x.toFixed(2)) + "×";
}
/** scientific notation for errors: 3.1e-5 */
export function sci(x: number | null | undefined, d = 1): string {
  if (x == null) return "—";
  if (!Number.isFinite(x)) return String(x);
  if (x === 0) return "0";
  const [m, e] = x.toExponential(d).split("e");
  return `${m}e${Number(e)}`;
}
export function mib(x: number | null | undefined): string {
  if (x == null || !Number.isFinite(x)) return "—";
  return x >= 1024 ? `${(x / 1024).toFixed(x >= 10240 ? 0 : 1)} GiB` : `${Math.round(x)} MiB`;
}
export function hours(x: number): string {
  return `${x.toFixed(1)} h`;
}
export function pct(x: number): string {
  return `${Math.round(x * 100)}%`;
}
export function int(x: number | null | undefined): string {
  return x == null ? "—" : x.toLocaleString("en-US");
}

/** one decimal with thousands separators: 4,133.8 */
export function tenth(x: number): string {
  return x.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}
