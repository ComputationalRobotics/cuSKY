#!/usr/bin/env node
// Serves the built site (out/, from `npm run build`) on 127.0.0.1 only: a local preview, never a public server.
// usage: npm run serve [-- --port 3000]
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const OUT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../out");
const i = process.argv.indexOf("--port");
const PORT = Number(i > 0 ? process.argv[i + 1] : process.env.PORT || 3000);
const HOST = "127.0.0.1";
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml",
  ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".txt": "text/plain; charset=utf-8",
  ".pdf": "application/pdf", ".zip": "application/zip", ".csv": "text/csv; charset=utf-8", ".ico": "image/x-icon", "": "text/plain; charset=utf-8" };

if (!fs.existsSync(OUT)) { console.error("serve-static: out/ not found; run `npm run build` first"); process.exit(1); }
http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (basePath && p !== basePath && !p.startsWith(basePath + "/")) { res.writeHead(404); return res.end(); }
  p = p.slice(basePath.length);
  let f = path.join(OUT, p);
  if (!f.startsWith(OUT)) { res.writeHead(403); return res.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) { f = path.join(OUT, "404.html"); res.statusCode = 404; }
  res.setHeader("Content-Type", TYPES[path.extname(f)] ?? "application/octet-stream");
  if (path.basename(f) === "SHA256SUMS") res.setHeader("Content-Type", "text/plain; charset=utf-8");
  fs.createReadStream(f).pipe(res);
}).listen(PORT, HOST, () => console.log(`cuSKY website (local preview): http://localhost:${PORT}${basePath}/ (bound to ${HOST})`));
