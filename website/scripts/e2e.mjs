#!/usr/bin/env node
// End-to-end checks of the built site in a headless Chromium (Playwright): screenshots of every page in both themes at
// three widths, console errors, horizontal overflow, internal links and anchors, and every interactive control.
// Run from website/ after `npm run build`: `npm run test:e2e` (starts the static server on 127.0.0.1:3100 itself).
// Writes test-results/report.md, test-results/report.json and test-results/screens/*.png.
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const WEB = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUTDIR = path.join(WEB, "test-results"); const SHOTS = path.join(OUTDIR, "screens");
fs.mkdirSync(SHOTS, { recursive: true });
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
const PORT = 3100, ORIGIN = `http://localhost:${PORT}`, BASE = ORIGIN + basePath;
const P75 = JSON.parse(fs.readFileSync(path.join(WEB, "data/plato75.json"), "utf8"));
const BRISK75 = JSON.parse(fs.readFileSync(path.join(WEB, "data/brisk75.json"), "utf8"));
const REPO = "https://github.com/ComputationalRobotics/cuSKY";
const SOURCE = REPO + "/tree/main";
const PAGES = ["/", "/features/", "/benchmarks/", "/docs/", "/docs/introduction/", "/docs/installation/", "/docs/usage/", "/docs/configuration/",
  "/docs/accuracy/", "/docs/reproducibility/", "/download/", "/research/", "/about/", "/faq/", "/changelog/"];
const VIEWPORTS = { desktop: { width: 1440, height: 900 }, tablet: { width: 834, height: 1112 }, mobile: { width: 390, height: 844 } };
const results = []; const check = (name, ok, detail = "") => { results.push({ name, ok: !!ok, detail }); console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? ` — ${detail}` : ""}`); };
const fmtSecs = (x) => { const a = Math.abs(x); return (a >= 1000 ? Math.round(x).toLocaleString("en-US") : a >= 100 ? x.toFixed(0) : a >= 10 ? x.toFixed(1) : x.toFixed(2)) + " s"; };

const server = spawn(process.execPath, [path.join(WEB, "scripts/serve-static.mjs"), "--port", String(PORT)], { stdio: "inherit" });
await new Promise((r) => setTimeout(r, 800));
const browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });

async function newPage(theme, vp, ctxOpts = {}) {
  const ctx = await browser.newContext({ viewport: VIEWPORTS[vp], deviceScaleFactor: 1, acceptDownloads: true, colorScheme: "light", ...ctxOpts });
  // the theme is set once per context (a later reload keeps what the page stored)
  if (theme) await ctx.addInitScript((t) => { try { if (!sessionStorage.getItem("e2e-theme-set")) { localStorage.setItem("cusky-theme", t); sessionStorage.setItem("e2e-theme-set", "1"); } } catch {} }, theme);
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("response", (r) => { if (r.url().startsWith(ORIGIN + "/") && r.status() >= 400 && !r.url().endsWith("/does-not-exist/")) errors.push(`HTTP ${r.status()} ${r.url()}`); });
  return { ctx, page, errors };
}
const slug = (p) => (p === "/" ? "home" : p.replace(/^\/|\/$/g, "").replace(/\//g, "_"));

try {
  // ---------------------------------------------------------------- 1. every page, two themes, three widths
  const internal = new Set(), external = new Set(), anchors = new Map();
  for (const theme of ["light", "dark"]) for (const vp of Object.keys(VIEWPORTS)) {
    const { ctx, page, errors } = await newPage(theme, vp);
    for (const p of PAGES) {
      await page.goto(BASE + p, { waitUntil: "networkidle" });
      await page.waitForTimeout(p === "/benchmarks/" ? 900 : 200);
      const dt = await page.evaluate(() => document.documentElement.getAttribute("data-theme"));
      if (dt !== theme) errors.push(`theme ${dt} != ${theme}`);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      check(`layout ${slug(p)} ${theme} ${vp}: no horizontal page scroll`, over <= 1, over > 1 ? `${over}px wider` : "");
      if (theme === "light" || vp !== "tablet") await page.screenshot({ path: path.join(SHOTS, `${slug(p)}_${theme}_${vp}.png`), fullPage: true });
      if (theme === "light" && vp === "desktop") {
        const links = await page.$$eval("a[href]", (as) => as.map((a) => a.getAttribute("href")));
        for (const h of links) {
          if (/^https?:/.test(h)) external.add(h);
          else if (h.startsWith("#")) internal.add(p + h);
          else if (h.startsWith(basePath + "/")) internal.add(h.slice(basePath.length));
          else errors.push("Link outside the site base path: " + h);
        }
        anchors.set(p, await page.$$eval("[id]", (els) => els.map((e) => e.id)));
        // (2026-11-23) the scope rules of the structured Direct-IPM update, on the rendered page (text, titles, alt and aria
        // labels, meta tags): no trajectory benchmark, no group-name text; Harvard and the logo kept
        const rendered = await page.evaluate(() => [document.title, document.body.innerText,
          ...[...document.querySelectorAll("[alt],[aria-label],[title]")].map((e) => [e.getAttribute("alt"), e.getAttribute("aria-label"), e.getAttribute("title")].join(" ")),
          ...[...document.querySelectorAll("meta")].map((m) => m.getAttribute("content") || "")].join("\n"));
        check(`scope ${slug(p)}: no trajectory benchmark (PushT, PushBox)`, !/push\s*-?\s*(t|box)\b/i.test(rendered));
        check(`branding ${slug(p)}: no "Computational Robotics Group" text`, !/Computational Robotics Group/i.test(rendered));
        // (2026-11-24) one accuracy measure, the DIMACS error: no other normalization named; the features page says what cuSKY is
        check(`errors ${slug(p)}: only the DIMACS error (no node3, official or sum normalization)`,
          !/node3|official (DIMACS|normali[sz]ation|errors?|views?)|sum[- ]normali[sz]|both normali[sz]ations|sum \(BRISK\)/i.test(rendered));
        if (p === "/features/") check("features: no scope section, no 'not yet' statement", !/\bscope\b|not yet|what it is not/i.test(rendered));
        if (p === "/" || p === "/about/") check(`branding ${slug(p)}: Harvard kept`, /Harvard/.test(rendered));
        const katexErr = await page.$$eval(".katex-error", (e) => e.length);
        if (katexErr) errors.push(`${katexErr} KaTeX errors`);
      }
    }
    check(`console ${theme} ${vp}: no JavaScript errors or failed requests`, errors.length === 0, errors.slice(0, 5).join(" | "));
    await ctx.close();
  }

  // ---------------------------------------------------------------- 2. links
  const { ctx: lctx, page: lp } = await newPage("light", "desktop");
  const badInternal = [];
  for (const h of internal) {
    const [p, frag] = h.split("#");
    const r = await lp.request.get(BASE + (p || "/"));
    if (r.status() !== 200) badInternal.push(`${h}: HTTP ${r.status()}`);
    else if (frag) {
      if (!anchors.has(p)) { await lp.goto(BASE + p, { waitUntil: "networkidle" }); anchors.set(p, await lp.$$eval("[id]", (els) => els.map((e) => e.id))); }
      if (!anchors.get(p).includes(frag)) badInternal.push(`${h}: no element #${frag}`);
    }
  }
  check(`internal links: ${internal.size} targets resolve (pages and anchors)`, badInternal.length === 0, badInternal.slice(0, 8).join(" | "));
  const gh = [...external].filter((u) => /github\.com\/(yukuan-wei|ComputationalRobotics)\//i.test(u)); // old links fail
  check(`GitHub links: ${gh.length} distinct, all to ${REPO}`, gh.length > 0 && gh.every((u) => u === REPO || u.startsWith(REPO + "/") || u === REPO + ".git"), gh.filter((u) => !u.startsWith(REPO)).join(" "));
  fs.writeFileSync(path.join(OUTDIR, "external-links.txt"), [...external].sort().join("\n") + "\n");
  const downloads = ["SHA256SUMS", ...fs.readFileSync(path.join(WEB, "public/data/SHA256SUMS"), "utf8").trim().split("\n").map(line => line.split("  ")[1])];
  for (const f of downloads) { const r = await lp.request.get(`${BASE}/data/${f}`); check(`download /data/${f}`, r.status() === 200 && (await r.body()).length > 100, `HTTP ${r.status()}`); }
  await lp.goto(BASE + "/");
  const glance = await lp.locator('[aria-label="Results at a glance"]').innerText();
  check("homepage shows both default scores in one comparison row",
    !glance.includes("Time to solve at the cuSKY default") && glance.includes("Shifted geometric mean, end to end") &&
    glance.includes(fmtSecs(P75.views.A.sgm.cusky)) && glance.includes(fmtSecs(P75.views.A.sgm.culorads)));
  const nf = await lp.request.get(`${BASE}/does-not-exist/`); check("unknown path gives the 404 page", nf.status() === 404 && (await nf.text()).includes("This page does not exist"));

  // ---------------------------------------------------------------- 3. header: navigation, theme, search, GitHub icon
  await lp.goto(BASE + "/", { waitUntil: "networkidle" });
  for (const [label, href] of [["Features", "/features/"], ["Benchmarks", "/benchmarks/"], ["Docs", "/docs/"], ["Get started", "/download/"], ["Research", "/research/"], ["About", "/about/"]]) {
    await lp.click(`nav[aria-label="Main"] >> text="${label}"`); await lp.waitForURL(BASE + href);
    check(`nav "${label}" → ${href}`, lp.url() === BASE + href);
  }
  check("nav GitHub icon → repository", (await lp.getAttribute('[data-testid="nav-github"]', "href")) === SOURCE);
  await lp.goto(BASE + "/", { waitUntil: "networkidle" });
  check("home GitHub button → repository", (await lp.getAttribute('[data-testid="hero-github"]', "href")) === SOURCE);
  check("footer GitHub link → repository", (await lp.getAttribute('[data-testid="footer-github"]', "href")) === SOURCE);
  check("group logo links to the group website", (await lp.getAttribute('[data-testid="group-logo"]', "href")) === "https://computationalrobotics.seas.harvard.edu/");
  const logoOk = await lp.$eval('[data-testid="group-logo"] img', (img) => img.complete && img.naturalWidth === 2286 && Math.abs(img.width / img.height - 2286 / 299) < 0.02);
  check("group logo loads at its own proportions", logoOk);
  check("authors in the required order", (await lp.textContent('[data-testid="author-line"]')).trim() === "Yukuan Wei · Shucheng Kang · Haoran Sun · Heng Yang");
  const t0 = await lp.evaluate(() => document.documentElement.getAttribute("data-theme"));
  await lp.click('[data-testid="theme-toggle"]');
  const t1 = await lp.evaluate(() => document.documentElement.getAttribute("data-theme"));
  await lp.reload({ waitUntil: "networkidle" });
  const t2 = await lp.evaluate(() => document.documentElement.getAttribute("data-theme"));
  check("theme toggle switches and persists across a reload", t0 === "light" && t1 === "dark" && t2 === "dark", `${t0} → ${t1} → ${t2}`);
  await lp.click('[data-testid="theme-toggle"]');
  await lp.keyboard.press("/");
  await lp.fill('[data-testid="search-input"]', "dimacs errors");
  const nres = await lp.$$eval('[data-testid="search-result"]', (r) => r.length);
  await lp.keyboard.press("Enter");
  await lp.waitForURL(/\/docs\/accuracy\//, { timeout: 8000 }).catch(() => {});
  check("search: '/' opens it, results appear, Enter navigates", nres > 0 && lp.url().includes("/docs/accuracy/"), `${nres} results → ${lp.url()}`);
  await lp.keyboard.press("Control+k");
  check("search: Ctrl+K opens it", await lp.isVisible('[data-testid="search-input"]'));
  await lp.keyboard.press("Escape");

  // ---------------------------------------------------------------- 4. copy buttons, tabs, tooltips, math
  const { ctx: cctx, page: cp } = await newPage("light", "desktop", { permissions: ["clipboard-read", "clipboard-write"] });
  await cp.goto(BASE + "/download/", { waitUntil: "networkidle" });
  const btn = cp.locator('[data-testid="copy-button"]').first();
  const expected = await btn.getAttribute("data-copy");
  await btn.click(); await cp.waitForTimeout(200);
  const clip = await cp.evaluate(() => navigator.clipboard.readText());
  check("copy button puts the command on the clipboard", clip === expected && clip.includes("git clone"), clip.slice(0, 60));
  await cp.click('[data-testid="tab-linux"]');
  check("tabs: the selected panel shows", await cp.isVisible("text=CUSKY_MODULES=\"\" OPENBLAS_LIB"));
  await cp.click('[data-testid="tab-theta3-bench"]');
  check("tabs: the example logs switch", (await cp.locator('[data-testid="tab-theta3-bench"]').getAttribute("aria-selected")) === "true" && (await cp.locator('[role="tabpanel"]:visible').allTextContents()).some(text => text.includes("cuSKY Direct-IPM")));
  check("source distribution names the direct solver", (await cp.textContent('[data-testid="release-status"]')).includes("Direct-IPM solver"));
  await cp.goto(BASE + "/research/", { waitUntil: "networkidle" });
  check("research: KaTeX formulas render", (await cp.$$eval(".katex", (e) => e.length)) >= 2 && (await cp.$$eval(".katex-error", (e) => e.length)) === 0);
  await cp.goto(BASE + "/docs/accuracy/", { waitUntil: "networkidle" });
  check("docs: the DIMACS formulas render", (await cp.$$eval(".katex-display", (e) => e.length)) >= 1 && (await cp.$$eval(".katex-error", (e) => e.length)) === 0);
  await cp.goto(BASE + "/research/", { waitUntil: "networkidle" });
  const bib = cp.locator('#cite ~ div [data-testid="copy-button"], [data-testid="copy-button"]').first();
  await bib.click(); await cp.waitForTimeout(150);
  check("research: the BibTeX copies", (await cp.evaluate(() => navigator.clipboard.readText())).startsWith("@software{cusky"));
  check("research: no invented publication", (await cp.textContent('[data-testid="no-publication"]')).includes("no cuSKY publication"));
  await cctx.close();

  // ---------------------------------------------------------------- 5. the dashboard
  const { ctx: dctx, page: dp, errors: derr } = await newPage("light", "desktop");
  await dp.goto(BASE + "/benchmarks/", { waitUntil: "networkidle" }); await dp.waitForTimeout(600);
  const txt = (sel) => dp.textContent(sel).then((s) => s.trim());
  const viewCheck = async (label, v) => {
    const w = P75.views[v];
    const a = await txt('[data-testid="sgm-a"]'), b = await txt('[data-testid="sgm-b"]');
    check(`dashboard ${label}: SGM₁₀ shown = data (${fmtSecs(w.sgm.cusky)} / ${fmtSecs(w.sgm.culorads)})`, a === fmtSecs(w.sgm.cusky) && b === fmtSecs(w.sgm.culorads), `${a} / ${b}`);
    if (w.solved.cusky != null) {
      const sa = await txt('[data-testid="solved-a"]'), sb = await txt('[data-testid="solved-b"]');
      check(`dashboard ${label}: solved shown = data (${w.solved.cusky} / ${w.solved.culorads})`, sa.startsWith(String(w.solved.cusky) + " ") && sb.startsWith(String(w.solved.culorads) + " "), `${sa} / ${sb}`);
    }
  };
  await viewCheck("view A", "A");
  check("dashboard: no normalization control", (await dp.$$('[data-testid="ctl-norm"]')).length === 0);
  check("dashboard: 8 charts render", (await dp.$$eval('[data-testid="chart-card"] svg.recharts-surface', (s) => s.length)) >= 8);
  check("dashboard: table lists 75 instances", (await dp.$$eval('[data-testid="bench-table"] tbody tr', (r) => r.length)) === 75);
  for (const [lab, v] of [["1e-4", "B"], ["1e-6", "C"], ["1e-8", "D"]]) { await dp.click(`[data-testid="ctl-accuracy"] [data-value="${v}"]`); await dp.waitForTimeout(250); await viewCheck(`view ${v} (${lab})`, v); }
  await dp.click('[data-testid="ctl-accuracy"] [data-value="A"]');
  await dp.click('[data-testid="ctl-time"] [data-value="reported"]'); await dp.waitForTimeout(250);
  const ra = await txt('[data-testid="sgm-a"]'), rb = await txt('[data-testid="sgm-b"]'), fb = await txt('[data-testid="faster-b"]');
  check("dashboard reported times: SGM₁₀ and cuLoRADS-faster count = data", ra === fmtSecs(P75.views.A.sgmReported.cusky) && rb === fmtSecs(P75.views.A.sgmReported.culorads) && fb.startsWith(String(P75.views.A.reported.culoradsFaster.length) + " "), `${ra} / ${rb}; ${fb}`);
  await dp.click('[data-testid="ctl-time"] [data-value="e2e"]');
  await dp.fill('[data-testid="ctl-search"]', "theta"); await dp.waitForTimeout(200);
  const nTheta = P75.instances.filter((i) => i.instance.toLowerCase().includes("theta")).length;
  check(`dashboard search "theta" → ${nTheta} rows`, (await dp.$$eval('[data-testid="bench-table"] tbody tr', (r) => r.length)) === nTheta);
  await dp.fill('[data-testid="ctl-search"]', "");
  const fam = "quantum chemistry"; await dp.selectOption('[data-testid="ctl-family"]', fam); await dp.waitForTimeout(200);
  check(`dashboard family filter "${fam}"`, (await dp.$$eval('[data-testid="bench-table"] tbody tr', (r) => r.length)) === P75.instances.filter((i) => i.family === fam).length);
  await dp.selectOption('[data-testid="ctl-family"]', "all");
  await dp.selectOption('[data-testid="ctl-status"]', "a"); await dp.waitForTimeout(200);
  const onlyA = P75.instances.filter((i) => ["", "a"].includes(i.cells.A.cusky.flag) && !["", "a"].includes(i.cells.A.culorads.flag)).length;
  check(`dashboard status filter "only cuSKY solved" → ${onlyA} rows`, (await dp.$$eval('[data-testid="bench-table"] tbody tr', (r) => r.length)) === onlyA);
  await dp.selectOption('[data-testid="ctl-status"]', "all");
  await dp.click('[data-testid="sort-speedup"]'); await dp.waitForTimeout(150);
  const sp = await dp.$$eval('[data-testid="bench-table"] tbody tr td:nth-of-type(6)', (c) => c.map((x) => parseFloat(x.textContent.replace(/[×,]/g, ""))).filter((x) => !isNaN(x)));
  check("dashboard sort by speed-up (descending)", sp.length > 10 && sp.every((x, i) => i === 0 || sp[i - 1] >= x), sp.slice(0, 4).join(", "));
  await dp.click('[data-testid="sort-instance"]'); await dp.waitForTimeout(150);
  const names = await dp.$$eval('[data-testid="bench-table"] tbody th', (c) => c.map((x) => x.textContent.toLowerCase()));
  check("dashboard sort by instance (ascending)", names.every((x, i) => i === 0 || names[i - 1] <= x));
  for (const key of ["a", "aerr", "amem"]) { await dp.click(`[data-testid="sort-${key}"]`); await dp.waitForTimeout(100); }
  check("dashboard sort by runtime, accuracy, memory: no errors", derr.length === 0, derr.join(" | "));
  const [dl1] = await Promise.all([dp.waitForEvent("download"), dp.click('[data-testid="export-csv"]')]);
  const csv = fs.readFileSync(await dl1.path(), "utf8").trim().split("\n");
  check("CSV export: metadata line, header and 75 rows", csv[0].startsWith("# {") && csv[1].startsWith("instance,family") && csv.length === 77, `${csv.length} lines, ${dl1.suggestedFilename()}`);
  const [dl2] = await Promise.all([dp.waitForEvent("download"), dp.click('[data-testid="export-json"]')]);
  const js = JSON.parse(fs.readFileSync(await dl2.path(), "utf8"));
  check("JSON export: metadata and 75 rows", js.meta?.instances === 75 && js.rows?.length === 75 && js.meta.source?.analysis?.sha256?.length === 64, dl2.suggestedFilename());
  await dp.click('[data-testid="ctl-experiment"] [data-value="brisk75"]'); await dp.waitForTimeout(400);
  const subtitle = await dp.locator("h1").locator("..").innerText();
  check("benchmark introduction names both hardware models without campaign dates",
    subtitle.includes("NVIDIA H200") && subtitle.includes("AMD EPYC 9374F") && !/20\d{2}-\d{2}/.test(subtitle));
  const ha = await txt('[data-testid="sgm-a"]'), hb = await txt('[data-testid="sgm-b"]');
  const h4 = BRISK75.settings["1e-4"].summary;
  check("dashboard BRISK 1e-4 agrees with validated SGM₁₀", ha === fmtSecs(h4.sgm.cusky) && hb === fmtSecs(h4.sgm.brisk), `${ha} / ${hb}`);
  check("dashboard BRISK independent accuracy counts match both solvers",
    (await txt('[data-testid="solved-a"]')).startsWith(String(h4.qualified.cusky) + " ") &&
    (await txt('[data-testid="solved-b"]')).startsWith(String(h4.qualified.brisk) + " "));
  check("dashboard BRISK table lists all 75 instances", (await dp.$$eval('[data-testid="bench-table"] tbody tr', (r) => r.length)) === 75);
  await dp.click('[data-testid="ctl-accuracy"] [data-value="1e-8"]'); await dp.waitForTimeout(250);
  check("dashboard BRISK explicit 1e-8 agrees", (await txt('[data-testid="sgm-a"]')) === fmtSecs(BRISK75.settings["1e-8"].summary.sgm.cusky));
  await dp.click('[data-testid="ctl-accuracy"] [data-value="1e-6"]'); await dp.waitForTimeout(250);
  const h6 = BRISK75.settings["1e-6"].summary;
  check("dashboard BRISK 1e-6 agrees with validated SGM₁₀", (await txt('[data-testid="sgm-a"]')) === fmtSecs(h6.sgm.cusky) && (await txt('[data-testid="sgm-b"]')) === fmtSecs(h6.sgm.brisk));
  await dp.click('[data-testid="ctl-experiment"] [data-value="plato75"]'); await dp.waitForTimeout(250);
  await dp.focus('[data-testid="infotip"]'); await dp.waitForTimeout(100);
  check("info tooltips open on keyboard focus", await dp.isVisible('[role="tooltip"]'));
  await dp.locator('[data-testid="ctl-accuracy"] [data-value="A"]').focus(); await dp.keyboard.press("ArrowRight"); await dp.waitForTimeout(150);
  check("selectors work with the arrow keys", (await dp.getAttribute('[data-testid="ctl-accuracy"] [aria-checked="true"]', "data-value")) === "B");
  check("dashboard: no JavaScript errors", derr.length === 0, derr.join(" | "));
  await dp.screenshot({ path: path.join(SHOTS, "benchmarks_interaction_light_desktop.png"), fullPage: false });
  await dctx.close();

  // ---------------------------------------------------------------- 6. the mobile menu
  const { ctx: mctx, page: mp } = await newPage("light", "mobile");
  await mp.goto(BASE + "/", { waitUntil: "networkidle" });
  check("mobile: the desktop nav is hidden", !(await mp.isVisible('nav[aria-label="Main"]')));
  await mp.click('[data-testid="menu-toggle"]');
  const vis = await mp.isVisible('[data-testid="mobile-nav"]');
  await mp.click('[data-testid="mobile-nav"] >> text="FAQ"'); await mp.waitForURL(BASE + "/faq/");
  await mp.waitForSelector('[data-testid="mobile-nav"]', { state: "detached", timeout: 5000 }).catch(() => {});
  check("mobile menu opens and navigates", vis && mp.url() === BASE + "/faq/" && !(await mp.isVisible('[data-testid="mobile-nav"]')));
  await mp.screenshot({ path: path.join(SHOTS, "mobile_menu_open.png") });
  await mctx.close(); await lctx.close();
} catch (e) {
  check("the test run itself", false, String(e && e.stack || e));
} finally {
  await browser.close(); server.kill();
}
const failed = results.filter((r) => !r.ok);
fs.writeFileSync(path.join(OUTDIR, "report.json"), JSON.stringify(results, null, 1));
fs.writeFileSync(path.join(OUTDIR, "report.md"), `# Website end-to-end checks\n\n${results.length} checks, ${failed.length} failed.\n\n` +
  results.map((r) => `- ${r.ok ? "PASS" : "**FAIL**"} ${r.name}${r.detail ? ` — ${r.detail}` : ""}`).join("\n") + "\n");
console.log(`\ne2e: ${results.length} checks, ${failed.length} failed; screenshots in test-results/screens/`);
process.exit(failed.length ? 1 : 0);
