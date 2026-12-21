// node stills.mjs page.html 0,1.5,3 [scale] [prefix] [query]  -> stills/<prefix>_<t>.jpg + stills/<prefix>_grid.jpg
import { chromium } from "playwright"; import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { execFileSync } from "node:child_process";
const [page, ts, sc = "0.5", pre = "s", qs = ""] = process.argv.slice(2), dir = path.dirname(path.resolve(page));
const srv = http.createServer((q, r) => { const f = path.join(dir, decodeURIComponent(q.url.split("?")[0])); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { "content-type": f.endsWith(".html") ? "text/html" : "text/javascript" }); r.end(b); } }); }).listen(0);
const b = await chromium.launch({ args: ["--use-angle=metal"] }), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
p.on("pageerror", (e) => console.error("[pageerror]", e.message)); p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") console.error("[console]", m.text().slice(0, 300)); });
const T = Date.now(); await p.goto(`http://localhost:${srv.address().port}/${path.basename(page)}?scale=${sc}${qs ? "&" + qs : ""}`); await p.waitForFunction(() => window.READY, null, { timeout: 120000 });
console.log("load", Date.now() - T, "ms");
const fr = await p.$("#frame"), files = [];
for (const t of ts.split(",").map(Number)) { const t0 = Date.now(); await p.evaluate((ms) => window.renderMany([[ms, -.25, -.25], [ms, .25, .25]]), t * 1000); const f = path.join(dir, "stills", `${pre}_${t}.jpg`); await fr.screenshot({ path: f, type: "jpeg", quality: 90 }); files.push(f); console.log(t, Date.now() - t0, "ms"); }
await b.close(); srv.close();
const n = files.length, cols = n > 4 ? 3 : 2; const args = []; files.forEach((f) => args.push("-i", f));
const lay = files.map((_, i) => `${(i % cols) ? Array.from({ length: i % cols }, () => "w0").join("+") : "0"}_${Math.floor(i / cols) ? Array.from({ length: Math.floor(i / cols) }, () => "h0").join("+") : "0"}`).join("|");
if (n > 1) execFileSync("ffmpeg", ["-v", "error", "-y", ...args, "-filter_complex", files.map((_, i) => `[${i}]scale=960:-1[v${i}]`).join(";") + ";" + files.map((_, i) => `[v${i}]`).join("") + `xstack=inputs=${n}:layout=${lay}`, path.join(dir, "stills", `${pre}_grid.jpg`)]);
