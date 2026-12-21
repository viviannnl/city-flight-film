// node depth_check.mjs <page.html> <t1,t2,...seconds> [--k=1.15]
// Pre-render test for surfaces too close together for the depth buffer (z-fighting: they blink in motion, and no still shows it).
// Renders each time twice, the second with the near plane moved out by --k. Nothing visible should change; where two surfaces
// are closer than the depth buffer can separate, the winner flips and the pictures differ. Needs the page to honour window.__nearK
// (multiply the camera's near plane by it) and window.__noGround (leave the ground/water mesh out of the picture).
// Prints the changed pixel count per time and where it is, and saves depth_<t>.png (frame dimmed, changed pixels magenta) when over 40.
// Exits 1 if any time changes more than --max pixels (default 200: a scene full of sub-pixel lights leaves a few dozen stray ones).
import { chromium } from "playwright"; import http from "http"; import fs from "fs"; import path from "path";
const [page, times, ...rest] = process.argv.slice(2), dir = path.dirname(path.resolve(page)), K = +(rest.find((x) => x.startsWith("--k=")) || "--k=1.15").slice(4), MAX = +(rest.find((x) => x.startsWith("--max=")) || "--max=200").slice(6);
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json" };
const srv = http.createServer((q, r) => { const f = path.join(dir, decodeURIComponent(q.url.split("?")[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { "content-type": TYPES[path.extname(f)] || "application/octet-stream" }); r.end(d); }); }).listen(0);
await new Promise((r) => srv.once("listening", r));
const b = await chromium.launch({ args: ["--use-angle=metal"] }), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
await p.goto(`http://localhost:${srv.address().port}/${path.basename(page)}`); await p.waitForFunction(() => window.render && window.READY, null, { timeout: 180000 });
let fail = false;
for (const t of times.split(",").map(Number)) { const r = await p.evaluate(([ms, K]) => { const gl = document.querySelector("canvas"), W = gl.width, H = gl.height, c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d", { willReadFrequently: true });
    window.__noGround = true;   /* the ground/water is left out: it is one huge triangle pair with fine procedural detail, and moving the near plane re-clips it and shifts that detail by rounding error, which is not a depth fight */
    const grab = (k) => { window.__nearK = k; window.render(ms); window.render(ms); g.drawImage(gl, 0, 0); return g.getImageData(0, 0, W, H).data; };   /* twice: some state settles one render late */
    const A = grab(1), A2 = grab(1), B = grab(K); window.__nearK = 1; window.__noGround = false; let n = 0, base = 0, x0 = W, x1 = 0, y0 = H, y1 = 0; const d = (P, Q, i) => Math.abs(P[i] - Q[i]) + Math.abs(P[i + 1] - Q[i + 1]) + Math.abs(P[i + 2] - Q[i + 2]) > 36;
    for (let i = 0; i < A.length; i += 4) { if (d(A, A2, i)) base++; if (d(A, B, i)) { const px = i >> 2, x = px % W, y = (px / W) | 0; n++; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
    let url = null; if (n > 40) { const im = g.createImageData(W, H); for (let i = 0; i < A.length; i += 4) { const hit = d(A, B, i); im.data[i] = hit ? 255 : A[i] / 4; im.data[i + 1] = hit ? 0 : A[i + 1] / 4; im.data[i + 2] = hit ? 255 : A[i + 2] / 4; im.data[i + 3] = 255; } g.putImageData(im, 0, 0); url = c.toDataURL("image/png"); }
    return { n, base, url, box: n ? [x0, y0, x1, y1] : null }; }, [t * 1000, K]);
  console.log(`t=${t}s  ${r.n} pixels change when the near plane moves (${r.base} change between two identical renders)` + (r.box ? `  inside x ${r.box[0]}-${r.box[2]}, y ${r.box[1]}-${r.box[3]}` : "")); if (r.url) fs.writeFileSync(path.join(dir, `depth_${t}.png`), Buffer.from(r.url.split(",")[1], "base64"));   /* the frame dimmed, changed pixels in magenta */ if (r.n > MAX + 2 * r.base) fail = true; }
await b.close(); srv.close(); process.exit(fail ? 1 : 0);
