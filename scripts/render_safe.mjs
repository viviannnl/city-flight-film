// node render_safe.mjs <page.html> <framesDir> [--fps=60] [--from=0 --to=20.3] [--step=2] [--mink=4]
// Same frames as render_fast.mjs at full quality, but built to survive a small machine:
//  - every frame is saved as a PNG in <framesDir>; frames already there are skipped, so a stopped run resumes
//  - the page renders each frame in small batches with a GPU sync and a rest between them (window.renderManySafe)
//  - the browser is restarted every 150 frames so its memory cannot pile up
// Encode afterwards with ffmpeg (see the end of the run's output).
import { chromium } from "playwright"; import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const [page, outDir, ...rest] = process.argv.slice(2), dir = path.dirname(path.resolve(page));
const opt = (k, d) => { const a = rest.find((x) => x.startsWith(`--${k}=`)); return a ? +a.split("=")[1] : d; };
const FPS = opt("fps", 60), FROM = opt("from", 0), TO = opt("to", 10), STEP = opt("step", 2), MINK = opt("mink", 4), MAXK = 32, SHUT = 1, RESTART = 150;
const R2 = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const JIT = MINK > 4 ? Array.from({ length: 64 }, (_, i) => [R2(i + 1, 2) - .5, R2(i + 1, 3) - .5]) : [[-.375, -.125], [.125, -.375], [.375, .125], [-.125, .375]];   /* more samples need more distinct sub-pixel offsets */
fs.mkdirSync(outDir, { recursive: true });
const ctype = (f) => f.endsWith(".html") ? "text/html" : /\.m?js$/.test(f) ? "text/javascript" : f.endsWith(".png") ? "image/png" : f.endsWith(".jpg") ? "image/jpeg" : "application/octet-stream";
const srv = http.createServer((q, r) => { const f = path.join(dir, decodeURIComponent(q.url.split("?")[0])); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { "content-type": ctype(f) }); r.end(b); } }); }).listen(0);
let b, p, fr, failed = false;
const open = async () => { b = await chromium.launch({ args: ["--use-angle=metal"] }); p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on("pageerror", (e) => { console.error("[page]", e.message); failed = true; });
  p.on("console", (m) => { if (m.type() === "error") { console.error("[console]", m.text().slice(0, 300)); if (/Shader Error|ERROR:/.test(m.text())) failed = true; } });
  await p.goto(`http://localhost:${srv.address().port}/${path.basename(page)}`); await p.waitForFunction(() => window.renderManySafe && window.READY && window.probe); fr = await p.$("#frame"); };
const n = Math.round((TO - FROM) * FPS), dt = 1000 / FPS, t0 = FROM * 1000, name = (i) => path.join(outDir, `f${String(i).padStart(5, "0")}.png`);
const move = async (a, c) => { const [P, Q] = await p.evaluate(([a, c]) => [window.probe(a), window.probe(c)], [a, c]);
  let m = 0; P.forEach((u, i) => { const v = Q[i]; if (Math.abs(u[2]) < 1 && Math.abs(v[2]) < 1 && Math.abs(u[0]) < 1400 && Math.abs(v[0]) < 1400) m = Math.max(m, Math.hypot(u[0] - v[0], u[1] - v[1])); }); return m; };
let renders = 0, made = 0, since = 0; const T = Date.now();
for (let i = 0; i < n; i++) {
  if (fs.existsSync(name(i))) continue;
  if (!b || since >= RESTART) { if (b) await b.close(); await open(); since = 0; }
  const mid = t0 + i * dt, sh = SHUT * await p.evaluate((t) => window.shutterAt ? window.shutterAt(t) : 1, mid),   /* the page may ask for a shorter shutter at some moment (a fast roll smears at a full one) */ a = mid - dt * sh / 2, c = mid + dt * sh / 2, px = await move(a, c); let k = MINK; while (k < MAXK && px / k > STEP) k *= 2;
  const list = []; for (let j = 0; j < k; j++) { const jj = JIT[j % JIT.length]; list.push([k === 1 ? mid : a + (j + .5) / k * (c - a), MINK > 1 || k > 1 ? jj[0] : 0, MINK > 1 || k > 1 ? jj[1] : 0]); }
  await p.evaluate((l) => window.renderManySafe(l), list); renders += k;
  const buf = await fr.screenshot({ type: "png" });
  if (failed) { console.error("stopping: page or shader error at frame", i); process.exitCode = 1; break; }
  fs.writeFileSync(name(i) + ".tmp", buf); fs.renameSync(name(i) + ".tmp", name(i)); made++; since++;
  if (made % 30 === 1) console.log(`frame ${i}/${n}  k=${k}  ${((Date.now() - T) / 1000).toFixed(0)}s`);
  await new Promise((r) => setTimeout(r, 15)); }
if (b) await b.close(); srv.close();
const have = fs.readdirSync(outDir).filter((f) => f.endsWith(".png")).length;
console.log(failed ? "FAILED" : "done", `${have}/${n} frames on disk, ${made} made now, renders ${renders}, ${((Date.now() - T) / 60000).toFixed(1)} min`);
