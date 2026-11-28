// Real logs of cuSKY runs (website/content/examples/, H200, benchmark build), read when the
// site is built.
import fs from "node:fs";
import path from "node:path";

const DIR = path.join(process.cwd(), "content/examples");
export function exampleLog(name: string): string {
  return fs.readFileSync(path.join(DIR, `${name}.log`), "utf8").replace(/\s+$/, "");
}
/** the lines from the first match of `from` up to and including the first later match of `to` */
export function excerpt(log: string, from: RegExp, to: RegExp): string {
  const L = log.split("\n");
  const a = L.findIndex((l) => from.test(l));
  const b = L.findIndex((l, i) => i >= a && to.test(l));
  return L.slice(Math.max(a, 0), b >= 0 ? b + 1 : undefined).join("\n");
}
export const EXAMPLE_JOB = { job: "64497424", node: "an NVIDIA H200 node with an AMD EPYC 9374F CPU", binary: "cuSKY 4dbce0a1", date: "2026-11-28" };
