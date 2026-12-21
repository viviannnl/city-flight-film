// node audit_values.mjs <page.html> [--from=0 --to=20.3 --fps=60 --mink=4 --every=1 --big=64]
// Pre-render test. Walks the film with the same sub-samples the final render will use (same times, same sub-pixel offsets),
// stops each one before the bloom, and counts pixels that are NaN, infinite, clearly negative or brighter than --big.
// Any such pixel can become a one-frame flash. Prints where they are; exits 1 if any are found. --every=N checks every Nth frame.
import { chromium } from "playwright"; import http from "http"; import fs from "fs"; import path from "path";
const [page, ...rest] = process.argv.slice(2), dir = path.dirname(path.resolve(page));
const opt = (k, d) => { const a = rest.find((x) => x.startsWith(`--${k}=`)); return a ? +a.split("=")[1] : d; };
const FPS = opt("fps", 60), FROM = opt("from", 0), TO = opt("to", 10), STEP = opt("step", 2), MINK = opt("mink", 4), EVERY = opt("every", 1), BIG = opt("big", 64), MAXK = 32;
const R2 = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const JIT = MINK > 4 ? Array.from({ length: 64 }, (_, i) => [R2(i + 1, 2) - .5, R2(i + 1, 3) - .5]) : [[-.375, -.125], [.125, -.375], [.375, .125], [-.125, .375]];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json" };
const srv = http.createServer((q, r) => { const f = path.join(dir, decodeURIComponent(q.url.split("?")[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { "content-type": TYPES[path.extname(f)] || "application/octet-stream" }); r.end(d); }); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const b = await chromium.launch({ args: ["--use-angle=metal"] }), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
let failed = false; p.on("pageerror", (e) => { failed = true; console.error("page error:", e.message); });
await p.goto(`http://localhost:${srv.address().port}/${path.basename(page)}`); await p.waitForFunction(() => window.auditValues && window.READY && window.probe, null, { timeout: 180000 });
const n = Math.round((TO - FROM) * FPS), dt = 1000 / FPS, t0 = FROM * 1000; let bad = 0, checked = 0; const T = Date.now();
for (let i = 0; i < n; i += EVERY) { const mid = t0 + i * dt, a = mid - dt / 2, c = mid + dt / 2;
  const [P, Q] = await p.evaluate(([a, c]) => [window.probe(a), window.probe(c)], [a, c]); let m = 0;
  P.forEach((u, j) => { const v = Q[j]; if (Math.abs(u[2]) < 1 && Math.abs(v[2]) < 1 && Math.abs(u[0]) < 1400 && Math.abs(v[0]) < 1400) m = Math.max(m, Math.hypot(u[0] - v[0], u[1] - v[1])); });
  let k = MINK; while (k < MAXK && m / k > STEP) k *= 2;
  const list = []; for (let j = 0; j < k; j++) { const jj = JIT[j % JIT.length]; list.push([a + (j + .5) / k * (c - a), jj[0], jj[1]]); }
  const res = await p.evaluate(([l, big]) => window.auditValues(l, big), [list, BIG]); checked += k;
  for (const r of res) { bad++; console.log(`BAD frame ${Math.round(FROM * FPS) + i} t=${(mid / 1000).toFixed(3)}s sub-sample ${r.k}/${k} (ms ${r.ms}, offset ${r.jit.map((v) => v.toFixed(4))}): nan ${r.nan} inf ${r.inf} negative ${r.neg} over ${BIG}: ${r.hot}  at x=${r.at[0]} y=${r.at[1]}`); }
  if (i % (60 * EVERY) === 0) console.error(`frame ${i}/${n}  ${((Date.now() - T) / 1000).toFixed(0)}s`); }
console.log(`${checked} sub-samples checked, ${bad} with bad values`); await b.close(); srv.close(); process.exit(bad || failed ? 1 : 0);
