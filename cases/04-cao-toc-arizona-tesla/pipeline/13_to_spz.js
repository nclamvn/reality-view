// Chuyển splat .ply → .spz (nén, bậc SH tuỳ chọn) bằng chính thư viện Spark của trang xem, trong trình duyệt không màn hình.
// Tệp ra mang đuôi .wasm để máy chủ artifact phục vụ như tệp nhị phân. Dùng: node pipeline/13_to_spz.js work/splat/r12kf.ply viewer/scene.wasm 3
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const [src, dst, sh = '3'] = process.argv.slice(2); const ROOT = path.join(__dirname, '..');
const PAGE = `<!doctype html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"/viewer/lib/three.module.min.js","three/addons/postprocessing/Pass.js":"/viewer/lib/Pass.js","@sparkjsdev/spark":"/viewer/lib/spark.module.min.js"}}</script>
<script type="module">import { transcodeSpz } from '@sparkjsdev/spark';
window.conv = async (url, maxSh) => { const b = new Uint8Array(await (await fetch(url)).arrayBuffer()); const r = await transcodeSpz({ inputs: [{ fileBytes: b, fileType: 'ply' }], maxSh });
  const u = r.fileBytes; let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); }; window.ok = true;</script>`;
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/conv.html') { r.writeHead(200, { 'Content-Type': 'text/html' }); return r.end(PAGE); }
  const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
srv.listen(0, async () => { const port = srv.address().port; const b = await chromium.launch(); const p = await b.newPage(); p.on('pageerror', e => console.log(String(e)));
  await p.goto(`http://localhost:${port}/conv.html`); await p.waitForFunction('window.ok');
  const s = await p.evaluate(([u, m]) => window.conv(u, m), ['/' + path.relative(ROOT, path.resolve(src)), +sh]);
  fs.writeFileSync(dst, Buffer.from(s, 'base64')); console.log(dst, fs.statSync(dst).size, 'byte'); await b.close(); srv.close(); });
